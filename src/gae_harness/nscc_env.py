import asyncio
import shutil
import tempfile
from pathlib import Path

import httpx
import harbor.environments.singularity.singularity as hsing
from harbor.environments.singularity.singularity import SingularityEnvironment


class NSCCSingularityEnvironment(SingularityEnvironment):
    """Harbor SingularityEnvironment adaptation for NSCC ASPIRE 2A root-mapped Apptainer."""
    def _resolve_user(self, user: str | int | None = None) -> str | int | None:
        resolved = super()._resolve_user(user)
        if resolved in ("root", 0, "0"):
            return None
        return resolved

    async def _start_server(self) -> None:
        await self._cleanup_server_resources()
        self._staging_dir = Path(tempfile.mkdtemp(prefix="singularity_staging_"))
        self._staging_dir.chmod(0o755)
        server_script = Path(hsing.__file__).parent / "server.py"
        staging_server = self._staging_dir / "_hbexec.py"
        shutil.copy(server_script, staging_server)
        server_text = staging_server.read_text()
        server_text = server_text.replace("timeout --signal=TERM {req.timeout_sec}",
                                          "timeout --signal=KILL --kill-after=3 {req.timeout_sec}")
        compile(server_text, str(staging_server), "exec")
        staging_server.write_text(server_text)
        bootstrap_src = Path(__file__).parent / "nscc_bootstrap.sh"
        bootstrap_script = self._staging_dir / "bootstrap.sh"
        shutil.copy(bootstrap_src, bootstrap_script)
        bootstrap_script.chmod(0o755)
        max_port_retries = 3
        last_error = None
        for port_attempt in range(max_port_retries):
            reserved_socket, port = self._reserve_port()
            self._server_port = port
            env_files_dir = self.environment_dir / "files"
            bind_mounts = ["-B", f"{self._staging_dir}:/staging"]
            if Path("/etc/resolv.conf").exists():
                bind_mounts.extend(["-B", "/etc/resolv.conf:/etc/resolv.conf:ro"])
            # Historical TB workspace mount. Override/remove this for a different NSCC workspace.
            tb_workspace = Path("/home/users/nus/e1121384/scratch/GEA_TB")
            if tb_workspace.exists():
                bind_mounts.extend(["-B", f"{tb_workspace}:/scratch_tb:ro"])
            for mount in self._host_mounts:
                if mount.get("type") == "bind":
                    bind_mounts.extend(["-B", f"{mount['source']}:{mount['target']}"])
            if env_files_dir.exists():
                bind_mounts.extend(["-B", f"{env_files_dir}:/staging/env_files"])
            no_mount_args: list[str] = []
            no_mount = self._singularity_no_mount
            if no_mount is None:
                no_mount = "home,tmp,bind-paths"
            if no_mount:
                for part in no_mount.split(","):
                    part = part.strip()
                    if part:
                        no_mount_args.extend(["--no-mount", part])
            bootstrap_cmd = ["bash", "-c", 'exec /staging/bootstrap.sh "$@"', "bash",
                             self._workdir, "/staging/_hbexec.py", "--port", str(self._server_port),
                             "--workdir", self._workdir]
            command = ["singularity", "exec", *no_mount_args, "--pwd", self._workdir,
                       "--writable-tmpfs", "--fakeroot", "--containall", "--pid",
                       *bind_mounts, str(self._sif_path), *bootstrap_cmd]
            self.logger.debug(f"Starting NSCC Singularity server on port {self._server_port} (attempt {port_attempt + 1}/{max_port_retries})")
            reserved_socket.close()
            self._server_process = await asyncio.create_subprocess_exec(
                *command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            self._stream_task = asyncio.create_task(self._stream_server_output())
            self._http_client = httpx.AsyncClient(timeout=5.0, trust_env=False)
            server_ready = False
            for _ in range(180):
                try:
                    response = await self._http_client.get(f"http://127.0.0.1:{self._server_port}/health")
                    if response.status_code == 200:
                        if self._server_process.returncode is not None:
                            await self._stream_task
                            last_error = RuntimeError(f"Port collision on {self._server_port}")
                            break
                        self._http_client = httpx.AsyncClient(timeout=30.0, trust_env=False)
                        self.logger.debug("NSCC Singularity FastAPI server is ready")
                        if self._memory_limit_bytes is not None:
                            self._memory_watchdog_task = asyncio.create_task(self._memory_watchdog())
                        server_ready = True
                        break
                except httpx.RequestError:
                    pass
                if self._server_process.returncode is not None:
                    await self._stream_task
                    last_error = RuntimeError(f"Server process died on port {self._server_port}.")
                    break
                await asyncio.sleep(1)
            if server_ready:
                return
            if self._server_process and self._server_process.returncode is None:
                self._server_process.kill()
                try:
                    await asyncio.wait_for(self._server_process.wait(), timeout=5.0)
                except asyncio.TimeoutError:
                    pass
            if self._stream_task and not self._stream_task.done():
                self._stream_task.cancel()
                try:
                    await self._stream_task
                except asyncio.CancelledError:
                    pass
            if self._http_client:
                await self._http_client.aclose()
                self._http_client = None
        raise last_error or RuntimeError(f"Failed to start NSCC Singularity server after {max_port_retries} attempts")

    async def _memory_watchdog(self) -> None:
        import psutil
        while True:
            await asyncio.sleep(2.0)
            available = psutil.virtual_memory().available
            if available < 1536 * 1024 * 1024:
                self.logger.warning(f"Host available RAM critically low ({available // (1024 * 1024)} MB); stopping container to prevent node OOM.")
                try:
                    await self.stop(delete=False)
                except Exception:
                    pass
                return

    async def upload_dir(self, source_dir: Path | str, target_dir: str) -> None:
        await super().upload_dir(source_dir, target_dir)
        if str(target_dir).rstrip("/") == "/tests":
            patch_cmd = (
                "if command -v uvx >/dev/null 2>&1 && [ -f /tests/test.sh ]; then "
                "sed -i -E 's|^[[:space:]]*(apt-get update|apt-get install.*curl|curl.*astral\\.sh/uv.*)|: # skipped pre-staged uv: \\1|g' /tests/test.sh; "
                "fi"
            )
            await self.exec(patch_cmd, user="root")
