# PBS launchers

The original NSCC PBS launcher files were not present in the recovered source set, so this directory intentionally contains no invented job script.

Recover the known-good launcher(s) from the NSCC workspace and add them here. Keep model-server startup, evaluation job, and batch submission scripts separate. Avoid embedding API keys, personal tokens, or private filesystem artifacts. Submit from the experiment root if the script relies on `PBS_O_WORKDIR`.
