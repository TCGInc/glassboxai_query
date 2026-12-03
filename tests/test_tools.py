"""Tier 1: deterministic tool and database-role tests. Need the postgres container."""

import csv
import os
import time

import psycopg
import pytest

from agent import tools
from agent.tools import MAX_CELL_CHARS, MAX_ROWS, complete_step, create_plan, run_query


@pytest.fixture(autouse=True)
def no_csv_export(monkeypatch):
    """The exact-format tests expect only the table; the CSV tests turn saving back on."""
    for name in ("EXPORT_DIR", "EXPORT_URL_BASE", "EXPORT_MAX_ROWS"):
        monkeypatch.delenv(name, raising=False)


# --- run_query -------------------------------------------------------------


def test_run_query_returns_table():
    result = run_query("SELECT 1 AS one, 'a|b' AS text, NULL AS missing")
    assert result.splitlines() == [
        "| one | text | missing |",
        "|---|---|---|",
        "| 1 | a\\|b | NULL |",
        "(1 row)",
    ]


def test_run_query_reads_fda_tables_without_schema_prefix():
    assert "| 277312 |" in run_query("SELECT COUNT(*) FROM inspections")


def test_run_query_allows_with_and_trailing_semicolon():
    assert "| 3 |" in run_query("WITH t AS (SELECT 3 AS n) SELECT n FROM t;")


def test_run_query_allows_semicolon_inside_string_literal():
    assert "| a;b |" in run_query("SELECT 'a;b' AS s")


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM fda.inspections",
        "INSERT INTO fda.inspections SELECT * FROM fda.inspections",
        "DROP TABLE fda.inspections",
        "SELECT 1; DROP TABLE fda.inspections",
        "SELECT 1; SELECT 2",
        "  ",
        "",
    ],
)
def test_run_query_rejects_non_select(sql):
    assert run_query(sql) == "Error: only a single SELECT query is allowed."


def test_documented_limits():
    assert MAX_ROWS == 50  # AGENTS.md and README promise 50 rows


def test_run_query_caps_rows():
    result = run_query(f"SELECT n FROM generate_series(1, {MAX_ROWS + 25}) AS n")
    assert f"({MAX_ROWS} rows)" in result
    assert f"| {MAX_ROWS} |" in result
    assert f"| {MAX_ROWS + 1} |" not in result
    assert "more exist" in result


def test_run_query_exact_cap_is_not_flagged_as_truncated():
    result = run_query(f"SELECT n FROM generate_series(1, {MAX_ROWS}) AS n")
    assert f"({MAX_ROWS} rows)" in result
    assert "more exist" not in result


def test_run_query_truncates_long_cells():
    result = run_query(f"SELECT repeat('x', {MAX_CELL_CHARS * 3}) AS long_text")
    assert "x" * MAX_CELL_CHARS + "… [truncated]" in result
    assert "x" * (MAX_CELL_CHARS + 1) not in result


def test_run_query_returns_sql_errors_as_text():
    result = run_query("SELECT no_such_column FROM inspections")
    assert result.startswith("Error:")
    assert "no_such_column" in result


def test_regex_is_not_the_guardrail_the_database_role_is():
    # Passes the SELECT/WITH regex, so only the read-only role stops it.
    result = run_query(
        "WITH gone AS (DELETE FROM fda.recall_events RETURNING 1) SELECT COUNT(*) FROM gone"
    )
    assert result.startswith("Error:")
    assert "read-only" in result or "permission denied" in result
    assert "| 37891 |" in run_query("SELECT COUNT(*) FROM recall_events")


# --- run_query: full result saved as CSV -------------------------------------


@pytest.fixture
def export_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPORT_DIR", str(tmp_path))
    return tmp_path


def _saved(export_dir):
    (path,) = export_dir.glob("fda-result-*.csv")
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.reader(file))


def test_run_query_saves_the_full_result_beyond_the_row_cap(export_dir):
    result = run_query(f"SELECT n FROM generate_series(1, {MAX_ROWS + 25}) AS n")
    lines = result.splitlines()
    assert f"({MAX_ROWS} rows)" in lines  # the table the model sees is unchanged
    assert lines[-1].startswith(f"Full result as CSV ({MAX_ROWS + 25} rows): ")
    assert lines[-1].endswith(".csv") and str(export_dir) in lines[-1]
    rows = _saved(export_dir)
    assert rows[0] == ["n"]
    assert [int(row[0]) for row in rows[1:]] == list(range(1, MAX_ROWS + 26))


def test_csv_keeps_text_whole_and_writes_null_as_empty(export_dir):
    long_text = "x" * (MAX_CELL_CHARS * 3)
    run_query(
        f"SELECT 'a, \"b\"|c' AS text, NULL AS missing, '{long_text}' AS long_text"
    )
    assert _saved(export_dir) == [
        ["text", "missing", "long_text"],
        ['a, "b"|c', "", long_text],
    ]


def test_csv_link_uses_the_url_base_and_counts_one_row(export_dir, monkeypatch):
    monkeypatch.setenv("EXPORT_URL_BASE", "http://localhost:3080/exports/")
    line = run_query("SELECT 1 AS one").splitlines()[-1]
    (path,) = export_dir.glob("*.csv")
    assert (
        line == f"Full result as CSV (1 row): http://localhost:3080/exports/{path.name}"
    )


