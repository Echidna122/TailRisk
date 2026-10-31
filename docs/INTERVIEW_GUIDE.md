# Presenting the project

## A five-minute narrative

1. **Question:** Can three common market-risk models anticipate losses in a hypothetical Indian equity portfolio, especially through the COVID-19 sell-off?
2. **Design:** Use real index history, fixed allocations, a predeclared rolling window and strictly out-of-sample one-day forecasts. Explain why past prices used for estimation are separate from the outcome being tested.
3. **Risk measurement:** Contrast a percentile threshold (VaR) with average tail severity (ES). Explain the normal model's convenience, historical simulation's empirical tail dependence and the Student-t model's heavier-tail assumption.
4. **Evidence:** Show the full-period backtest and March 2020 zoom. The normal benchmark is rejected under default conditional coverage. The other two models are not rejected, but both have six stress-month exceptions. Discuss sparse transitions and low statistical power.
5. **Actuarial relevance:** Tie the project to investment risk, model validation, governance and economic capital. Explain what would be needed to incorporate liabilities and a one-year horizon.

## Questions to prepare for

**Why is simulation not automatically more accurate?** It only computes the implications of chosen distributional assumptions. The Student-t model remains misspecified if volatility dynamics or the tail shape differ from its assumptions.

**How do you avoid look-ahead bias?** Each date's model uses returns ending on the previous observation. A test changes every return from the forecast date onward and verifies the first forecast remains identical.

**Why does historical VaR sometimes remain elevated after the crisis?** Extreme losses persist in the rolling window and enter the empirical quantile until they age out. The historical quantile can change abruptly when a key observation leaves.

**Why test both exception frequency and independence?** Correct overall frequency can hide runs of exceptions, which indicate a model failing to adapt to changing conditions.

**Can Kupiec validate ES?** No. It tests the frequency of VaR exceptions. ES needs separate validation; this project reports a descriptive tail-severity residual without claiming a formal ES test.

**How much evidence does March 2020 provide?** Twenty-one observations are enough to illustrate severe model failure in a stress episode, but not enough to establish reliable rare-event calibration using asymptotic tests.

**Why not compare banks, technology and the broad index as independent assets?** Their constituents overlap. This portfolio intentionally expresses sector tilts and retains the observed covariance through linear portfolio returns.

**What would you improve next?** Pre-register an evaluation period and add filtered historical simulation or a volatility model; compare analytic and simulated t models under identical assumptions; fit tail parameters on training data; add a formal ES validation framework and uncertainty intervals; extend to total-return investible proxies and insurance liability cash flows.

## Suggested CV bullet

“Developed a Python portfolio-risk engine for NSE index exposures using historical, Gaussian and Student-t Monte Carlo VaR/ES; implemented rolling out-of-sample Kupiec and Christoffersen validation, a March 2020 stress study, reproducible data provenance and an interactive research dashboard.”

Use this wording only after you can explain the methodology and reproduce the analysis yourself. Do not describe the prototype as production-deployed or regulatory-approved.
