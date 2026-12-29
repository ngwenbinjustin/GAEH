# GAEH — Guided Agentic Execution Harness

[![Version](https://img.shields.io/badge/version-0.3.0-informational)](VERSION)

A modular research repository for the **Guided Agentic Execution Harness (GAEH)**, an agent-side execution scaffold for long-horizon terminal tasks. The current Harbor implementation uses Manager–Executor–Auditor (MEA) components and includes an NSCC ASPIRE 2A Apptainer adaptation.

> **Research status:** This repository contains the recovered implementation modules and a descriptive records of 30-task Qwen 3.7 27B and Gemma 4 26B A4B comparisons. It is a research artifact, not a production-hardened autonomous execution platform.

## Experimental snapshots

| Metric | Vanilla | GAEH | Change |
|---|---:|---:|---:|
| Successful tasks | 18/30 | 20/30 | **+2 tasks** |
| Success rate | 60.0% | 66.7% | **+6.7 percentage points** |
| Aggregate tokens | 8.78M | 8.10M | **-7.8%** |
| Task-level token direction | — | 15 reduced / 15 increased | Mixed |

### Gemma 4 26B A4B (Thinking HIGH)

| Metric | Vanilla | GAEH | Change |
|---|---:|---:|---:|
| Successful tasks | 6/30 | 8/30 | **+2 tasks** |
| Success rate | 20.0% | 26.7% | **+6.7 percentage points** |
| Aggregate tokens | 3.75M | 7.03M | **+87.4%** |
| Aggregate turns | 349 | 579 | **+65.9%** |

The Gemma run therefore shows a task-success improvement but a substantial token and turn increase. It records four recoveries and two regressions. This contrasts with the Qwen run's reported 7.8% aggregate token reduction. The two model runs are separate experiments and must not be pooled. See [cross-model results](results/README.md) and [Gemma task-level CSV](results/gemma-4-26b-a4b-thinking-high-30-tasks.csv).

The run used Qwen 3.7 27B with Thinking HIGH. The source figure notes a 2.5x multiplier for slower token generation. The table labels five task transitions as `PASS (WIN)` and two as `FAIL (REGRESS)`, while the figure headline states four wins and two regressions. This source inconsistency is documented in the results record; the row-level pass totals still reproduce 18/30 and 20/30. See [the complete results record](results/README.md), [CSV](results/qwen-3.7-27b-thinking-high-30-tasks.csv), and [reporting protocol](docs/EXPERIMENTAL_METHOD_AND_REPORTING.md).

**Interpretation:** the result is a descriptive, single reported comparison. It does not establish statistical significance or prove that every GAEH component contributed positively. In particular, two regressions involved false-positive Auditor acceptance, and several short tasks incurred Manager/Auditor overhead.

## What is in this repository

- **Vanilla baseline:** `VanillaTerminalAgent`, sharing the executor loop without MEA planning, memory, skills or auditing.
- **GAEH/MEA agent:** `MEATerminalAgent`, adding Manager planning, local memory, terminal hygiene skills, Auditor checks and bounded repair.
- **NSCC adaptation:** `NSCCSingularityEnvironment` and the Apptainer bootstrap script for the root-mapped NSCC runtime.
- **Experiment record:** task-level results, aggregate summary, source figure and reporting caveats.

## Repository layout

```text
src/gae_harness/       Agent implementation and NSCC adapter
config/                Example runtime configuration
scripts/pbs/           PBS deployment notes (authoritative launchers not yet recovered)
tests/                 Source integrity checks
docs/                  Architecture, NSCC setup, provenance and reporting protocol
results/               Versioned experiment summaries and task-level CSV
```

## Source provenance and limitations

The core Python modules were recovered from saved source files dated 28 Dec 2026 and placed in a conventional `src/` package layout. Some files were normalized for packaging. The original standalone GEA8/GEA9 scripts, authoritative PBS launchers, full benchmark summarizers, original `tests/test_mea_tb.py`, and complete raw Harbor trial artifacts were not available when this repository snapshot was assembled. They are not fabricated here. See [source inventory](docs/SOURCE_INVENTORY.md).

The results CSV is transcribed from the user-provided summary figure. It is not raw benchmark telemetry. The original figure is retained for traceability.

## Installation

This is a Harbor agent extension, not a standalone shell agent. Use the same compatible Harbor/Terminal-Bench environment as the experiment. The repository does not pin the complete Harbor checkout because the exact experiment environment must be recovered and pinned before reproducible reruns.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
pytest -q
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Harbor runtime tests require the compatible Harbor environment and are not replaced by the lightweight source-integrity tests.

## Reproducibility and safety

- Record the Git commit SHA and complete run configuration for every experiment.
- Keep model weights, SIF images, private logs, task artifacts, credentials and API keys out of Git.
- Run benchmark tasks only in the intended isolated containers with institution-approved resource and network restrictions.
- Generated terminal commands execute inside the configured task environment. The model-based Auditor is not a security boundary.
- Keep baseline and GAEH arms aligned on model, prompt budget, container image, task timeout and evaluation conditions.
- Do not use aggregate token count as a proxy for wall-clock efficiency when token-generation speed differs.

## Development workflow

Use feature branches for implementation changes and keep `main` as the reviewed research baseline. Tag experiment snapshots only after checking the source, configuration, result provenance and working tree. See [CHANGELOG](CHANGELOG.md).
