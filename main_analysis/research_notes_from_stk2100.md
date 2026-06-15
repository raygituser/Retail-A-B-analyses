# Research Notes From STK2100 Oblig 1

These notes capture how `Oblig1Rayyansyedstk2100.pdf` is relevant to the
Recommended-for-You A/B-test solution. The case study should use this material
as statistical discipline and robustness framing, not as a reason to turn a
randomized experiment into a model-selection exercise.

## Problem 1: Regression Diagnostics And Model Selection

The paper fits a multiple linear regression for `log(cost)` and discusses the
standard error assumptions: equal variance, common error distribution,
independent errors, and zero mean errors. It then uses residual diagnostics:
Q-Q plots for normality, scale-location plots for constant variance, residuals
versus fitted values for linearity and systematic patterns, and residuals
versus leverage/Cook's distance for influential observations.

The paper also compares p-value based variable removal, AIC/BIC, RSS, adjusted
R-squared, and overfitting. The key transferable point is that in-sample error
can be optimistic, while cross-validation gives a more realistic estimate of
test error.

Relevance to this A/B case:

- Use diagnostic thinking for skewed outcomes such as revenue per buyer.
- Use a bootstrap as the primary interval for revenue per buyer (skewed), rather
  than relying on a normal-theory interval.
- Do not use AIC/BIC or p-value selection to decide whether
  `experiment_group` belongs in the model. Treatment assignment is fixed by the
  experimental design.
- Regression should be a robustness/design-matrix view, not the primary method
  for binary conversion outcomes.

## Problem 2: Train/Test Splits, Cross-Validation, And Complexity

The paper studies train/test splitting, forward selection, 10-fold
cross-validation, LOOCV, RMSE, and the bias-variance trade-off. It explains
that training error usually underestimates test error and that cross-validation
is a better way to estimate out-of-sample performance. It also notes a weakness
of forward selection: variables selected early are locked in, so the procedure
can miss a globally better model.

Relevance to this A/B case:

- Offline cross-validation is relevant for selecting candidate recommendation
  ranking models before launch.
- Online A/B testing remains the rollout decision mechanism because it measures
  causal impact on live users.
- The most-purchased control ranking is simple, stable, and high-bias; a
  personalized ranking can reduce bias but may overfit short-term cheap-product
  signals.
- Future ranking experiments should pair offline validation with online
  validation rather than relying on offline model metrics alone.

## Problem 3: Categorical Design Matrices

The paper constructs one-hot/design matrices for categorical groups and derives
that least-squares estimates with one group indicator per category equal the
group means. It also shows baseline/difference parameterization:

- `alpha_j` is the mean for group `j`.
- `beta_j = alpha_j - alpha_1` for `j != 1`, i.e. difference versus baseline.
- `gamma_j = alpha_j - grand_mean`, i.e. deviation from the grand mean.

The paper also shows that categorical variables must be treated as factors;
otherwise the regression software may treat category labels numerically.

Relevance to this A/B case:

- The two-arm experiment can be written as
  `Y_i = beta_0 + beta_1 * variant_i + error_i`.
- `beta_0` is the control mean.
- `beta_1` is the variant mean minus the control mean, which is the uplift.
- For `had_purchase`, `beta_1` equals purchase conversion lift.
- For `revenue` among buyers, `beta_1` equals the revenue-per-buyer lift.
- This view is useful as an optional robust-Standard-Error regression check and
  as a bridge to future A/B/n or ANOVA-style experiments.
- For the main binary metrics in this two-arm case, two-proportion inference
  should remain the primary method.
