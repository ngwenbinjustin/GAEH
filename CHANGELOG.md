# Changelog

## 0.3.0 — 2026-12-29

- Added the Gemma 4 26B A4B Thinking HIGH 30-task comparison, including task-level CSV, aggregate JSON and original source figure.
- Added a cross-model summary that keeps Qwen and Gemma runs separate and explicitly warns against pooling them.
- Updated README and results documentation to compare task success, aggregate tokens and turns.
- Recorded Gemma's four recoveries, two regressions, timeout case and substantial token/turn increase.
- Preserved the Qwen source-figure win-count discrepancy as a separate data-quality note.

## 0.2.0 — 2026-12-28

- Added the latest Qwen 3.7 27B Thinking HIGH 30-task comparison.
- Added task-level CSV, machine-readable summary JSON, interpretation notes and original figure.
- Added an experimental reporting protocol and clarified limitations around timeout handling, Auditor false positives, token/runtime interpretation and missing raw artifacts.
- Refreshed README and package version metadata.
- Preserved the v0.1.0 source modules without claiming new runtime validation.

## 0.1.0 — initial repository package

- Packaged the recovered Harbor agent, MEA components, configuration, LLM client and NSCC environment adaptation.
- Added source inventory, architecture and NSCC setup documentation.
