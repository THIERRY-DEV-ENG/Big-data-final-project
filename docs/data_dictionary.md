# Data Dictionary

This data dictionary describes the cleaned economic analytics table used across the pipeline, machine-learning stage, Tableau export, and the AI assistant.

## Table: cleaned_economic_data

| Column | Type | Meaning |
| --- | --- | --- |
| date | DATE | The month represented by the observation. A monthly timestamp used as the time dimension. |
| cpi | FLOAT | Consumer Price Index, used as the inflation indicator and the main target for model prediction. |
| unemployment | FLOAT | US unemployment rate, expressed as a percentage. |
| fed_funds | FLOAT | Federal Funds effective rate, expressed as a percentage. |
| gdp | FLOAT | US Gross Domestic Product, reported in billions of US dollars. |
| consumer_sentiment | FLOAT | University of Michigan Consumer Sentiment Index. This series may be missing for early reporting months. |

## Source and quality notes

- Data is sourced from the FRED API using multiple series IDs.
- The raw API response is stored separately before transformation.
- The cleaned table is used for ML, the Tableau export, and SQL question answering through the AI assistant.
- Rows are removed or corrected during validation when core values are impossible or non-sensical.
