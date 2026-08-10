# US Economic Indicators Intelligence Pipeline

This repository implements a full data pipeline and AI-powered analytics assistant for US macroeconomic indicators sourced from the Federal Reserve Economic Data (FRED) API.

The project ingests monthly economic time series, transforms the raw FRED payload into a clean analytics table, validates the quality of the data, loads it into a PostgreSQL database, exports a dataset for Tableau, trains CPI prediction models, and exposes a Flask web assistant that answers natural-language questions over the database.

## Project Goal

The main objective is to support economic intelligence and data-driven answers about the US economy using four main building blocks:

- A FRED data extraction layer
- A transformation and validation pipeline
- A PostgreSQL persistence and reporting layer
- A Groq-powered natural language assistant for database querying and response generation

The project is designed for a data science / analytics / dashboarding workflow around economic indicators such as:

- CPI (Consumer Price Index)
- Unemployment rate
- Federal Funds rate
- GDP
- Consumer sentiment

## Business and Technical Use Case

This system answers questions such as:

- What was the unemployment rate at a particular month or year?
- How did CPI and interest rates move over time?
- What is the relationship between macro indicators and inflation?
- Which model best predicts CPI from a subset of macro indicators?

The web assistant can accept a plain-English question, translate it to SQL via Groq/Llama, run the query against PostgreSQL, and return a human summary back to the user.

## Data Source

The project uses the FRED API endpoint:

- https://api.stlouisfed.org/fred/series/observations

The series currently requested are:

- CPIAUCSL -> cpi
- UNRATE -> unemployment
- FEDFUNDS -> fed_funds
- GDP -> gdp
- UMCSENT -> consumer_sentiment

Those series are normalized by the pipeline into a wide table with a date dimension and one economic metric per column.

## Repository Structure

```text
.
├── extract.py                # FRED extraction and raw response persistence
├── transform.py              # Converts raw series rows into wide economic table
├── validate.py               # Performs row-level data quality checks
├── load.py                   # Loads raw and cleaned tables into PostgreSQL
├── etl_pipeline.py           # Orchestrates extract -> transform -> validate -> load
├── train_model.py            # Trains Linear Regression and Random Forest CPI models
├── ai_assistant.py            # CLI-based Groq question-answering assistant
├── web_assistant.py          # Flask web UI and API-like natural-language assistant
├── api.py                    # Present but currently empty placeholder for API layer expansion
├── export_for_tableau.py     # Exports the cleaned dataset for Tableau consumption
├── list_models.py            # Lists available Gemini-supported generateContent models
├── quick_test.py             # Lightweight pipeline smoke test using all stages
├── tests/test_pipeline.py    # Unit tests for transform and validate behavior
├── data/                     # Raw JSON, prediction exports, and Tableau-ready CSV
├── models/                   # Serialized ML models and metrics JSON files
├── logs/                     # Runtime pipeline logs
└── requirements.txt          # Python dependencies
```

## ETL Pipeline

The application follows a classic ETL pattern:

### 1. Extract

The extraction entry point is implemented in [extract.py](extract.py) and uses the FRED API key from the environment.

- It loops over the configured FRED series IDs.
- It retries API calls.
- It stores the raw JSON payload in the data directory.
- It can reload from saved disk data when a fresh download is not requested.

### 2. Transform

The transformation in [transform.py](transform.py):

- Creates a pandas DataFrame from the raw FRED JSON records.
- Restricts to date, value, and series_id columns.
- Converts the special placeholder value `.` to missing values.
- Converts numeric text to numeric values.
- Maps series IDs to a stable column naming scheme:
  - `CPIAUCSL` -> `cpi`
  - `UNRATE` -> `unemployment`
  - `FEDFUNDS` -> `fed_funds`
  - `GDP` -> `gdp`
  - `UMCSENT` -> `consumer_sentiment`
- Pivot records into a wide table by date.
- Backfills GDP where needed.
- Drops rows that are missing core indicator values required by downstream modeling.

### 3. Validate

The data validation code in [validate.py](validate.py):

- Checks for required columns.
- Drops rows with nulls in core training columns.
- Tracks `consumer_sentiment` null rates as a validation issue instead of deleting them.
- Removes invalid unemployment rates outside 0-100.
- Removes negative federal funds rates.
- Removes rows with non-positive CPI or GDP.
- Removes dates outside the realistic year range.

