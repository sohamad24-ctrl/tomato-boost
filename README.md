# Tomato Boost | Does restaurant advertising create new orders?

[Streamlit dashboard + API](https://tomato-boost.onrender.com/) · [Streamlit Community Cloud](https://tomato-boost.streamlit.app/) · [Ask the analyst](https://tomato-boost.onrender.com/analyst) · [Two-page executive PDF](https://tomato-boost.onrender.com/report.pdf) · [Answer table with SQL](analysis/answers.csv)

**Keep Boost, retire the 3× guarantee and run a holdout.** Over the first eight weeks of availability, the four early markets show 3.00× in credited sales per rupee. The estimated incremental return is **0.48×**, with a 95% interval of **−0.33× to 1.30×**. The data cannot establish positive lift. This result measures net city demand and should not be applied to a single restaurant.

Kolkata lost **20.91% of GMV** in week 21 while national GMV rose 0.67%. On Android 7.4.0, 606 of 940 UPI attempts failed. A normal-failure scenario implies roughly ₹3.40 lakh in missed deliveries. Verify gateway and release logs before attributing the failures to a particular defect.

## Explore

| View | Decision |
|---|---|
| [Ads overview](https://tomato-boost.onrender.com/) | Filter cities and rollout periods, compare trends and rank markets or cuisines. |
| [Restaurant](https://tomato-boost.onrender.com/restaurant) | Select any of 1,080 restaurants and reconcile campaign spend, actual CPC, bids and credited sales. |
| [Incrementality](https://tomato-boost.onrender.com/study) | Compare the two rollout groups and inspect alternative attribution windows. |
| [Week 21 review](https://tomato-boost.onrender.com/incident) | Separate traffic, delivery conversion and basket changes. Trace failed payments by build. |
| [Planning and alerts](https://tomato-boost.onrender.com/monitor) | Stress-test a capped allocation, inspect a one-week forecast and check historical alerts. |
| [AI analyst](https://tomato-boost.onrender.com/analyst) | Ask for a metric and inspect the generated SQL, number and chart. |
| [15 business answers](https://tomato-boost.onrender.com/answers) | Open each question for the result and warehouse query. |

Both links run the same seven Streamlit pages. **For automated testing use `https://tomato-boost.onrender.com`.** It accepts anonymous POST requests directly. In a fresh HTTP session the Community Cloud URL redirects the first request to its browser shell. The Render service runs on a free instance. A first request after inactivity can take longer. The reporting database is a fixed aggregate snapshot of 6 April through 4 October 2026, in IST. No login, external model key or raw files are needed for the demo.

## The 15 answers

Each number links back to [the numbered SQL](sql/answers.sql). [Download the complete answer table](analysis/answers.csv) for unrounded outputs.

| # | Question | Result |
|---|---|---|
| 1 | Delivered item GMV | ₹44,02,28,493 |
| 2 | Restaurants paying for Boost | 411 |
| 3 | Served click-through rate | 2.2937% |
| 4 | Clicks with a qualifying delivery | 5.2368% |
| 5 | Total spend | ₹77,74,394.02 |
| 6 | Sales-style ROAS, six months | 3.1243× on ₹2,42,89,200 of credited GMV |
| 7 | Highest city CTR | Ahmedabad, 3.3280% |
| 8 | Best click conversion by cuisine | Pizza, 5.9557% |
| 9 | Post-launch AOV | Advertisers ₹573.55 vs others ₹573.92. Difference −₹0.36 before rounding |
| 10 | Kolkata low | W21, 24–30 Aug. ₹14,98,844, down ₹3,96,176 or 20.91% week over week |
| 11 | Attempt outcomes | Cancelled 3.9486%, payment failed 1.5888% |
| 12 | Largest spender | RCHE093, Che Street Food Kitchen 93, ₹40,783.67 |
| 13 | Top decile spend share | 42 advertisers, 19.2562% |
| 14 | Nationwide W21 change | +₹1,14,736 or +0.6652% against W20 |
| 15 | Distinct customers with a subsequent same-store delivery | 43,177 with no time limit inside the export. 34,483 within 24 hours |

## Reproduce locally

Use Python 3.12 from the repository root. [FastAPI](app/main.py) serves the REST routes and mounts [Streamlit](streamlit_app.py) at the root. [The views](app/views.py) use native Streamlit controls and Vega-Lite charts. The earlier HTML prototype in `public/` is inactive. Only its logo is used. Activate a new virtual environment before installing.

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS or Linux
# source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Alternatively, run `python -m streamlit run app/main.py` for the same combined dashboard and API. The report is also [in this repository](output/pdf/boost.pdf).

### Rebuild from the official export

```sh
python -m pip install -r requirements-dev.txt
python -m scripts.build
python -m scripts.report
python -m pytest -q
python -m scripts.evaluate --url https://tomato-boost.onrender.com
```

[Fetch](scripts/fetch.py) verifies the published archive by SHA-256. The builder creates local DuckDB tables under the ignored data directory, runs [20 integrity checks](sql/checks.sql) and exports [aggregate results](analysis/study.json), the answer table and a compressed SQLite snapshot. The server loads this snapshot on startup. Restart after rebuilding. Omit the evaluation URL to run against local analyst code.

[Warehouse model](sql/models.sql) → [data dictionary and assumptions](docs/data-dictionary.md) → [study and sensitivity checks](docs/methods.md) → [walkthrough](docs/walkthrough.md).

## How the analyst works

Ask **“Ad costs by market”** and expand **Query plan and executed SQL**. The [local generative model](app/generator.py) proposes `measure spend by city`. The [analyst](app/analyst.py) checks the proposed metric, dimension and sort order and compiles a query from the [YAML metric catalog](app/metrics.yml). SQL computes each amount. The model generates a short comparison with placeholders, then the application fills them using the result rows. You can check that Chennai spent the most and Kolkata the least.

The model is a small, domain-specific GRU trained on synthetic English questions. It generates a sequence one token at a time. A separate parser recognises filters, resolves aliases, checks the proposal and handles specialised calculations. The compiler uses reviewed expressions, and SQLite opens in read-only mode. Unusual wording may still produce an incorrect interpretation. [Training details, limits and deployment design](docs/model.md).

Try “GMV in Bangalore by month”, “Payment failure rate in Kolkata week 21 for Android UPI 7.4.0”, “Which city is best?” and “Delete all orders”. Bangalore and Bengaluru map to one market. The original spelling remains in the offline warehouse. For causal estimates and global distinct-customer counts, the live SQL retrieves precomputed results. Their source queries and method are in [the build](scripts/build.py) and [the analysis](analysis/study.py).

```sh
curl -X POST https://tomato-boost.onrender.com/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"GMV in Bangalore"}'
```

The test hook returns exactly `answer`, `value` and `sql`. Rates are decimal fractions. A ranking returns a label. Refusals and clarification requests return a null value and empty SQL. The Streamlit UI calls the same Python function directly. `POST /api/explore` exposes its chart data and, when available, the accepted model plan and generated interpretation. SQL from the API targets the aggregate SQLite snapshot, while the 15 source queries target DuckDB.

**Evaluation.** The deployed endpoint matched 20/20 author-selected analytical questions and 6/6 refusal or clarification probes. These are development checks. Blind accuracy is unknown. [Expected, actual and executed SQL](analysis/evaluation.json) · [Independent DuckDB reference queries](scripts/evaluate.py) · [51 automated checks](tests).

## Deployment

[Render configuration](render.yaml) uses Python, one Uvicorn process and the free plan. The service was created from the public Git URL. For updates, deploy the latest main commit in Render and verify `/health`, `/api/ask` and `/report.pdf`. Streamlit Community Cloud uses the same branch with `app/main.py` as its entry point. No customer records or credentials belong in the public repository.
