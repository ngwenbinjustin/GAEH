# GAEH — Guided Agentic Execution Harness

Modular source repository for the current Harbor-based terminal-agent implementation used in the ESP4901 NSCC / Terminal-Bench 2.1 work.

The repository keeps three concerns separate:

1. **Vanilla baseline** — `VanillaTerminalAgent`, using the shared executor loop without MEA planning, memory, skills, or auditing.
2. **GAEH augmentation (implemented with MEA-named classes in the source)** — `MEATerminalAgent`, adding Manager planning, local memory, terminal hygiene skills, Auditor checks, and bounded repair.
3. **NSCC runtime adaptation** — `NSCCSingularityEnvironment` and the container bootstrap script for the root-mapped Apptainer environment.

> **Provenance note:** The core Python modules were recovered from the latest saved source files dated 28 Dec 2026. The package layout, documentation, metadata, and small utility tests were assembled for this repository. The old standalone GEA8/GEA9 scripts, PBS launchers, benchmark summarizers, and the previously reported `tests/test_mea_tb.py` were not present as complete source files in the accessible project files and are therefore not fabricated here.

## Repository layout

```text
src/gae_harness/
  __init__.py
  agent.py              # Vanilla and MEA/GAEH agent loop
  components.py         # Manager, Auditor, LocalMemory, SkillBank
  config.py             # model profiles and runtime options
  llm_client.py         # OpenAI-compatible async local-model client
  nscc_env.py           # NSCC Apptainer environment adaptation
  nscc_bootstrap.sh     # container bootstrap

tests/
  test_source_integrity.py # syntax and expected-component integrity checks

config/
  nscc.example.env      # deployment variable reference

docs/
  ARCHITECTURE.md
  NSCC_SETUP.md
  SOURCE_INVENTORY.md
scripts/pbs/
  README.md             # PBS launcher source is not yet reconstructed
```

## Important implementation facts

- Model responses are expected as JSON with `thought`, `command`, and `done`; a compatibility path also parses `cmd` strings/lists.
- The Manager emits 2–6 milestones.
- Auditor check proposals are restricted in the prompt to non-destructive, read-only commands.
- The default configuration permits up to 2 repair attempts and uses a stagnation threshold of 5.
- Conversation history is compacted while pinning the task, initial workspace probe, plan, and memory.
- LLM calls record prompt/completion token counts, latency, and a bounded raw-response excerpt in the per-trial trajectory.

## Requirements and environment

The code is a Harbor agent extension, not a standalone shell application. Install it into the same Python environment as the compatible Harbor / Terminal-Bench version used for the experiment. `requirements.txt` contains the direct Python dependencies used by these modules; it does not pin the Harbor checkout or the full benchmark runtime because those exact versions must match the NSCC experiment environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Install the project-compatible Harbor / Terminal-Bench package or checkout.
python -m pip install -e .
pytest -q  # source-integrity checks; Harbor runtime tests require the NSCC environment
```

## Registration

Register the agent classes using the entry-point mechanism supported by the installed Harbor version. The exact YAML schema varies by Harbor release; use the known-good experiment configuration from the NSCC workspace rather than assuming a generic schema.

## NSCC notes

Read [NSCC setup](docs/NSCC_SETUP.md) before running. The environment adapter contains a historical read-only bind mount for `/home/users/nus/e1121384/scratch/GEA_TB`; change that path for a different account/workspace. Do not commit model weights, SIF images, private logs, task artifacts, API keys, or raw experiment outputs.

## Safety and reproducibility

Run benchmark tasks only in the intended isolated Harbor containers and with the institution-approved resource/network restrictions. Generated terminal commands execute inside the configured task environment; the Auditor is a model-based verification layer, not a security boundary. Keep the baseline and augmented arms on the same model, prompt budget, container image, task timeout, and evaluation conditions.

## GitHub publishing

This is a local Git-ready repository. No remote repository was created and nothing was pushed. Create an empty private GitHub repository, then run:

```bash
git remote add origin https://github.com/<YOUR_ACCOUNT>/<REPO>.git
git push -u origin main
```

Review `git status` and the ignore rules before the first push.
