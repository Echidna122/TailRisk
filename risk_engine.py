"""One-day, constant-weight portfolio market risk with strictly lagged windows."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib
import json
import math
import numpy as np
import pandas as pd
from scipy.stats import norm, chi2, binomtest
from scipy.special import xlogy

ROOT = Path(__file__).resolve().parent
ASSETS = ["NIFTY_50", "NIFTY_BANK", "NIFTY_IT"]
METHODS = ["Historical", "Parametric", "Monte Carlo"]


@dataclass(frozen=True)
class Config:
    confidence: float = .99
    window: int = 250
    simulations: int = 20000
    seed: int = 42
    notional: float = 10000000
    weights: tuple = (.6, .25, .15)
    start: str = "2019-01-01"
    end: str = "2021-12-31"
    df: int = 5

    def validate(self):
        if not .90 <= self.confidence <= .995:
            raise ValueError("Confidence must be between 90% and 99.5%.")
        if not isinstance(self.window, int) or not 60 <= self.window <= 750:
            raise ValueError("Lookback must be an integer from 60 to 750 trading days.")
        if not isinstance(self.simulations, int) or not 2000 <= self.simulations <= 100000:
            raise ValueError("Simulations must be an integer from 2,000 to 100,000.")
        if not isinstance(self.seed, int) or not 0 <= self.seed <= 2**32-1:
            raise ValueError("Seed must be a nonnegative 32-bit integer.")
        if not isinstance(self.df, int) or not 3 <= self.df <= 30:
            raise ValueError("Student-t degrees of freedom must be an integer from 3 to 30.")
        if not math.isfinite(self.notional) or not 0 < self.notional <= 1e12:
            raise ValueError("Notional must be positive and at most INR 1 trillion.")
        w = np.asarray(self.weights, dtype=float)
        if w.shape != (3,) or not np.all(np.isfinite(w)) or np.any(w < 0) or not np.isclose(w.sum(), 1, atol=1e-8):
            raise ValueError("Provide three nonnegative weights summing to one.")
        if pd.Timestamp(self.start) > pd.Timestamp(self.end):
            raise ValueError("Start date must precede end date.")


def load_prices(path=None):
    p = pd.read_csv(path or ROOT / "data/nifty_prices.csv", parse_dates=["Date"]).set_index("Date")
    if list(p.columns) != ASSETS or p.index.has_duplicates or not p.index.is_monotonic_increasing:
        raise ValueError("Prices need sorted unique dates and the three documented asset columns.")
    if not np.all(np.isfinite(p.values)) or np.any(p.values <= 0):
        raise ValueError("Prices must be finite, strictly positive and complete.")
    return p


def empirical_tail(losses, confidence):
    """Inverse empirical CDF VaR and integrated-quantile ES (fractional tail mass)."""
    ordered = np.sort(np.asarray(losses, dtype=float))
    n = len(ordered)
    if n < 2 or not 0 < confidence < 1:
        raise ValueError("Need at least two losses and confidence in (0,1).")
    var = ordered[math.ceil(n * confidence) - 1]
    mass = n * (1 - confidence)
    whole = int(math.floor(mass))
    fraction = mass - whole
    total = ordered[n-whole:].sum() if whole else 0.
    if fraction > 1e-12:
        total += fraction * ordered[n-whole-1]
    return float(var), float(total / mass)


def _ll(zero, one, p):
    return float(xlogy(one, p) + xlogy(zero, 1-p))


def coverage_tests(hits, confidence):
    hits = np.asarray(hits, dtype=int)
    n, x = len(hits), int(hits.sum())
    if not n:
        return None
    uc = max(0., 2 * (_ll(n-x, x, x/n) - _ll(n-x, x, 1-confidence)))
    transitions = [int(np.sum((hits[:-1] == i) & (hits[1:] == j))) for i, j in [(0,0),(0,1),(1,0),(1,1)]]
    n00, n01, n10, n11 = transitions
    ind = None
    # A missing origin state makes the two-state independence model unidentifiable.
    if n00+n01 > 0 and n10+n11 > 0:
        pooled = (n01+n11) / (n-1)
        independent = _ll(n00+n10, n01+n11, pooled)
        markov = _ll(n00, n01, n01/(n00+n01)) + _ll(n10, n11, n11/(n10+n11))
        ind = max(0., 2*(markov-independent))
    return {"n": n, "exceptions": x, "expected": n*(1-confidence), "rate": x/n,
            "kupiec_lr": uc, "kupiec_p": float(chi2.sf(uc, 1)),
            "exact_binomial_p": float(binomtest(x, n, 1-confidence).pvalue),
            "independence_lr": ind, "independence_p": None if ind is None else float(chi2.sf(ind, 1)),
            "conditional_lr": None if ind is None else uc+ind,
            "conditional_p": None if ind is None else float(chi2.sf(uc+ind, 2)),
            "transitions": transitions, "low_power": n*(1-confidence) < 5 or min(transitions) < 5}


def forecasts(returns, cfg):
    cfg.validate()
    values = returns.to_numpy() @ np.asarray(cfg.weights)
    # Elliptical multivariate Student-t portfolios have a univariate t projection.
    # Scale to unit variance, then match the rolling portfolio covariance projection.
    rng = np.random.default_rng(cfg.seed)
    z = rng.standard_t(cfg.df, cfg.simulations) * np.sqrt((cfg.df-2)/cfg.df)
    mc_var, mc_es = empirical_tail(-z, cfg.confidence)
    q = norm.ppf(cfg.confidence)
    normal_es = norm.pdf(q) / (1-cfg.confidence)
    records = []
    for i in range(cfg.window, len(values)):
        date = returns.index[i]
        if not pd.Timestamp(cfg.start) <= date <= pd.Timestamp(cfg.end):
            continue
        sample = values[i-cfg.window:i]
        mu, sigma = sample.mean(), sample.std(ddof=1)
        hs = empirical_tail(-sample, cfg.confidence)
        estimates = [hs, (-mu+sigma*q, -mu+sigma*normal_es), (-mu+sigma*mc_var, -mu+sigma*mc_es)]
        row = {"date": date.strftime("%Y-%m-%d"), "return": float(values[i]), "loss": float(-values[i])}
        for method, (var, es) in zip(METHODS, estimates):
            row[method] = {"var": float(var), "es": float(es), "breach": bool(-values[i] > var)}
        records.append(row)
    return records


def summarize(rows, confidence):
    result = {}
    for method in METHODS:
        tests = coverage_tests([r[method]["breach"] for r in rows], confidence)
        if tests is None:
            continue
        losses = np.array([r["loss"] for r in rows])
        var = np.array([r[method]["var"] for r in rows])
        es = np.array([r[method]["es"] for r in rows])
        hit = losses > var
        # Consistent quantile score: lower is better, not a coverage test.
        score = np.mean(confidence * np.maximum(losses-var, 0) + (1-confidence)*np.maximum(var-losses, 0))
        result[method] = {**tests, "mean_var": float(var.mean()), "mean_es": float(es.mean()),
                          "quantile_score": float(score),
                          "breach_mean_loss": float(losses[hit].mean()) if hit.any() else None,
                          "breach_mean_es": float(es[hit].mean()) if hit.any() else None,
                          "es_residual": float(np.mean(hit * (losses-var)/(1-confidence) - (es-var)))}
    return result


def run_analysis(cfg=Config(), prices=None):
    cfg.validate()
    prices = load_prices() if prices is None else prices
    returns = prices.pct_change(fill_method=None).dropna()
    rows = forecasts(returns, cfg)
    if not rows:
        raise ValueError("No forecasts available: choose dates with enough preceding lookback observations.")
    stress = [r for r in rows if "2020-03-01" <= r["date"] <= "2020-03-31"]
    calm = [r for r in rows if "2019-01-01" <= r["date"] <= "2019-12-31"]
    index, peak, max_dd = 100., 100., 0.
    for row in rows:
        index *= 1 + row["return"]
        peak = max(index, peak)
        row["wealth"] = index
        row["drawdown"] = index/peak - 1
        max_dd = min(max_dd, row["drawdown"])
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8")) if (ROOT / "data/manifest.json").exists() else {}
    available = returns.loc[:cfg.end]
    last = available.to_numpy()[-cfg.window:] @ np.asarray(cfg.weights)
    distribution_counts, distribution_edges = np.histogram(-last, bins=36)
    risk_grid = []
    for confidence in [.95, .975, .99, .995]:
        hs_var, hs_es = empirical_tail(-last, confidence)
        mu, sigma = last.mean(), last.std(ddof=1)
        rng = np.random.default_rng(cfg.seed)
        sim_losses = -mu - sigma * rng.standard_t(cfg.df, cfg.simulations) * np.sqrt((cfg.df-2)/cfg.df)
        mc_var, mc_es = empirical_tail(sim_losses, confidence)
        risk_grid.append({"confidence": confidence, "Historical": {"var": hs_var, "es": hs_es},
                         "Parametric": {"var": float(-mu+sigma*norm.ppf(confidence)), "es": float(-mu+sigma*norm.pdf(norm.ppf(confidence))/(1-confidence))},
                         "Monte Carlo": {"var": mc_var, "es": mc_es}})
    return {"config": asdict(cfg), "rows": rows, "summary": summarize(rows, cfg.confidence),
            "stress": summarize(stress, cfg.confidence), "calm": summarize(calm, cfg.confidence),
            "overview": {"return": index/100-1, "max_drawdown": max_dd,
                         "worst_day": min(rows, key=lambda r: r["return"])["date"],
                         "worst_return": min(r["return"] for r in rows),
                         "stress_return": float(np.prod([1+r["return"] for r in stress])-1) if stress else None},
            "provenance": manifest,
            "distribution": {"counts": distribution_counts.tolist(), "edges": distribution_edges.tolist(),
                             "as_of": available.index[-1].strftime("%Y-%m-%d"), "observations": len(last)},
            "sensitivity": risk_grid}


if __name__ == "__main__":
    result = run_analysis()
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "analysis.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    flat = [{"date": r["date"], "loss": r["loss"], **{f"{m}_{k}": r[m][k] for m in METHODS for k in ["var", "es", "breach"]}} for r in result["rows"]]
    pd.DataFrame(flat).to_csv(out / "forecasts.csv", index=False)
    print(json.dumps(result["summary"], indent=2))
