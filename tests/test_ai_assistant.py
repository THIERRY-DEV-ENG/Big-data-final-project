import os
import sys
import pytest


sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ai_assistant import ask, question_to_sql, run_sql


def test_question_to_sql_is_completed(monkeypatch):
    """Mocks the Groq API call to test if the Text-to-SQL logic compiles correctly."""
    def fake_call_groq_with_retry(prompt, max_retries=3):
        return "SELECT * FROM cleaned_economic_data LIMIT 5;"

    monkeypatch.setattr("ai_assistant.call_groq_with_retry", fake_call_groq_with_retry)
    sql = question_to_sql("What was the CPI in 2022?")
    assert sql.strip().startswith("SELECT")
    assert "cleaned_economic_data" in sql



def test_ask_handles_cannot_answer(monkeypatch):
    """Verifies that the fallback safety switch gracefully blocks out-of-bounds questions."""
    def fake_question_to_sql(question):
        return "CANNOT_ANSWER"

    monkeypatch.setattr("ai_assistant.question_to_sql", fake_question_to_sql)
    answer = ask("Tell me about galaxies", engine=None)
    assert "I can't answer that" in answer or "I don't have tracking records" in answer


def test_ask_handles_sql_error(monkeypatch):
    """Verifies that database execution anomalies are intercepted safely without a crash."""
    def fake_question_to_sql(question):
        return "SELECT * FROM cleaned_economic_data"

    def fake_run_sql(sql, engine):
        return "SQL_ERROR"

    monkeypatch.setattr("ai_assistant.question_to_sql", fake_question_to_sql)
    monkeypatch.setattr("ai_assistant.run_sql", fake_run_sql)
    answer = ask("What about CPI?", engine=None)
    assert "trouble running that query" in answer or "couldn't run that query" in answer
