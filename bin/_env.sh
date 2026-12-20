# Shared launcher helpers for the NNSVS-based engine (POSIX sh).
# Sourced by bin/neutrino, bin/musicXMLtoLabel and bin/setup.sh.
#
# The engine keeps its Python packages in <engine>/venv.  On the first run
# the helpers find uv (or download it), create a Python 3.12 environment and
# install the packages.  Later runs start at once.

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VENV="$ROOT/venv"
PY="$VENV/bin/python"
TOOLS="$ROOT/tools"
SETUP_FILES="requirements.txt engine-version.txt"

engine_find_uv() {
    UV=""
    for cand in "$TOOLS/uv/uv" "$TOOLS/uv-bin/uv" "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
        if [ -x "$cand" ]; then
            UV="$cand"
            return 0
        fi
    done
    if command -v uv >/dev/null 2>&1; then
        UV=$(command -v uv)
        return 0
    fi
    return 1
}

# True when the environment exists and was built from the current files.
engine_env_current() {
    [ -x "$PY" ] || return 1
    for f in $SETUP_FILES; do
        [ -f "$VENV/.$f" ] || return 1
        cmp -s "$ROOT/$f" "$VENV/.$f" || return 1
    done
    return 0
}

engine_ensure_env() {
    engine_env_current && return 0

    if ! engine_find_uv; then
        echo "[engine] uv is not installed; downloading the uv package manager..." >&2
        mkdir -p "$TOOLS/uv"
        if curl -LsSf -o "$TOOLS/uv/install.sh" https://astral.sh/uv/install.sh; then
            UV_INSTALL_DIR="$TOOLS/uv" UV_NO_MODIFY_PATH=1 UV_PRINT_QUIET=1 \
                sh "$TOOLS/uv/install.sh" >&2 || true
        fi
        engine_find_uv || {
            echo "[engine] could not download uv; check your internet connection" >&2
            return 1
        }
    fi

    if [ ! -x "$PY" ]; then
        echo "[engine] creating the Python 3.12 environment (first run only)..." >&2
        UV_PYTHON_INSTALL_DIR="$TOOLS/python" "$UV" venv --python 3.12 "$VENV" >&2 || return 1
    fi

    echo "[engine] installing engine packages (first run takes a few minutes)..." >&2
    case "$(uname -s 2>/dev/null)" in
        Darwin)
            # macOS wheels on PyPI run on the CPU (and Apple Silicon GPU).
            "$UV" pip install --python "$PY" "torch==2.16.0" >&2 || return 1
            ;;
        *)
            # CPU build: about 200 MB instead of several GB of CUDA libraries.
            "$UV" pip install --python "$PY" \
                --index-url https://download.pytorch.org/whl/cpu "torch==2.16.0" >&2 || return 1
            ;;
    esac
    "$UV" pip install --python "$PY" -r "$ROOT/requirements.txt" >&2 || return 1

    for f in $SETUP_FILES; do
        cp "$ROOT/$f" "$VENV/.$f" || return 1
    done
    echo "[engine] setup complete." >&2
}

# Run one engine module with the engine environment.
engine_run() {
    engine_ensure_env || return 1
    module="$1"
    shift
    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 \
    PYTHONPATH="$ROOT:$ROOT/vendor${PYTHONPATH:+:$PYTHONPATH}" \
        exec "$PY" -m "$module" "$@"
}
