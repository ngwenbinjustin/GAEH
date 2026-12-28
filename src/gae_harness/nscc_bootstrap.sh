#!/bin/bash
export WORKDIR="${1:-/app}"; shift
mkdir -p "$WORKDIR"
ulimit -s unlimited 2>/dev/null || ulimit -s "$(ulimit -Hs)" 2>/dev/null || true
ulimit -v unlimited 2>/dev/null || ulimit -v "$(ulimit -Hv)" 2>/dev/null || true
ulimit -m unlimited 2>/dev/null || ulimit -m "$(ulimit -Hm)" 2>/dev/null || true
ulimit -d unlimited 2>/dev/null || ulimit -d "$(ulimit -Hd)" 2>/dev/null || true
ulimit -n 65536 2>/dev/null || ulimit -n "$(ulimit -Hn)" 2>/dev/null || true
unset OMP_NUM_THREADS OPENBLAS_NUM_THREADS MKL_NUM_THREADS
mkdir -p /etc/apt/apt.conf.d /etc/dpkg/dpkg.cfg.d /root/.local/bin /root/.local/share/uv/python
printf 'APT::Sandbox::User "root";\n' > /etc/apt/apt.conf.d/99nscc-root
printf 'force-confdef\nforce-confold\n' > /etc/dpkg/dpkg.cfg.d/99nscc
sed -i 's/\bchown\b/true # chown/g' /var/lib/dpkg/info/*.postinst 2>/dev/null || true
export HOME="/root" EDITOR="vi" VISUAL="vi" PAGER="cat" LANG="C.UTF-8" LC_ALL="C.UTF-8" TAR_OPTIONS="--no-same-owner"
export PATH="/root/.local/bin:/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin:${PATH:-}"
cat << 'ENVEOF' > /etc/environment
EDITOR="vi"
VISUAL="vi"
PAGER="cat"
LANG="C.UTF-8"
LC_ALL="C.UTF-8"
TAR_OPTIONS="--no-same-owner"
ENVEOF
if [ -d "/scratch_tb/1_Model/.cache/uv_bin" ]; then
    cp -f /scratch_tb/1_Model/.cache/uv_bin/uv /usr/local/bin/uv 2>/dev/null || true
    cp -f /scratch_tb/1_Model/.cache/uv_bin/uvx /usr/local/bin/uvx 2>/dev/null || true
    cp -f /scratch_tb/1_Model/.cache/uv_bin/uv /root/.local/bin/uv 2>/dev/null || true
    cp -f /scratch_tb/1_Model/.cache/uv_bin/uvx /root/.local/bin/uvx 2>/dev/null || true
    chmod +x /usr/local/bin/uv /usr/local/bin/uvx /root/.local/bin/uv /root/.local/bin/uvx 2>/dev/null || true
    printf 'export PATH="/root/.local/bin:/usr/local/bin:$PATH"\n' > /root/.local/bin/env
fi
if [ -d "/scratch_tb/1_Model/.cache/uv_python" ] && [ -z "$(ls -A /root/.local/share/uv/python 2>/dev/null)" ]; then
    cp -a /scratch_tb/1_Model/.cache/uv_python/. /root/.local/share/uv/python/ 2>/dev/null || true
fi
unset UV_PYTHON_INSTALL_DIR
_HARBOR_VENV=/tmp/harbor-server
_HARBOR_PY="$_HARBOR_VENV/bin/python3"
WHEELS="/scratch_tb/1_Model/.cache/wheels"
if [ ! -x "$_HARBOR_PY" ]; then
    if command -v uv >/dev/null 2>&1 && [ -d "$WHEELS" ]; then
        uv venv --quiet --python 3.13.3 --managed-python "$_HARBOR_VENV"
        uv pip install --quiet --python "$_HARBOR_PY" --no-index --find-links="$WHEELS" uvicorn fastapi pydantic
    else
        _SYS_PY="$(command -v python3 || true)"
        "$_SYS_PY" -m venv "$_HARBOR_VENV"
        "$_HARBOR_PY" -m pip install --quiet uvicorn fastapi pydantic
    fi
fi
export HARBOR_PYTHON="$_HARBOR_PY"
exec "$HARBOR_PYTHON" "$@"
