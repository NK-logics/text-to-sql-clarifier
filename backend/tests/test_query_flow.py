from app.core.exceptions import SQLExecutionError
from app.schemas.clarification import ClarificationResult
from app.schemas.sql_generation import SQLGenerationResult
from app.services import orchestrator


async def _fake_schema_description():
    return "customers(id, name)\norders(id, customer_id, amount)"


def test_ambiguous_question_asks_for_clarification(client, monkeypatch):
    monkeypatch.setattr(orchestrator, "get_schema_description", _fake_schema_description)
    monkeypatch.setattr(
        orchestrator.clarification_service,
        "check_ambiguity",
        lambda q, schema: ClarificationResult(
            is_ambiguous=True,
            reason="Multiple ways to define 'best'.",
            clarification_question="By revenue or order count?",
        ),
    )

    response = client.post("/api/v1/query", json={"question": "Who are our best customers?"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "clarification_needed"
    assert body["clarification_question"] == "By revenue or order count?"
    assert body["conversation_id"]


def test_unambiguous_question_returns_full_answer(client, monkeypatch):
    monkeypatch.setattr(orchestrator, "get_schema_description", _fake_schema_description)
    monkeypatch.setattr(
        orchestrator.clarification_service,
        "check_ambiguity",
        lambda q, schema: ClarificationResult(is_ambiguous=False),
    )
    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "generate_sql",
        lambda q, schema: SQLGenerationResult(
            sql_query="SELECT id, name FROM customers", explanation="Lists all customers."
        ),
    )

    async def fake_execute_query(sql):
        assert "LIMIT" in sql.upper()  # guard must have injected one
        return [{"id": 1, "name": "Aarav Sharma"}]

    monkeypatch.setattr(orchestrator, "execute_query", fake_execute_query)
    monkeypatch.setattr(
        orchestrator.nl_answer_service, "summarize_result", lambda q, rows: "There is 1 customer: Aarav Sharma."
    )

    response = client.post("/api/v1/query", json={"question": "List all customers"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["sql_query"].upper().startswith("SELECT")
    assert body["row_count"] == 1
    assert body["answer"] == "There is 1 customer: Aarav Sharma."


def test_clarification_answer_resolves_the_conversation(client, monkeypatch):
    monkeypatch.setattr(orchestrator, "get_schema_description", _fake_schema_description)
    monkeypatch.setattr(
        orchestrator.clarification_service,
        "check_ambiguity",
        lambda q, schema: ClarificationResult(
            is_ambiguous=True, reason="ambiguous", clarification_question="By revenue or count?"
        ),
    )

    first = client.post("/api/v1/query", json={"question": "Who are our best customers?"})
    conversation_id = first.json()["conversation_id"]
    assert first.json()["status"] == "clarification_needed"

    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "generate_sql",
        lambda q, schema: SQLGenerationResult(sql_query="SELECT id FROM customers", explanation="ok"),
    )

    async def fake_execute_query(sql):
        return [{"id": 1}]

    monkeypatch.setattr(orchestrator, "execute_query", fake_execute_query)
    monkeypatch.setattr(orchestrator.nl_answer_service, "summarize_result", lambda q, rows: "Answer.")

    second = client.post(
        "/api/v1/query", json={"question": "By revenue", "conversation_id": conversation_id}
    )

    assert second.status_code == 200
    assert second.json()["status"] == "answered"
    assert second.json()["conversation_id"] == conversation_id


def test_sql_execution_failure_triggers_repair_then_succeeds(client, monkeypatch):
    monkeypatch.setattr(orchestrator, "get_schema_description", _fake_schema_description)
    monkeypatch.setattr(
        orchestrator.clarification_service,
        "check_ambiguity",
        lambda q, schema: ClarificationResult(is_ambiguous=False),
    )
    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "generate_sql",
        lambda q, schema: SQLGenerationResult(
            sql_query="SELECT bad_column FROM customers", explanation="broken"
        ),
    )
    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "repair_sql",
        lambda q, schema, failed_sql, db_error: SQLGenerationResult(
            sql_query="SELECT id FROM customers", explanation="fixed"
        ),
    )

    call_count = {"n": 0}

    async def fake_execute_query(sql):
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise SQLExecutionError("column bad_column does not exist")
        return [{"id": 1}]

    monkeypatch.setattr(orchestrator, "execute_query", fake_execute_query)
    monkeypatch.setattr(orchestrator.nl_answer_service, "summarize_result", lambda q, rows: "Fixed answer.")

    response = client.post("/api/v1/query", json={"question": "List customer ids"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert call_count["n"] == 2  # first attempt failed, repair succeeded
    assert "bad_column" not in body["sql_query"]


def test_sql_execution_failure_exhausts_retries_and_returns_error(client, monkeypatch):
    monkeypatch.setattr(orchestrator, "get_schema_description", _fake_schema_description)
    monkeypatch.setattr(
        orchestrator.clarification_service,
        "check_ambiguity",
        lambda q, schema: ClarificationResult(is_ambiguous=False),
    )
    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "generate_sql",
        lambda q, schema: SQLGenerationResult(sql_query="SELECT bad FROM customers", explanation="broken"),
    )
    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "repair_sql",
        lambda q, schema, failed_sql, db_error: SQLGenerationResult(
            sql_query="SELECT still_bad FROM customers", explanation="still broken"
        ),
    )

    async def always_fails(sql):
        raise SQLExecutionError("column does not exist")

    monkeypatch.setattr(orchestrator, "execute_query", always_fails)

    response = client.post("/api/v1/query", json={"question": "List customer ids"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "error"
    assert "does not exist" in body["error"]


def test_disallowed_table_reference_is_rejected_before_execution(client, monkeypatch):
    monkeypatch.setattr(orchestrator, "get_schema_description", _fake_schema_description)
    monkeypatch.setattr(
        orchestrator.clarification_service,
        "check_ambiguity",
        lambda q, schema: ClarificationResult(is_ambiguous=False),
    )
    monkeypatch.setattr(
        orchestrator.sql_generation_service,
        "generate_sql",
        lambda q, schema: SQLGenerationResult(
            sql_query="SELECT * FROM pg_catalog.pg_tables", explanation="sneaky"
        ),
    )

    executed = {"called": False}

    async def should_not_run(sql):
        executed["called"] = True
        return []

    monkeypatch.setattr(orchestrator, "execute_query", should_not_run)

    response = client.post("/api/v1/query", json={"question": "Show me system tables"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "error"
    assert not executed["called"]  # guard must block it before it ever reaches the DB
