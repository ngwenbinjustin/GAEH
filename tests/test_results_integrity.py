import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_qwen_result_table_has_30_unique_tasks():
    path = ROOT / "results" / "qwen-3.7-27b-thinking-high-30-tasks.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert len(rows) == 30
    assert len({row["task_id"] for row in rows}) == 30

def test_reported_aggregate_metrics_are_present():
    summary = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    assert summary["sample_size"] == 30
    assert summary["vanilla"]["successful_tasks"] == 18
    assert summary["gaeh"]["successful_tasks"] == 20
    assert summary["vanilla"]["total_tokens_millions"] == 8.78
    assert summary["gaeh"]["total_tokens_millions"] == 8.10
    assert summary["outcome_transitions"]["rows_labelled_pass_win"] == 5
    assert summary["outcome_transitions"]["figure_headline_claims_wins"] == 4


def test_gemma_result_table_has_30_unique_tasks():
    path = ROOT / "results" / "gemma-4-26b-a4b-thinking-high-30-tasks.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert len(rows) == 30
    assert len({row["task_id"] for row in rows}) == 30


def test_gemma_reported_aggregates_and_transitions():
    summary = json.loads((ROOT / "results" / "gemma-4-26b-a4b-thinking-high-summary.json").read_text(encoding="utf-8"))
    assert summary["sample_size"] == 30
    assert summary["vanilla"]["successful_tasks"] == 6
    assert summary["gaeh"]["successful_tasks"] == 8
    assert summary["vanilla"]["total_tokens_millions"] == 3.75
    assert summary["gaeh"]["total_tokens_millions"] == 7.03
    assert summary["outcome_transitions"]["rows_labelled_pass_win"] == 4
    assert summary["outcome_transitions"]["rows_labelled_fail_regress"] == 2


def test_cross_model_summary_keeps_runs_separate():
    summary = json.loads((ROOT / "results" / "model-comparison-summary.json").read_text(encoding="utf-8"))
    assert len(summary["runs"]) == 2
    assert "not be pooled" in summary["comparison_scope"]
