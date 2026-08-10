# Final Project Report

## 1. Overview

This project analyzes US macroeconomic indicators from the FRED API. The dataset contains monthly observations for CPI, unemployment, the federal funds rate, GDP, and consumer sentiment. The main data science question is whether CPI can be predicted from the other macro indicators, and which model makes the strongest forecasts.

## 2. Data Cleaning and Validation

The raw FRED responses were normalized into a wide monthly table. The transformation step converted the raw FRED JSON observations into a single row per month with one column per series. The validation step removed rows that had impossible values, missing required values in the model feature area, or clearly invalid economic values.

Examples of validation rules:

- Reject rows where CPI or GDP is non-positive.
- Reject rows where unemployment is outside a realistic range.
- Reject rows where the federal funds rate is negative.
- Preserve consumer sentiment rows where the value is missing, but flag the null count instead of forcing a crash.

These decisions were made so the cleaned dataset would be suitable for training models and for answering business questions.

## 3. Exploratory Data Analysis

The EDA showed that the final dataset contains 863 rows and 6 columns. The dataset is monthly and spans the economic indicators selected for the study. The CPI series is the target for prediction, while unemployment, fed funds, GDP, and sentiment are candidate explanatory features.

The notebook and generated EDA images show that CPI and federal funds have a visible relationship over time, while GDP and sentiment show patterns that are useful for interpretation. The data also reveals that sentiment is reported later than the other indicators, explaining why some early rows have missing values.

## 4. Machine Learning

Two models were trained to predict CPI:

- Linear Regression
- Random Forest Regressor

The metrics produced by the pipeline are:

- Linear Regression: MAE 47.45, RMSE 63.65, R2 test 0.44, R2 train 0.46
- Random Forest: MAE 27.20, RMSE 43.51, R2 test 0.74, R2 train 0.78

The Random Forest model performed better because it produced a larger test R2 score and lower prediction error.

## 5. Overfitting and Underfitting Check

The training script reports a training/test R2 gap and also evaluates multiple Random Forest max_depth settings. This is used as the overfitting/underfitting proof. Training and test scores are compared side by side, and the selected max_depth was the most stable configuration that did not show a severe train/test gap.

## 6. Tableau Dashboard

The project exports a Tableau-ready CSV file from the cleaned data and writes it to data/tableau_economic_data.csv. The workspace includes EDA image artifacts, but the Tableau dashboard itself has not yet been published publicly in this repository state. A Tableau Public dashboard must be published externally and linked before the final PDF report is complete.

## 7. AI Assistant

The assistant takes a natural-language question, asks the Groq LLM to convert it into SQL according to the cleaned table schema, runs the SQL against PostgreSQL, and then asks the model to summarize the result as plain English.

Example:

Question: "What was the CPI level in 2020?"
Answer: The assistant would generate a SQL query against the cleaned_economic_data table, execute it, and answer with the returned numerical result translated into natural language.

The assistant is designed to handle a confusing question or a question that cannot be answered from the schema. In that path, the SQL generation step returns a non-query response and the application responds safely instead of crashing.

## 8. Testing

The current test suite validates transformation and validation contracts in the pipeline. The tests confirm that transformation returns a DataFrame with the expected columns and that validation accepts clean data while rejecting invalid or missing required fields.

## 9. What I Would Improve with More Time

With more time, the project would include a published Tableau Public dashboard with screenshots in the final PDF, more AI assistant regression tests, a fuller data-quality audit, and more polished model tuning.