The returned pair is:

- A cleaned DataFrame
- A dictionary of quality issues found during the validation pass

### 4. Load

The loading stage in [load.py](load.py):

- Creates a PostgreSQL SQLAlchemy engine from environment variables.
- Writes `raw_economic_data` from raw records.
- Writes the validated wide table into the `cleaned_economic_data` table.

The project is configured to persist two database tables:

- `raw_economic_data`
- `cleaned_economic_data`

## ML and Forecasting Work

The training logic lives in [train_model.py](train_model.py).

It loads the cleaned economic table from PostgreSQL and trains two models to predict CPI:

- Linear Regression
- Random Forest Regressor

The feature set used is:

- Unemployment
- Fed funds
- Consumer sentiment

The target variable is:

- CPI

The model comparison reports:

- Mean Absolute Error
- Root Mean Squared Error
- R2 score on train and test sets
- Overfitting gap

The selected model output is persisted to the [models](models/) directory:

- `linear_regression.pkl`
- `random_forest.pkl`
- `linear_regression_metrics.json`
- `random_forest_metrics.json`

Predictions are exported to [data/predictions.csv](data/predictions.csv) after model training.

## AI Assistant Features

### CLI Assistant

The CLI assistant in [ai_assistant.py](ai_assistant.py) implements a question answering flow:

- `question_to_sql(question)` asks Groq/Llama to generate a SQL query from a natural-language question.
- `run_sql(sql, engine)` executes the query against PostgreSQL.
- `result_to_answer(question, sql_result)` asks Groq for a plain-English answer.
- `ask(question, engine)` orchestrates the whole flow.

### Flask Web Assistant

The web UI in [web_assistant.py](web_assistant.py) exposes the same capability over HTTP.

Highlights:

- Flask App: `app = Flask(__name__)`
- Groq/OpenAI-compatible client configured with the `GROQ_API_KEY`
- A schema specification used to instruct SQL generation through LLM text
- A natural language `run_pipeline(question)` function that converts a question into SQL, executes it against PostgreSQL, and formats the answer
- A simple HTML form integrated directly in the Python file

The Flask app is the main runtime entry point intended for deployment.

### How the Assistant Actually Works

The assistant never lets the LLM touch the database directly. It only ever does two jobs, and ordinary Python code does everything in between:

1. **Question → SQL.** `question_to_sql(question)` sends the user's plain-English question, plus a description of the `cleaned_economic_data` schema, to the LLM and asks it to return only a SQL query.
2. **SQL → result.** `run_sql(sql, engine)` executes that exact query against PostgreSQL using SQLAlchemy — this is plain, controlled database code, not the LLM.
3. **Result → English.** `result_to_answer(question, sql_result)` sends the numeric result back to the LLM a second time and asks it to phrase the answer as a normal sentence.

Keeping SQL generation and SQL execution as two separate steps is what makes the failure-handling in `ask(question, engine)` possible: a bad or nonsensical SQL query can be caught before it ever reaches the database, and a database error can be caught before it reaches the user.

### Example Conversation

```
You: What was the unemployment rate in 2020?

Assistant (step 1 — question_to_sql):
  SELECT AVG(unemployment) FROM cleaned_economic_data
  WHERE EXTRACT(YEAR FROM date) = 2020;

Assistant (step 2 — run_sql):
  runs the query against PostgreSQL, gets back a single average value

Assistant (step 3 — result_to_answer):
  "In 2020, the average US unemployment rate was approximately 8.1%,
  reflecting the sharp rise driven by the COVID-19 downturn."
```

### Handling a Confusing or Unanswerable Question

Not every question maps cleanly onto the schema. Two kinds of failure are handled instead of crashing the app:

- **A vague question** (e.g. "what about the lowest?" with no year or column specified) — the LLM is prompted to ask for clarification rather than guess, so the assistant responds with something like *"Could you confirm which year or indicator you mean?"* instead of returning a made-up number.
- **A genuine API failure** — during testing, Groq/Gemini's free-tier daily quota was exhausted mid-session, returning an HTTP 429 (`RESOURCE_EXHAUSTED`) error. This is caught by `ask()`'s try/except around the LLM calls, logged, and reported back as a friendly failure message instead of taking down the Flask process. This is the project's required "handle at least one thing going wrong without crashing" case.

## API and Web Deployment

