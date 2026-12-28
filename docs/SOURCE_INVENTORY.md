# Source inventory and provenance

## Included source modules

The following saved Library source files dated 28 Dec 2026 were used as the implementation basis:

| Original file | Repository path | Role |
|---|---|---|
| `agent.py` | `src/gae_harness/agent.py` | Base agent, Vanilla and MEA variants, execution loop, repair and telemetry |
| `components.py` | `src/gae_harness/components.py` | Manager, Auditor, local memory and skill bank |
| `config.py` | `src/gae_harness/config.py` | Model profiles and agent options |
| `llm_client.py` | `src/gae_harness/llm_client.py` | Async OpenAI-compatible client and response parsing |
| `nscc_env.py` | `src/gae_harness/nscc_env.py` | NSCC Singularity environment subclass |
| `nscc_bootstrap.sh` | `src/gae_harness/nscc_bootstrap.sh` | Container bootstrap |
| `__init__.py` | `src/gae_harness/__init__.py` | Package exports |

The files were transferred into a conventional `src/` package layout. The NSCC environment and agent code were normalized for formatting/readability during packaging; validate them against the exact Harbor checkout before running an experiment.

## Not included because complete source was unavailable

- Earlier standalone `GEH_GEA8.py`, `GEH_GEA9_CodeBench.py`, or `GEA10.py` source.
- Original GEA9 PBS launchers and PowerShell launcher.
- Terminal-Bench 2.1 batch PBS scripts and result summarizers described in prior handover notes.
- Original `tests/test_mea_tb.py` source (a prior handover states that it passed 6/6, but the actual test file was not recovered).
- Full NSCC experiment configuration YAML / model-serving launcher.

These are deliberately not reconstructed from descriptions. Add the authoritative files from the NSCC workspace when available, retaining their original commit/history or checksums.


## Experiment data added in v0.2.0

The `results/` directory contains a task-level transcription of the Qwen 3.7 27B Thinking HIGH 30-task comparison supplied by the project owner. It is not a reconstruction of missing raw Harbor logs. See `results/README.md` for the source, interpretation boundaries and limitations.
