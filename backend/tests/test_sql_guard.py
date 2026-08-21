import pytest

from app.utils.sql_guard import validate_and_sanitize

ALLOWED = {"customers", "orders", "products", "payments", "employees"}


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id",
        "SELECT * FROM customers c JOIN orders o ON o.customer_id = c.id",
        "WITH totals AS (SELECT customer_id, SUM(total_amount) AS t FROM orders GROUP BY customer_id) "
        "SELECT * FROM totals ORDER BY t DESC",
        "SELECT * FROM customers LIMIT 10",
    ],
)
def test_valid_select_queries_pass(sql):
    result = validate_and_sanitize(sql, ALLOWED, max_row_limit=200)
    assert result.is_valid
    assert result.sanitized_sql is not None
    assert "LIMIT" in result.sanitized_sql.upper()


@pytest.mark.parametrize(
    "sql,expected_error_substring",
    [
        ("DELETE FROM customers", "SELECT"),
        ("DROP TABLE customers", "SELECT"),
        ("UPDATE customers SET name = 'x'", "SELECT"),
        ("INSERT INTO customers (name) VALUES ('x')", "SELECT"),
        ("TRUNCATE TABLE customers", "SELECT"),
        ("ALTER TABLE customers ADD COLUMN x INT", "SELECT"),
        ("SELECT * FROM customers; DROP TABLE customers;", "single SQL statement"),
        (
            "WITH deleted AS (DELETE FROM customers RETURNING *) SELECT * FROM deleted",
            "write/DDL",
        ),
        ("SELECT * FROM secret_table", "allow-list"),
        ("SELECT * FROM pg_catalog.pg_tables", "allow-list"),
        ("SELECT * FROM information_schema.tables", "allow-list"),
    ],
)
def test_dangerous_or_disallowed_queries_are_rejected(sql, expected_error_substring):
    result = validate_and_sanitize(sql, ALLOWED, max_row_limit=200)
    assert not result.is_valid
    assert expected_error_substring.lower() in (result.error or "").lower()


def test_missing_limit_gets_injected():
    result = validate_and_sanitize("SELECT * FROM customers", ALLOWED, max_row_limit=50)
    assert result.is_valid
    assert "LIMIT 50" in result.sanitized_sql


def test_excessive_limit_gets_clamped():
    result = validate_and_sanitize("SELECT * FROM customers LIMIT 999999", ALLOWED, max_row_limit=50)
    assert result.is_valid
    assert "LIMIT 50" in result.sanitized_sql


def test_limit_below_cap_is_preserved():
    result = validate_and_sanitize("SELECT * FROM customers LIMIT 5", ALLOWED, max_row_limit=200)
    assert result.is_valid
    assert "LIMIT 5" in result.sanitized_sql


def test_cte_alias_is_not_mistaken_for_a_disallowed_table():
    """Regression test: sqlglot's AST represents `FROM totals` (a CTE
    reference) as a Table node identical in shape to a real table reference.
    The guard must recognize CTE-defined names and exclude them from the
    allow-list check, or every query using a CTE alias would be wrongly
    rejected."""
    sql = (
        "WITH totals AS (SELECT customer_id, SUM(amount) AS t FROM orders GROUP BY customer_id) "
        "SELECT * FROM totals ORDER BY t DESC"
    )
    result = validate_and_sanitize(sql, ALLOWED, max_row_limit=200)
    assert result.is_valid, result.error
    assert "totals" not in (result.referenced_tables or [])
    assert "orders" in (result.referenced_tables or [])


def test_unparseable_input_is_rejected():
    result = validate_and_sanitize("this is not sql at all !!!", ALLOWED, max_row_limit=200)
    assert not result.is_valid