A deployment definition is included in [render.yaml](render.yaml).

It is configured for Render deployment:

- Runtime: Python
- Web service name: `us-economic-indicators-assistant`
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn web_assistant:app`

The service expects environment variables for:

- `GROQ_API_KEY`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `PYTHON_VERSION`

The database credentials are used by both the data load layer and the assistant to connect to PostgreSQL.

## Data and Export Assets

The workspace contains runtime and export artifacts:

- `data/raw_response.json` (raw FRED API observation payload)
- `data/tableau_economic_data.csv` (Tableau export)
- `data/predictions.csv` (model prediction evaluation output)

## Validation and Test Coverage

The repository includes tests in [tests/test_pipeline.py](tests/test_pipeline.py) to validate the transformation and validation contract.

The test coverage currently checks that:

- `transform_data()` returns a pandas DataFrame
- expected clean economic columns exist
- missing values become numeric NaNs
- transformed CPI data is numeric
- validation accepts clean data
- null consumer sentiment is reported but preserved
- invalid unemployment values are removed
- invalid Fed funds values are removed
- zero or invalid CPI/GDP rows are filtered
- missing required columns raise a `ValueError`

## How This Project Was Tested

Testing happened at two levels:

**1. Automated pipeline tests (`pytest tests/test_pipeline.py -v`).** These are not written after the fact to always pass — they genuinely caught two real bugs during development: a column-naming mismatch in `transform_data()`, and a `KeyError` caused by FRED's `.` missing-value placeholder not yet being converted to `NaN` before `validate_data()` ran. Both were fixed in `transform.py`, and the full suite passes 10/10 on the current code.

**2. Manual and logic-driven testing of the AI assistant.** Since SQL generated by an LLM can't be unit-tested the same way as deterministic code, the assistant was verified by hand: confirming a normal question produces a correct, working SQL query and a sensible plain-English answer (see the example conversation above), and confirming that a vague question or an exhausted API quota is caught and reported gracefully instead of crashing the Flask app (see "Handling a Confusing or Unanswerable Question" above).

**3. Smoke testing (`quick_test.py`).** A lightweight end-to-end run of extract → transform → validate → load used during development to sanity-check the whole pipeline quickly without running the full test suite.

## What I Would Improve With More Time

- Add a dedicated automated test for the AI assistant's SQL-generation step itself — asserting that a known question reliably produces valid, safe SQL, rather than only checking it by hand.
- Add cross-validation / hyperparameter tuning to `train_model.py` instead of relying on a single train/test split, to further reduce the Random Forest's overfitting gap.
- Add a second LLM provider as an automatic fallback (e.g. fall back from Groq to Gemini, or vice versa) so the assistant keeps working if one provider's free-tier quota is exhausted.
- Finish out `api.py` as a proper, documented API layer (it's currently a placeholder) so the trained model can be queried directly, not only through the natural-language assistant.
- Add monitoring/alerting to the scheduled GitHub Actions pipeline so a failed run notifies someone, instead of only being visible by checking the Actions tab.

## Dependencies

The project depends on the libraries declared in [requirements.txt](requirements.txt) and the environment exported from the selected Python environment.

Core dependencies include:

- Flask
- openai / Groq client API access
- SQLAlchemy
- psycopg2
- pandas
- scikit-learn
- joblib
- python-dotenv
- requests
- gunicorn

## Environment Setup

The project expects environment variables for external services, especially:

- `FRED_API_KEY` for FRED data access
- `GROQ_API_KEY` for the natural language assistant
- PostgreSQL connection variables for database access

A `.env` file is part of the current workspace configuration and is used through `python-dotenv`.

## How to Run

Typical local development flow:

1. Install requirements:

```bash
pip install -r requirements.txt
```

2. Create a PostgreSQL database and set the environment variables.

3. Run the ETL pipeline:

```bash
python etl_pipeline.py
```

4. Train and evaluate models:

```bash
python train_model.py
```

5. Launch the Flask assistant locally:

```bash
python web_assistant.py
```

6. Browse the assistant at the root page of the Flask service.

## Project Status

This project is a complete macroeconomic intelligence stack with data extraction, transformation, validation, PostgreSQL persistence, Tableau export, ML evaluation, and a natural-language web assistant experience.

It is production-shaped in structure, with the main runtime path intended for Render deployment and the analytics dataset designed to support business intelligence and economic reporting questions.