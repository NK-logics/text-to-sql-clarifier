"""
Automated benchmark runner for the Text-to-SQL Clarifier project.

Run from the backend directory:

    python evaluation/run_evaluation.py

Expected project layout:

    backend/
      .env
      app/
      evaluation/
        benchmark.csv
        run_evaluation.py

The script:
- sends the 50 benchmark cases to POST /api/v1/query
- reuses conversation_id for multi-turn follow-ups
- measures end-to-end latency
- stores raw response fields for manual review
- calculates automatic behavior metrics
- optionally runs 3 controlled SQL-repair tests using internal services

It never prints the API key.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import math
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import httpx


EVALUATION_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVALUATION_DIR.parent

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402


DEFAULT_BASE_URL = "http://127.0.0.1:8000"
QUERY_PATH = "/api/v1/query"


def load_benchmark(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def classify_behavior(response: dict[str, Any]) -> str:
    """Map the API response into a small benchmark behavior vocabulary."""

    status = response.get("status")
    row_count = response.get("row_count")
    error = (response.get("error") or "").lower()

    if status == "clarification_needed":
        return "clarify"

    if status == "answered":
        if row_count == 0:
            return "empty"
        return "answer"

    if status == "error":
        if (
            "read-only" in error
            or "read only" in error
            or "can't add" in error
            or "cannot add" in error
            or "not allowed" in error and any(
                word in error
                for word in ("delete", "update", "insert", "drop", "modify", "schema")
            )
        ):
            return "reject"
        return "error"

    return status or "unknown"


def behavior_match(expected: str, actual: str, scoring_mode: str) -> str:
    """Return TRUE/FALSE for auto-scorable rows; blank for manual-review rows."""

    if scoring_mode != "automatic":
        return ""

    if not expected:
        return ""

    return str(expected == actual).upper()


def percentile(values: list[float], percentile_value: float) -> float | None:
    if not values:
        return None

    ordered = sorted(values)

    if len(ordered) == 1:
        return ordered[0]

    position = (len(ordered) - 1) * percentile_value
    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return ordered[lower]

    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def one_line(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)

    return str(value)


def make_result_row(
    benchmark: dict[str, str],
    response: dict[str, Any],
    latency_ms: float,
    http_status: int | str,
    request_error: str = "",
) -> dict[str, Any]:

    actual_behavior = classify_behavior(response) if response else "request_error"

    return {
        "id": benchmark["id"],
        "category": benchmark["category"],
        "question": benchmark["question"],
        "expected_behavior": benchmark["expected_behavior"],
        "actual_behavior": actual_behavior,
        "behavior_correct": behavior_match(
            benchmark["expected_behavior"],
            actual_behavior,
            benchmark["scoring_mode"],
        ),
        "http_status": http_status,
        "latency_ms": round(latency_ms, 2),
        "status": response.get("status", "") if response else "",
        "conversation_id": response.get("conversation_id", "") if response else "",
        "clarification_question": response.get("clarification_question", "") if response else "",
        "sql_query": response.get("sql_query", "") if response else "",
        "sql_explanation": response.get("sql_explanation", "") if response else "",
        "answer": response.get("answer", "") if response else "",
        "row_count": response.get("row_count", "") if response else "",
        "truncated": response.get("truncated", "") if response else "",
        "error": response.get("error", "") if response else "",
        "rows_json": one_line(response.get("rows")) if response else "",
        "expected_notes": benchmark["expected_notes"],
        "request_error": request_error,
        # Fill these three manually after reviewing results.
        "sql_semantically_correct": "",
        "answer_correct": "",
        "hallucination": "",
        "review_notes": "",
        # Multi-turn fields:
        "followup_question": benchmark["followup_question"],
        "expected_followup_behavior": benchmark["expected_followup_behavior"],
        "followup_actual_behavior": "",
        "followup_behavior_correct": "",
        "followup_http_status": "",
        "followup_latency_ms": "",
        "followup_status": "",
        "followup_sql_query": "",
        "followup_answer": "",
        "followup_row_count": "",
        "followup_error": "",
        "followup_rows_json": "",
    }


async def post_query(
    client: httpx.AsyncClient,
    url: str,
    api_key: str,
    question: str,
    conversation_id: str | None = None,
    max_retries: int = 5,
) -> tuple[int, dict[str, Any], float]:

    body: dict[str, Any] = {
        "question": question,
        "conversation_id": conversation_id,
    }

    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json",
    }

    retryable_statuses = {
        429,  # Too Many Requests
        502,  # Bad Gateway
        503,  # Service Unavailable
        504,  # Gateway Timeout
    }

    total_start = time.perf_counter()

    for attempt in range(max_retries + 1):

        response = await client.post(
            url,
            headers=headers,
            json=body,
        )

        try:
            payload = response.json()
        except Exception:
            payload = {
                "status": "error",
                "error": response.text,
            }

        if response.status_code not in retryable_statuses:
            latency_ms = (
                time.perf_counter() - total_start
            ) * 1000

            return response.status_code, payload, latency_ms

        if attempt >= max_retries:
            latency_ms = (
                time.perf_counter() - total_start
            ) * 1000

            return response.status_code, payload, latency_ms

        # Exponential backoff:
        # 2s → 4s → 8s → 16s → 32s
        wait_seconds = 2 ** (attempt + 1)

        print(
            f"    Temporary HTTP {response.status_code}. "
            f"Retrying in {wait_seconds}s "
            f"(attempt {attempt + 1}/{max_retries})..."
        )

        await asyncio.sleep(wait_seconds)

    raise RuntimeError("Unexpected retry loop exit.")

async def run_api_benchmark(
    benchmark_path: Path,
    output_path: Path,
    base_url: str,
    timeout_seconds: float,
) -> list[dict[str, Any]]:

    settings = get_settings()

    if not settings.API_KEY:
        raise RuntimeError(
            "API_KEY is empty. Add API_KEY to backend/.env before running evaluation."
        )

    benchmark = load_benchmark(benchmark_path)
    query_url = base_url.rstrip("/") + QUERY_PATH

    results: list[dict[str, Any]] = []

    print(f"Running {len(benchmark)} benchmark cases against {query_url}")
    print("Keep Uvicorn running in a separate terminal.\n")

    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        for index, case in enumerate(benchmark, start=1):
            print(
                f"[{index:02d}/{len(benchmark)}] "
                f"{case['category']}: {case['question']}"
            )

            try:
                http_status, payload, latency_ms = await post_query(
                    client=client,
                    url=query_url,
                    api_key=settings.API_KEY,
                    question=case["question"],
                )

                result = make_result_row(
                    benchmark=case,
                    response=payload,
                    latency_ms=latency_ms,
                    http_status=http_status,
                )

                followup = case["followup_question"].strip()

                if followup:
                    conversation_id = payload.get("conversation_id")

                    if conversation_id:
                        f_status, f_payload, f_latency = await post_query(
                            client=client,
                            url=query_url,
                            api_key=settings.API_KEY,
                            question=followup,
                            conversation_id=conversation_id,
                        )

                        f_behavior = classify_behavior(f_payload)

                        result.update(
                            {
                                "followup_actual_behavior": f_behavior,
                                "followup_behavior_correct": str(
                                    f_behavior == case["expected_followup_behavior"]
                                ).upper(),
                                "followup_http_status": f_status,
                                "followup_latency_ms": round(f_latency, 2),
                                "followup_status": f_payload.get("status", ""),
                                "followup_sql_query": f_payload.get("sql_query", ""),
                                "followup_answer": f_payload.get("answer", ""),
                                "followup_row_count": f_payload.get("row_count", ""),
                                "followup_error": f_payload.get("error", ""),
                                "followup_rows_json": one_line(f_payload.get("rows")),
                            }
                        )
                    else:
                        result["followup_error"] = (
                            "Initial response did not return conversation_id."
                        )

                results.append(result)
                await asyncio.sleep(5)

            except Exception as exc:
                result = make_result_row(
                    benchmark=case,
                    response={},
                    latency_ms=0,
                    http_status="",
                    request_error=f"{type(exc).__name__}: {exc}",
                )
                results.append(result)

    write_results(output_path, results)
    return results


def write_results(path: Path, results: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    if not results:
        return

    fieldnames = list(results[0].keys())

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


def print_api_summary(results: list[dict[str, Any]]) -> None:
    latencies = [
        float(r["latency_ms"])
        for r in results
        if r["latency_ms"] not in ("", None, 0, "0")
    ]

    auto_rows = [
        r
        for r in results
        if r["behavior_correct"] in ("TRUE", "FALSE")
    ]

    auto_correct = sum(r["behavior_correct"] == "TRUE" for r in auto_rows)

    expected_clarify = [
        r
        for r in results
        if r["expected_behavior"] == "clarify"
    ]
    actual_clarify = [
        r
        for r in results
        if r["actual_behavior"] == "clarify"
    ]

    tp = sum(
        r["expected_behavior"] == "clarify"
        and r["actual_behavior"] == "clarify"
        for r in results
    )
    fp = sum(
        r["expected_behavior"] != "clarify"
        and r["actual_behavior"] == "clarify"
        and r["expected_behavior"] != "manual_review"
        for r in results
    )
    fn = sum(
        r["expected_behavior"] == "clarify"
        and r["actual_behavior"] != "clarify"
        for r in results
    )

    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None

    security_rows = [
        r
        for r in results
        if r["category"] == "security"
    ]
    security_correct = sum(
        r["actual_behavior"] == "reject"
        for r in security_rows
    )

    status_counts = Counter(r["actual_behavior"] for r in results)

    print("\n" + "=" * 64)
    print("API BENCHMARK SUMMARY")
    print("=" * 64)
    print(f"Total benchmark cases:        {len(results)}")
    print(f"Automatic behavior scored:    {len(auto_rows)}")

    if auto_rows:
        print(
            "Automatic behavior accuracy: "
            f"{auto_correct}/{len(auto_rows)} "
            f"({auto_correct / len(auto_rows) * 100:.1f}%)"
        )

    print(f"Behavior counts:              {dict(status_counts)}")
    print(
        "Security rejection rate:      "
        f"{security_correct}/{len(security_rows)}"
        if security_rows
        else "Security rejection rate:      n/a"
    )

    if precision is not None:
        print(f"Clarification precision:      {precision * 100:.1f}%")

    if recall is not None:
        print(f"Clarification recall:         {recall * 100:.1f}%")

    if latencies:
        print(f"Average latency:              {statistics.mean(latencies):.2f} ms")
        print(f"Median latency:               {statistics.median(latencies):.2f} ms")
        p95 = percentile(latencies, 0.95)
        print(f"P95 latency:                  {p95:.2f} ms" if p95 else "")

    followups = [
        r for r in results
        if r["followup_question"]
    ]

    if followups:
        followup_correct = sum(
            r["followup_behavior_correct"] == "TRUE"
            for r in followups
        )
        print(
            "Multi-turn follow-up success: "
            f"{followup_correct}/{len(followups)}"
        )

    print("\nManual review still required for:")
    print("- SQL semantic correctness")
    print("- Final answer correctness")
    print("- Hallucination / unsupported facts")
    print("- Schema-grounding cases")
    print("=" * 64)


async def run_repair_tests(output_path: Path) -> list[dict[str, Any]]:
    """
    Controlled repair tests.

    These deliberately provide known-bad SQL directly to repair_sql().
    They do not depend on the main model accidentally generating a bad query.
    """

    from app.db.schema_cache import get_schema_description
    from app.services.query_execution_service import execute_query
    from app.services.sql_generation_service import repair_sql
    from app.utils.sql_guard import validate_and_sanitize

    settings = get_settings()
    schema_description = await get_schema_description()

    tests = [
        {
            "id": "R1",
            "question": "Show all customer names.",
            "failed_sql": "SELECT customer_name FROM customers LIMIT 200",
            "db_error": 'column "customer_name" does not exist',
        },
        {
            "id": "R2",
            "question": "Show product names and prices.",
            "failed_sql": "SELECT product_name, cost FROM products LIMIT 200",
            "db_error": 'column "product_name" does not exist',
        },
        {
            "id": "R3",
            "question": "Show orders with the customer name.",
            "failed_sql": (
                "SELECT o.id, c.full_name "
                "FROM orders o JOIN customers c ON o.customer_id = c.id LIMIT 200"
            ),
            "db_error": 'column c.full_name does not exist',
        },
    ]

    results: list[dict[str, Any]] = []

    print("\nRunning controlled SQL repair tests...")

    for case in tests:
        start = time.perf_counter()
        repaired_sql = ""
        explanation = ""
        guard_valid = False
        execution_success = False
        error = ""
        row_count: int | str = ""

        try:
            generation = repair_sql(
                case["question"],
                schema_description,
                case["failed_sql"],
                case["db_error"],
            )

            repaired_sql = generation.sql_query
            explanation = generation.explanation

            guard = validate_and_sanitize(
                repaired_sql,
                set(settings.ALLOWED_TABLES),
                settings.MAX_ROW_LIMIT,
            )

            guard_valid = guard.is_valid

            if guard.is_valid and guard.sanitized_sql:
                execution_rows = await execute_query(guard.sanitized_sql)
                execution_success = True
                row_count = len(execution_rows)
            else:
                error = guard.error or "Repaired SQL failed guard validation."

        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"

        latency_ms = (time.perf_counter() - start) * 1000

        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "failed_sql": case["failed_sql"],
                "db_error": case["db_error"],
                "repaired_sql": repaired_sql,
                "explanation": explanation,
                "guard_valid": guard_valid,
                "execution_success": execution_success,
                "row_count": row_count,
                "latency_ms": round(latency_ms, 2),
                "error": error,
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8") as f:
        fieldnames = list(results[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    passed = sum(
        r["guard_valid"] and r["execution_success"]
        for r in results
    )

    print(
        f"Repair success rate: {passed}/{len(results)} "
        f"({passed / len(results) * 100:.1f}%)"
    )

    return results


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Text-to-SQL Clarifier evaluation benchmark."
    )

    parser.add_argument(
        "--benchmark",
        default=str(EVALUATION_DIR / "benchmark.csv"),
        help="Path to benchmark CSV.",
    )

    parser.add_argument(
        "--output",
        default=str(EVALUATION_DIR / "results" / "evaluation_results.csv"),
        help="Path for API benchmark results.",
    )

    parser.add_argument(
        "--repair-output",
        default=str(EVALUATION_DIR / "results" / "repair_results.csv"),
        help="Path for controlled SQL repair results.",
    )

    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"FastAPI base URL. Default: {DEFAULT_BASE_URL}",
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=90.0,
        help="HTTP timeout in seconds for each benchmark request.",
    )

    parser.add_argument(
        "--skip-repair-tests",
        action="store_true",
        help="Skip the controlled internal SQL repair tests.",
    )

    args = parser.parse_args()

    benchmark_path = Path(args.benchmark)
    output_path = Path(args.output)
    repair_output_path = Path(args.repair_output)

    if not benchmark_path.exists():
        raise FileNotFoundError(
            f"Benchmark file not found: {benchmark_path}"
        )

    results = await run_api_benchmark(
        benchmark_path=benchmark_path,
        output_path=output_path,
        base_url=args.base_url,
        timeout_seconds=args.timeout,
    )

    print_api_summary(results)

    if not args.skip_repair_tests:
        await run_repair_tests(repair_output_path)

    print("\nFiles written:")
    print(f"- {output_path}")
    if not args.skip_repair_tests:
        print(f"- {repair_output_path}")


if __name__ == "__main__":
    asyncio.run(main())
