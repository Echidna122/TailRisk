import unittest
from dataclasses import replace
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.stats import norm, t
from risk_engine import Config, ROOT, METHODS, load_prices, forecasts, empirical_tail, coverage_tests, run_analysis


class TailRiskTests(unittest.TestCase):
    def test_fractional_tail(self):
        self.assertEqual(empirical_tail([1,2,3,4], .625), (3., 11/3))
        self.assertEqual(empirical_tail([1,2,3,4], .75), (3., 4.))

    def test_ties_and_negative_losses(self):
        self.assertEqual(empirical_tail([2,2,2,2], .99), (2.,2.))
        var, es = empirical_tail([-4,-3,-2,-1], .5)
        self.assertEqual((var,es), (-3.,-1.5))

    def test_coverage_at_expected_rate(self):
        result = coverage_tests([0]*95+[1]*5, .95)
        self.assertAlmostEqual(result['kupiec_lr'], 0)
        self.assertAlmostEqual(result['kupiec_p'], 1)

    def test_boundary_exceptions(self):
        for hits in [[0]*100,[1]*100,[1]]:
            result = coverage_tests(hits, .99)
            self.assertTrue(np.isfinite(result['kupiec_lr']))
            self.assertIsNone(result['independence_p'])

    def test_clustering(self):
        separated = coverage_tests(([0]*9+[1])*50, .90)
        clustered = coverage_tests([0]*450+[1]*50, .90)
        self.assertAlmostEqual(separated['kupiec_lr'], clustered['kupiec_lr'])
        self.assertGreater(clustered['independence_lr'], separated['independence_lr'])
        self.assertEqual(sum(clustered['transitions']), 499)

    def test_no_lookahead(self):
        rng = np.random.default_rng(17)
        r = pd.DataFrame(rng.normal(0,.01,(90,3)), index=pd.bdate_range('2020-01-01', periods=90))
        cfg = Config(window=60, start='2020-01-01',end='2021-12-31')
        original = forecasts(r,cfg)
        changed = r.copy(); changed.iloc[60:] *= 20
        mutated = forecasts(changed,cfg)
        for method in METHODS:
            self.assertEqual(original[0][method]['var'],mutated[0][method]['var'])
            self.assertEqual(original[0][method]['es'],mutated[0][method]['es'])
        self.assertNotEqual(original[0]['loss'],mutated[0]['loss'])

    def test_gaussian_formula(self):
        p = load_prices().pct_change().dropna()
        cfg = Config(window=60,start='2017-01-01')
        row = forecasts(p,cfg)[0]
        r = p.iloc[:60].to_numpy() @ np.array(cfg.weights)
        expected = -r.mean()+r.std(ddof=1)*norm.ppf(.99)
        self.assertAlmostEqual(row['Parametric']['var'],expected)

    def test_student_t_monte_carlo_convergence(self):
        z = np.random.default_rng(42).standard_t(5,100000)*np.sqrt(3/5)
        var,es = empirical_tail(-z,.99)
        q = t.ppf(.99,5)
        exact_var = q*np.sqrt(3/5)
        exact_es = (5+q*q)/4*t.pdf(q,5)/.01*np.sqrt(3/5)
        self.assertLess(abs(var/exact_var-1),.04)
        self.assertLess(abs(es/exact_es-1),.04)

    def test_covariance_projection(self):
        r=load_prices().pct_change().dropna().iloc[:250].to_numpy()
        w=np.array([.6,.25,.15])
        self.assertAlmostEqual(np.var(r@w,ddof=1),float(w@np.cov(r,rowvar=False)@w))

    def test_invalid_configuration(self):
        for kwargs in [dict(weights=(.5,.5,.5)),dict(notional=float('nan')),dict(window=0),dict(confidence=1),dict(df=2),dict(seed=-1)]:
            with self.assertRaises(ValueError): replace(Config(),**kwargs).validate()

    def test_data_and_frozen_hash(self):
        p=load_prices();self.assertGreater(len(p),1200)
        manifest=json.loads((ROOT/'data/manifest.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/'data/nifty_prices.csv').read_bytes()).hexdigest(),manifest['csv_sha256'])
        self.assertAlmostEqual(p.loc['2020-03-23','NIFTY_50'],7610.25,places=1)

    def test_reproducibility_and_es_order(self):
        cfg=Config(start='2020-03-01',end='2020-03-31')
        a=run_analysis(cfg);b=run_analysis(cfg)
        self.assertEqual(a,b)
        for row in a['rows']:
            for method in METHODS:
                self.assertGreaterEqual(row[method]['es']+1e-12,row[method]['var'])

    def test_sensitivity_respects_asof(self):
        a=run_analysis(Config(end='2019-12-31'))
        self.assertLessEqual(a['distribution']['as_of'],'2019-12-31')
        for method in METHODS:
            values=[x[method]['var'] for x in a['sensitivity']]
            self.assertEqual(values, sorted(values))


if __name__ == '__main__':
    unittest.main()
