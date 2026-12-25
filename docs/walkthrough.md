# Twenty-minute walkthrough

This is a study guide. Explain each choice in your own words and trace any figure back to its query.

## Minutes 0–3 · Frame the decision

Open [Ads overview](https://tomato-boost.onrender.com). Which orders would have happened anyway? A click establishes a sequence of events. It does not answer the counterfactual. State what you would do about the 3× pitch and why. Show the cost and GMV in the same time period.

## Minutes 3–6 · Trace a number

Open [Q6](../sql/answers.sql) and [models.sql](../sql/models.sql). Explain why a join on restaurant alone multiplies clicks by orders. Walk through one shopper with two earlier clicks, one delivery and one cancellation. Only the last qualifying click gets credit. The cancellation counts in the attempt denominator. Explain why a click can earn more than one order but converts at most once.

Run “GMV in Bangalore” and “GMV in Bengaluru”. Both use Bengaluru as a shared market. The source label remains available in the warehouse. Distinguish aliases from the 1,200 excess order rows.

## Minutes 6–11 · Defend the incrementality estimate

Use [the two lines](https://tomato-boost.onrender.com/study). Identify 1 June and 27 July. What would break this comparison? A change in weather, festivals or pricing that affected only the early group could violate parallel trends. The late group stops being a useful untreated comparison on 27 July. Explain the difference between adoption and availability.

The estimate is 59.1 extra deliveries per treated city-week. Multiply by 4 cities and 8 weeks to get 1,891 deliveries. Estimate GMV separately and divide by the same scope of ad spend. Because rollout varied at the city level, the uncertainty comes from nine city changes. The interval includes zero. A credible next step is a randomized holdout with contribution margin as the decision metric.

## Minutes 11–14 · Investigate the incident

Select Kolkata and Week 21, then [open the incident](https://tomato-boost.onrender.com/incident). Why is the national number positive? Other markets gained more than Kolkata lost. Show conversion first. Check the same payment method on iOS and other methods on the affected Android build. Explain which evidence points to a checkout failure and which evidence you would still need to attribute it to code. The 86% loss estimate is a scenario with a retry caveat.

## Minutes 14–18 · Demonstrate the analyst

Open [AI analyst](https://tomato-boost.onrender.com/analyst). Ask **“Ad costs by market”** and open **Query plan and executed SQL**. Walk through what happened.

1. A small neural model read the words and pairs of words. Its decoder generated `measure spend by city`, one token at a time. “Market” became the city dimension.
2. The application checked that plan against the requested scope and [metric definitions](../app/metrics.yml). It selected the reviewed expression `sum(spend)` and grouped the rows by city.
3. The read-only database computed the numbers. Chennai spent ₹11,67,182.98. Kolkata spent ₹6,15,028.95. The model generated comparison wording and the application filled the placeholders with these query results.
4. Explain the boundaries. A separate parser handles unsupported plans and specialised calculations. The [live evaluation](../analysis/evaluation.json) records 17 accepted plans and 19 generated interpretations across 20 questions. The accuracy score measures the whole system.

**How does it scale?** DuckDB does the expensive work once when the snapshot is built. It resolves duplicate orders, credits qualifying clicks and exports aggregate tables. The app queries 196,560 restaurant-days and smaller breakdowns. It caches repeated dashboard selections and loads the model weights once per process. This is a fixed six-month snapshot. For a larger, continuously updated service, rebuild affected days when late orders arrive, version the snapshot, and add workers with session affinity after measuring load. [More detail](model.md).

Ask “Which city has the highest CTR?” and expand the SQL. Try “Which city is best?” and “Delete all orders”. Explain why guardrails do not rely on trusting user text. The program chooses among reviewed metric expressions, validates dimensions and opens the aggregate database in read-only mode.

**Real failure seen during development.** “Who spent the most on ads?” initially returned total spend across all restaurants. The parser recognized spend but missed the ranking dimension. We mapped that phrase to restaurant ranking and verified RCHE093 and ₹40,783.67. Another failure came from interpreting “at least once” as a location. Both illustrate why valid SQL can answer the wrong question.

Inspect [the evaluation](../analysis/evaluation.json). The 20 analytical questions were author-selected. They compare against independent warehouse queries. They do not establish accuracy on arbitrary English. An extension would test paraphrases written by other analysts and ask clarifying questions for unsupported filters.

## Minutes 18–20 · Recommend an action

Use the [budget scenario](https://tomato-boost.onrender.com/monitor). Why not simply move all spend to Jaipur? Average credited ROAS can fall as spend rises and may include organic demand. A capped test limits exposure. Mention the six-of-eight forecast coverage and show one alert. End with a clear decision on ads and a separate action for the checkout incident.

## Useful references

- [15 queries](../sql/answers.sql) and [answer table](../analysis/answers.csv)
- [Data dictionary](data-dictionary.md) and [measurement choices](methods.md)
- [Read-only parser](../app/analyst.py) and [tests](../tests/test_app.py)
