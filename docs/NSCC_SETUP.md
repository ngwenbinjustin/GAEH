# NSCC ASPIRE 2A runtime notes

The included `NSCCSingularityEnvironment` subclasses Harbor's `SingularityEnvironment` and adapts the startup path for the observed root-mapped Apptainer environment.

## Preserved runtime workarounds

- Avoids attempting `su root` when Harbor resolves the container user to root, preventing the observed `setgroups` failure.
- Binds host `/etc/resolv.conf` read-only into the contained container to retain DNS resolution.
- Uses `--fakeroot`, `--containall`, `--pid`, and `--writable-tmpfs` in the Singularity launch command.
- Uses a bootstrap script to set `APT::Sandbox::User "root"`, `TAR_OPTIONS=--no-same-owner`, stage cached `uv` tools/Python where available, and launch Harbor's execution server.
- Uses a host-memory watchdog that requests a graceful stop when available host RAM falls below approximately 1.5 GiB.

## Account-specific path to review

`nscc_env.py` currently checks for this historical bind source:

```text
/home/users/nus/e1121384/scratch/GEA_TB
```

If that directory exists, it is mounted read-only at `/scratch_tb`. Change the source path before using this package under another account or workspace. The code also assumes the required SIF path and Harbor environment are configured through the parent Harbor environment object.

## PBS guidance

Submit PBS jobs from the experiment root when the launcher relies on `PBS_O_WORKDIR`. Monitor jobs with `qstat -u <username>` and inspect logs by explicit job ID; do not select the newest log blindly when an earlier job may still be the most recently modified file.

PBS launchers from the earlier GEA9 layout were not available as complete files for this package build. See `scripts/pbs/README.md`.

## Do not commit

- `.env` files or API credentials
- model weights, SIF/container images, virtual environments, caches
- task workspaces, benchmark outputs, raw logs, and private scheduler data
