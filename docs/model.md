# How the analyst answers questions

Try **“Which market had the highest ad outlay?”** in the [live analyst](https://tomato-boost.onrender.com/analyst). The headline is **Chennai**. The query sums spend by city and ranks the results. Expand **Query plan and executed SQL** to check how it got there.

## What the model generates

The [decoder](../app/generator.py) starts with a representation of the words and adjacent word pairs in a question. A gated recurrent unit (GRU) keeps a running record of the tokens it has generated. At each step it picks the most likely next token until it emits the stop token or reaches a length limit. For the example above, its proposed plan is `measure spend by city sort desc`.

| Step | What happens | Where to check |
|---|---|---|
| Scope | Extract the requested dates, markets, restaurants and supported segments. Bangalore, Bengaluru and BLR refer to one market. | [Parser](../app/analyst.py) |
| Plan | Generate a candidate measure, grouping and optional ranking. Reject malformed plans, out-of-catalog fields and plans with a minimum token probability below 0.72. This threshold is a heuristic. | [Inference](../app/generator.py) |
| Validation | Check the candidate against the wording, an independent phrase matcher and a weighted nearest-example classifier. Ask for clarification when the measure or scope remains unclear. Use dedicated logic for study estimates and specialised comparisons. | [Catalog](../app/metrics.yml) |
| Calculation | Compile reviewed metric expressions and validated filters. Execute the query against an immutable SQLite snapshot. User text and model output cannot supply arbitrary SQL. | [Storage](../app/store.py) |
| Interpretation | Generate a short sentence about a single result, a range or a change. Check its placeholders and fill them using the returned labels and values. Suppress monthly trend commentary for partial periods. | [Charts and results](../app/views.py) |

The plan is a short instruction in a restricted vocabulary. The compiler produces SQL. The model also generates wording based on the result shape and metric family. Its vocabulary is narrow, and advice can repeat. It cannot discover a mechanism behind a decline or calculate causal lift by itself.

## Training and evaluation

The [training script](../scripts/train.py) uses 24,650 synthetic question and plan pairs, plus 80 explanation examples repeated 26 times for 2,080 training pairs. It uses the metric vocabulary and generated paraphrases. The model has 457,145 trainable parameters. It runs locally in NumPy from [compressed weights](../app/boost_gru.npz). Neither training nor inference requires a hosted model key.

To retrain, use a separate Python 3.12 environment at the repository root. This command sequence replaces the local weights. Restart the service after training.

```sh
python -m pip install -r requirements-dev.txt torch==2.8.0
python -m scripts.train
python -m pytest -q
```

The [live evaluation](../analysis/evaluation.json) compares the public API with [separate DuckDB queries](../scripts/evaluate.py). The system returned the expected headline for 20 of 20 development questions and handled all six clarification and refusal probes. Seventeen responses exposed an accepted generated plan. Nineteen included a generated interpretation. Those two counts measure usage. The study did not score the model separately. The evaluation also checks that the chart endpoint and the submission endpoint agree on the headline and SQL.

The questions were selected during development. Hidden-question accuracy is unknown. A plausible SQL query can still answer the wrong question, especially with an unfamiliar synonym or a complex comparison. A stronger evaluation would reserve questions written independently by analysts and score metric, filter, ranking and narrative correctness separately.

## What scales and what remains to test

The [warehouse](../sql/models.sql) reads 1,656,881 source rows across seven tables. It resolves duplicates, computes last-click attribution and aggregates the results before deployment. A 3.8 MB compressed snapshot serves 196,560 restaurant-days, 19,602 checkout breakdowns and 4,920 traffic breakdowns. The service loads weights once per process and caches up to 96 dashboard selections. Refreshing the snapshot requires rebuilding it and restarting the service.

This demo uses one process per host. Its restaurant selector filters public aggregates. A production restaurant portal would need authenticated access and restaurant-level authorisation. For frequent updates, rebuild affected dates including the attribution window for late orders, check the new snapshot and switch versions atomically. Measure latency and memory under concurrent load before scaling out. Keep each Streamlit session on the same replica.
