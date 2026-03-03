#!/usr/bin/env bash
set -euo pipefail

PYTHON_MIN_MAJOR=3
PYTHON_MIN_MINOR=11
VENV_DIR=".venv"

# ---------- helpers ----------
info()  { printf "\033[1;34m==> %s\033[0m\n" "$*"; }
ok()    { printf "\033[1;32m==> %s\033[0m\n" "$*"; }
warn()  { printf "\033[1;33m==> %s\033[0m\n" "$*"; }
fail()  { printf "\033[1;31mERROR: %s\033[0m\n" "$*" >&2; exit 1; }

# ---------- find Python >= 3.11 ----------
find_python() {
    for cmd in python3.13 python3.12 python3.11 python3 python; do
        if command -v "$cmd" &>/dev/null; then
            local ver
            ver=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null) || continue
            local major minor
            major=${ver%%.*}
            minor=${ver#*.}
            if [ "$major" -ge "$PYTHON_MIN_MAJOR" ] && [ "$minor" -ge "$PYTHON_MIN_MINOR" ]; then
                echo "$cmd"
                return 0
            fi
        fi
    done
    return 1
}

# ---------- 1. Check Python ----------
info "Checking for Python >= ${PYTHON_MIN_MAJOR}.${PYTHON_MIN_MINOR}..."
PYTHON=$(find_python) || fail "Python >= ${PYTHON_MIN_MAJOR}.${PYTHON_MIN_MINOR} is required but not found. Install it via: brew install python@3.13  (macOS) or  sudo apt install python3.13  (Ubuntu)"
PYTHON_VER=$($PYTHON --version)
ok "Found $PYTHON_VER ($PYTHON)"

# ---------- 2. Create virtual environment ----------
if [ -d "$VENV_DIR" ]; then
    info "Virtual environment already exists at $VENV_DIR"
else
    info "Creating virtual environment..."
    if command -v uv &>/dev/null; then
        uv venv "$VENV_DIR" --python "$PYTHON"
    else
        "$PYTHON" -m venv "$VENV_DIR"
    fi
    ok "Virtual environment created at $VENV_DIR"
fi

# ---------- 3. Install dependencies ----------
info "Installing dependencies..."
if command -v uv &>/dev/null; then
    uv pip install -e ".[dev]"
else
    "$VENV_DIR/bin/pip" install --upgrade pip
    "$VENV_DIR/bin/pip" install -e ".[dev]"
fi
ok "Dependencies installed"

# ---------- 4. Set up .env ----------
if [ ! -f .env ]; then
    cp .env.example .env
    warn "Created .env from .env.example — edit it to add your API keys"
else
    info ".env already exists, skipping"
fi

# ---------- 5. Verify ----------
info "Verifying installation..."
"$VENV_DIR/bin/python" -c "from app.main import app; print(f'  {app.title} v{app.version} — OK')"

# ---------- Done ----------
echo ""
ok "Setup complete!"
echo ""
echo "  Next steps:"
echo "    1. Edit .env and add at least one provider API key"
echo "    2. Activate the environment:  source $VENV_DIR/bin/activate"
echo "    3. Start the server:          uvicorn app.main:app --reload"
echo ""
