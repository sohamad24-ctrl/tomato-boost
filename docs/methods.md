# Measurement notes

## What did making Boost available change?

The target is the average change in a launch city's weekly delivered orders and item GMV due to offering Boost. Comparing buyers to non-buyers directly would mix ad effects with restaurant self-selection. A local ad can divert an existing order from a competitor. The city total measures net demand after such substitution. It cannot tell a particular advertiser its own causal return.

Use weeks 1–8 as the baseline, then weeks 9–16 as the exposed period. Bengaluru, Pune, Hyderabad and Chennai launched on 1 June. Ahmedabad, Delhi, Jaipur, Kolkata and Mumbai launch on 27 July, so observations from that date onward do not supply untreated controls. No regression uses already-treated cities as controls.

For each city, subtract its eight-week pre-launch mean from its eight-week post-launch mean. Subtract the mean change for five comparison cities from the mean change for four early ones. Multiply this contrast by 32 treated city-weeks for the total. Divide only the GMV effect by ₹1,905,952.83 of corresponding spend. The numerator is estimated from all orders, independently of the attribution rule.

| Outcome | Effect per city-week | Eight-week total | Approximate 95% interval for total |
|---|---:|---:|---:|
| Deliveries | +59.11 | +1,891 | −290 to +4,072 |
| Item GMV | +₹28,823 | +₹922,348 | −₹633,575 to +₹2,478,271 |
| Incremental GMV per rupee | | 0.484× | −0.332× to 1.300× |

The four early markets credited ₹5,725,408 of GMV in the same period, or 3.004×. The six-month attributed result is 3.124×. These are distinct scopes. The gap is consistent with organic demand receiving credit. It does not identify individual cannibalised orders.

### Checks and limits

| Check | Orders | GMV in INR |
|---|---:|---:|
| Pre-period slope gap per week | +1.48 [−12.78, 15.73] | +3,043 [−3,869, 9,955] |
| Pretend launch at week 5, effect per city-week | +13.11 [−76.45, 102.67] | +15,093 [−34,728, 64,914] |
| Leave-one-city-out range per week | +44.09 to +78.38 | +15,869 to +41,431 |
| Drop weeks 8 and 16 | +54.11 | +30,812 |
| Fraction of 126 hypothetical four-city allocations as extreme | 9.52% | 25.40% |

Intervals use a Welch t contrast of city-level changes, allowing the groups different variances. Scaling by observed spend treats that denominator as fixed. Aggregating before inference avoids counting hundreds of thousands of correlated orders as independent experiments. Nine cities make this an approximate small-sample interval. The allocation diagnostic is illustrative because rollout was not randomized. The pre-period tests lack power and cannot establish parallel counterfactual trends. Time-varying weather, promotions, festivals, cross-city spillovers and advance adoption could bias the contrast. The negative lower bound is retained because losses are possible. A [method primer](https://dimewiki.worldbank.org/Difference-in-Differences) explains the comparison.

Sensitivity to the click window is substantial. At 6, 24, 72 and 168 hours the six-month credited returns are 0.78×, 3.12×, 3.71× and 3.79×. The city-level analysis stays unchanged.

## Why did Kolkata lose GMV?

The comparison is 24–30 August versus 17–23 August. City GMV fell ₹396,176 (20.91%). India rose ₹114,736 (0.665%) as the other cities jointly gained ₹510,912. Kolkata recovered to ₹1,838,659 in week 22.

Decompose sessions × delivered orders per session × delivered basket value. Average marginal changes across all six possible replacement orders to avoid choosing an arbitrary sequence.

| Factor | Week 20 | Week 21 | Contribution |
|---|---:|---:|---:|
| Sessions | 19,664 | 19,382 | −₹24,474 |
| Delivery conversion | 17.01% | 13.95% | −₹334,263 |
| Basket value | ₹566.69 | ₹554.31 | −₹37,439 |

The fall localises to Android UPI on build 7.4.0. It had 606 failures in 940 attempts from 24 to 29 August. Compare 12/434 on other payment methods on the same build, 12/696 on iOS UPI that week and 5/260 on Android 7.4.1 UPI on 30 August. Prior-week Android UPI had 21 failures in 1,468 attempts. Mean rain rose from 12.97 to 34.39 mm and no Kolkata festival is marked in week 21. Rain could affect traffic but does not readily explain the method and build concentration. A release, processor or routing issue could have generated the pattern. Gateway logs and a controlled rollback would distinguish them.

The normal-rate scenario implies 606 − 940 × (21 / 1,468) = 592.55 excess failures. Multiply by the previous completion rate conditional on avoiding failure, 1,410 / 1,447, to get 577.4 plausible lost deliveries. At ₹356,833 / 606 per failed basket this gives ₹339,993 or 85.8% of the observed loss. This is an alternative explanation of the same decline. Do not add it to the three contributions. Repeated attempts, changes in basket mix and different rollout audiences limit the estimate.

## Planning features

- **Budget scenario.** Over weeks 17–26, maximise the sum of city budgets times observed ROAS. Hold spend constant. Enforce user-selected symmetric caps of 0–15% around each city's starting budget. The greedy exchange from lowest to highest coefficients is optimal for this linear problem. At 5%, the scenario shifts ₹135,551. Historical attribution is only a ranking heuristic. Test marginal returns with holdouts before reallocating.
- **Forecast.** Week 27 India GMV uses the trailing four weeks. The empirical 90th percentile of absolute one-step errors in weeks 5–18 sets a symmetric band. Coverage on weeks 19–26 was only 6/8, with mean absolute error ₹295,938. The short history limits confidence in long-run coverage.
- **Alerts.** Compare each city-week against the previous six weeks only. Flag a GMV drop or payment failure spike exceeding three sample standard deviations. Small rolling variances can produce large scores. Triage the alerts rather than treating them as p-values. These are retrospective checks on a fixed export.

[Computation](../analysis/study.py) · [Numerical outputs](../analysis/study.json) · [Model](../sql/models.sql)
