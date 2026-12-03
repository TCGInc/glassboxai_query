import pytest

from agent.tools import reset_plan


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "agent: slow tests that call the LLM and cost tokens"
    )


def pytest_terminal_summary(terminalreporter) -> None:
    import os

    import evalreport

    if not evalreport.RESULTS:
        return
    terminalreporter.section("agent eval summary")
    for line in evalreport.render(evalreport.RESULTS):
        terminalreporter.write_line(line)
    runtime = os.environ.get("EVAL_RUNTIME", "strands")
    terminalreporter.write_line(f"runtime: {runtime}")
    path = evalreport.write_report(
        evalreport.RESULTS, os.environ.get("LLM_MODEL_ID", ""), runtime
    )
    terminalreporter.write_line(f"\nFull report: {path}")


@pytest.fixture(autouse=True)
def fresh_plan() -> None:
    reset_plan()


@pytest.fixture(autouse=True)
def csv_exports_in_tmp(tmp_path, monkeypatch) -> None:
    """run_query still saves CSVs, as in the product, but into the test's own directory."""
    import os

    if os.environ.get("EXPORT_DIR"):
        monkeypatch.setenv("EXPORT_DIR", str(tmp_path / "exports"))