def test_csv_respects_the_export_row_cap(export_dir, monkeypatch):
    monkeypatch.setenv("EXPORT_MAX_ROWS", "60")
    line = run_query("SELECT n FROM generate_series(1, 100) AS n").splitlines()[-1]
    assert line.startswith("Full result as CSV (first 60 rows; more exist): ")
    assert len(_saved(export_dir)) == 61  # header + 60


def test_errors_save_nothing(export_dir):
    assert run_query("SELECT no_such_column FROM inspections").startswith("Error:")
    assert list(export_dir.iterdir()) == []


def test_old_csvs_are_pruned(export_dir):
    old = export_dir / "fda-result-old.csv"
    old.write_text("n\n")
    stale = time.time() - tools.EXPORT_KEEP_SECONDS - 60
    os.utime(old, (stale, stale))
    other = export_dir / "notes.txt"  # not ours: left alone
    other.write_text("keep")
    run_query("SELECT 1 AS one")
    assert not old.exists() and other.exists()
    assert len(list(export_dir.glob("fda-result-*.csv"))) == 1


def test_a_failed_save_still_returns_the_table(tmp_path, monkeypatch):
    blocker = tmp_path / "file"
    blocker.write_text("")
    monkeypatch.setenv("EXPORT_DIR", str(blocker / "exports"))  # parent is a file
    lines = run_query("SELECT 1 AS one").splitlines()
    assert lines[:4] == ["| one |", "|---|", "| 1 |", "(1 row)"]
    assert lines[-1].startswith("CSV export unavailable: ")


# --- agent_ro role ----------------------------------------------------------


def _connect():
    return psycopg.connect(os.environ["FDA_DATABASE_URL"], autocommit=True)


def test_role_settings():
    with _connect() as conn:
        settings = dict(
            conn.execute(
                "SELECT name, setting FROM pg_settings WHERE name IN "
                "('default_transaction_read_only', 'statement_timeout')"
            ).fetchall()
        )
    assert settings == {
        "default_transaction_read_only": "on",
        "statement_timeout": "30000",
    }


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM fda.recall_events",
        "INSERT INTO fda.recall_events SELECT * FROM fda.recall_events",
        "UPDATE fda.recall_events SET status = 'x'",
        "CREATE TABLE fda.x (a int)",
        "CREATE TEMP TABLE t (a int)",
        "TRUNCATE fda.citations",
        "COPY fda.inspections TO PROGRAM 'id'",
        "SELECT pg_read_file('/etc/passwd')",
    ],
)
def test_role_cannot_write_or_reach_the_server(sql):
    with _connect() as conn, pytest.raises(psycopg.errors.Error):
        conn.execute(sql)


def test_role_cannot_write_even_after_switching_to_read_write():
    with _connect() as conn:
        conn.execute("SET default_transaction_read_only = off")
        with pytest.raises(psycopg.errors.Error):
            conn.execute("DELETE FROM fda.recall_events")


# --- create_plan / complete_step -------------------------------------------


def test_create_plan_renders_numbered_pending_steps():
    assert create_plan("Find the table\nCount the rows\n") == (
        "Plan:\n1. [pending] Find the table\n2. [pending] Count the rows"
    )


def test_create_plan_ignores_blank_lines_and_list_markers():
    result = create_plan(
        "1. First\n\n  2) Second\n- Third\n* Fourth\n1.5 million is a number"
    )
    assert result.splitlines() == [
        "Plan:",
        "1. [pending] First",
        "2. [pending] Second",
        "3. [pending] Third",
        "4. [pending] Fourth",
        "5. [pending] 1.5 million is a number",
    ]


def test_create_plan_requires_a_step():
    assert create_plan(" \n\n").startswith("Error:")


def test_new_plan_replaces_old_plan():
    create_plan("Old one\nOld two")
    complete_step(1, "done")
    assert create_plan("New one") == "Plan:\n1. [pending] New one"
    assert complete_step(2).startswith("Error:")


def test_complete_step_marks_done_with_note():
    create_plan("First\nSecond")
    assert complete_step(2, " found 12 rows ") == (
        "Plan:\n1. [pending] First\n2. [done] Second (note: found 12 rows)"
    )


def test_complete_step_without_note_and_out_of_order():
    create_plan("First\nSecond\nThird")
    result = complete_step(3)
    assert result.splitlines()[-1] == "3. [done] Third"
    assert "1. [pending] First" in result


def test_complete_step_can_be_repeated_to_update_the_note():
    create_plan("Only")
    complete_step(1, "first try")
    assert complete_step(1, "revised") == "Plan:\n1. [done] Only (note: revised)"


@pytest.mark.parametrize("step", [0, -1, 3])
def test_complete_step_rejects_bad_numbers(step):
    create_plan("First\nSecond")
    result = complete_step(step)
    assert result.startswith("Error: step must be between 1 and 2.")
    assert "[done]" not in result


def test_complete_step_without_a_plan():
    assert complete_step(1) == "Error: there is no plan yet. Call create_plan first."
