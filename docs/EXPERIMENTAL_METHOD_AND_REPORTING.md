# Experimental reporting protocol

This document defines how results are recorded in this repository. It does not claim that all recommended controls were present in the reported 30-task run.

## Current reported configuration

- Backbone: Qwen 3.7 27B
- Thinking: HIGH
- Figure annotation: 2.5x multiplier for slower token generation
- Comparison: Vanilla agent versus GAEH/MEA agent
- Sample: 30 named tasks
- Aggregate success: 18/30 versus 20/30
- Aggregate tokens: 8.78M versus 8.10M

## Outcome definitions used in this repository

- `PASS`: task passed.
- `FAIL`: task failed.
- `TO`: task timed out.
- `PASS (WIN)`: GAEH passed where Vanilla did not.
- `FAIL (REGRESS)`: Vanilla passed but GAEH failed.

These labels follow the source figure. A timeout is not silently converted into a failure or a pass.

## Required metadata for future runs

For each benchmark run, archive: Git commit SHA; agent source/config hashes; Harbor and benchmark versions; model identifier and quantization; serving engine/version; prompt and decoding parameters; thinking/reasoning setting; hardware and resource allocation; task image/dataset revision; timeout and memory limits; run seed/repetition; per-task result JSON; full trajectory and verifier output; token counts by role; wall-clock time; and any manual intervention. Store secrets separately and never commit credentials.

## Recommended analysis

1. Report paired task outcomes, not only aggregate pass rates.
2. Report wins, regressions, unchanged passes, unchanged failures and timeouts separately.
3. Report aggregate and per-task token use, plus wall-clock latency.
4. Separate recovery cost from overhead on tasks Vanilla already solves.
5. Audit false-positive Auditor decisions against the benchmark's authoritative verifier.
6. Repeat runs or use multiple seeds before making claims about variance or statistical significance.
7. Use ablations to distinguish Manager, Memory, Skills, Auditor and Repair contributions.

## Interpretation boundary

The current 30-task figure supports a descriptive observation: GAEH achieved 2 additional successful tasks and used 7.8% fewer aggregate tokens in this reported comparison. It does not establish statistical significance, generalization to other models/benchmarks, or causal attribution to individual components. The token-generation multiplier note also means token count alone should not be presented as end-to-end runtime efficiency.


## Source-figure consistency check

The source figure's headline says “4 win, 2 reg”, but its task rows visibly label five transitions as `PASS (WIN)` (distribution-search, extract-elf, password-recovery, sanitize-git-repo and tune-mjcf) and two as `FAIL (REGRESS)`. The row-level pass totals still count to 18/30 for Vanilla and 20/30 for GAEH. This discrepancy is retained as an open data-quality issue; do not choose one win count without checking the original trial records.
