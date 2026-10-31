# Model specification and validation

## Portfolio and dates

Let P(i,t) denote the observed close level of index i on trading date t. Simple returns are r(i,t) = P(i,t)/P(i,t−1) − 1. The daily rebalanced portfolio return is r(p,t) = Σ w(i)r(i,t), where weights are nonnegative and sum to one. Loss is L(t) = −r(p,t). Positive values mean a loss; multiplying by notional yields INR. Negative risk quantiles are retained, rather than clipped to zero.

The portfolio is a hypothetical index exposure, not a basket of reconstructed historical constituents. Index levels already reflect provider index composition. Nifty 50 overlaps the two sector indices, so those allocations represent sector tilts rather than independent asset classes. Prices are aligned by common observed dates without forward filling. Neither the data nor forecasts include dividends, fees or trading frictions.

The 2017–2021 input sample provides warm-up history. For each forecast date t, use exactly the previous W observations t−W through t−1; the outcome on t never enters its forecast. Windows are trading observations, not calendar days. Longer windows can reduce the available evaluation sample; always compare actual dates and observation counts.

## Historical simulation

Order the W losses L(1) ≤ … ≤ L(W). At confidence α, empirical VaR is L(ceil(Wα)), the inverse empirical CDF convention. ES is the integral of this quantile function from α to 1, divided by 1−α. With m = W(1−α), k = floor(m), take the sum of the k largest losses plus (m−k) times the next-largest loss, then divide by m. This handles ties and fractional tail mass consistently; it is not simply the mean of observations strictly above VaR.

With W = 250 and α = 99%, ES uses 2.5 observations of tail mass. This makes historical estimates particularly sensitive to a few observations and to their exit from the rolling window. The main dashboard reports average daily VaR/ES; it does not present these averages as a multi-day portfolio quantile.

## Gaussian parametric model

Estimate the sample mean μ and sample standard deviation σ (ddof = 1) of portfolio returns. Equivalently, σ² = wᵀΣw for the sample asset-return covariance matrix Σ. Dependence is therefore preserved in the portfolio projection.

VaR(α) = −μ + σ Φ⁻¹(α).

ES(α) = −μ + σ φ(Φ⁻¹(α))/(1−α).

The model assumes conditionally normal returns with moments fixed within each forecast. It does not explicitly predict volatility clustering or jumps.

## Monte Carlo model

Draw Z from Student-t(ν), and standardize to unit variance by multiplying by sqrt((ν−2)/ν). Simulated return R* = μ + σZ. The default uses ν = 5, 20,000 scenarios and seed 42. VaR and ES use the same empirical quantile/tail definitions as historical simulation.

For an elliptical multivariate t with covariance Σ, any fixed linear portfolio projection has this univariate t distribution. Simulating that projection directly is equivalent for portfolio loss quantiles and avoids unnecessary asset-path simulations. It does not imply independent assets. It cannot be used unchanged for nonlinear derivatives or path-dependent strategies.

The same standardized random draws are reused across dates (common random numbers); this reduces Monte Carlo noise in model comparisons. Simulation does not create predictive information. Because this model uses Student-t and the parametric model uses normal, differences reflect distribution choice as well as numerical method. ν is a scenario assumption, not a fitted parameter. A convergence test compares simulated VaR/ES against analytic Student-t formulas.

## VaR backtesting

Define an exception I(t) = 1 if L(t) > VaR(t), otherwise 0. Equality is not a breach. For N forecasts and X exceptions, the nominal exception probability is p = 1−α. The Kupiec statistic compares the Bernoulli likelihood under p to that under X/N:

LR(uc) = 2 [ log L(X/N) − log L(p) ], asymptotically χ²(1).

Compute the four consecutive-state counts n00, n01, n10, n11. Under independence the exception probability is (n01+n11)/(N−1). Under the first-order Markov alternative, use n01/(n00+n01) following a non-exception and n11/(n10+n11) following an exception. Twice the log-likelihood difference is LR(ind), asymptotically χ²(1).

LR(cc) = LR(uc) + LR(ind), asymptotically χ²(2). This implementation uses all N observations for unconditional coverage and N−1 pairs for independence, a common finite-sample convention. Reject at p-value < 0.05; a non-rejection does not establish validity.

Likelihood calculations use 0·log(0) = 0. If either origin state is absent, the two-state independence model is unidentifiable; independence and conditional coverage return null, not an invented pass. A low-power flag is set when expected exceptions or a transition cell count is below 5. The exact two-sided binomial test supplements unconditional coverage for small counts, but assumes independent trials and does not solve clustering.

## Forecast-quality and ES diagnostics

Quantile score = mean[α·max(L−VaR,0) + (1−α)·max(VaR−L,0)]. Lower scores are preferable for the same portfolio, period and confidence; this is not a calibration p-value.

ES residual = mean[I·(L−VaR)/(1−α) − (ES−VaR)]. Under correctly specified continuous conditional VaR/ES, its conditional expectation is zero. A positive sample average indicates excess tail severity relative to forecasts. No standard error or formal significance is attached. This diagnostic can be highly volatile at high confidence; it does not constitute a formal ES backtest. Breach-only observed losses and ES estimates are exported as supplementary descriptive averages.

## Stress and sensitivity

The stress sample is March 2020; the reference sample is calendar 2019. Stress exceptions, compounded portfolio return and the ratio of mean stress VaR to mean reference VaR are descriptive. They use updated rolling windows, so information observed earlier in March can inform later March forecasts. This differs from holding pre-crisis risk forecasts fixed throughout the shock.

The confidence table uses the last W returns available at the selected period end, inclusive of that day's realized return. It is an as-of-end estimate for the next observation, not an out-of-sample backtest point. It must not be confused with the dashboard's period averages. The robustness grid reruns out-of-sample evaluation across confidence and lookback assumptions without tuning the default to improve test results.

## Interpretation for actuarial work

ES, often discussed as Tail Value-at-Risk in actuarial work, measures tail severity that VaR alone does not. This study can inform asset-side economic-capital discussions, model-governance documentation and stress testing. A one-day market-loss model cannot be mechanically relabelled as one-year solvency capital. Square-root-of-time scaling requires restrictive assumptions and is deliberately not offered here. Insurance liability cash flows, underwriting, credit and operational risks, diversification across modules, hedging and liquidity require additional models.

## References

1. [NSE Indices, historical data](https://www.niftyindices.com/reports/historical-data).
2. [Kupiec (1995), Techniques for Verifying the Accuracy of Risk Measurement Models](https://fedinprint.org/item/fedgfe/34596/original).
3. [Christoffersen (1998), Evaluating Interval Forecasts](https://users.ssc.wisc.edu/~behansen/718/Christoffersen1998.pdf).
