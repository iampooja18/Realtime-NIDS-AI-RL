#!/usr/bin/env bash
# =============================================================================
# NIDS – One-Shot Setup & Run Script
# =============================================================================
set -e

VENV_DIR=".venv"
PYTHON="python3"

print_step() { echo -e "\n\033[1;36m▶ $1\033[0m"; }
print_ok()   { echo -e "\033[1;32m✓ $1\033[0m"; }
print_warn() { echo -e "\033[1;33m⚠ $1\033[0m"; }

# ── 1. Python virtual environment ────────────────────────────────────────────
print_step "Creating Python virtual environment"
if [ ! -d "$VENV_DIR" ]; then
    $PYTHON -m venv "$VENV_DIR"
    print_ok "venv created at $VENV_DIR"
else
    print_ok "venv already exists"
fi
source "$VENV_DIR/bin/activate"

# ── 2. System dependencies ───────────────────────────────────────────────────
print_step "Installing system dependencies (requires sudo)"
if command -v apt-get &>/dev/null; then
    sudo apt-get update -qq
    sudo apt-get install -y -qq \
        libpcap-dev \
        tcpdump \
        iproute2 \
        iptables \
        libglib2.0-0
    print_ok "System packages installed"
elif command -v brew &>/dev/null; then
    brew install libpcap 2>/dev/null || true
    print_ok "Homebrew packages installed"
else
    print_warn "Unknown package manager – install libpcap manually"
fi

# ── 3. Python packages ───────────────────────────────────────────────────────
print_step "Installing Python packages"
pip install --upgrade pip -q
pip install -r requirements.txt -q
print_ok "Python packages installed"

# ── 4. Directory structure ───────────────────────────────────────────────────
print_step "Creating directories"
mkdir -p data/cicids2018 data/buffer saved_models logs
print_ok "Directories ready"

print_ok "Setup complete!"
echo ""
echo "─────────────────────────────────────────────────────"
echo "  NEXT STEPS:"
echo ""
echo "  1. Place CICIDS-2018 CSV files in:  data/cicids2018/"
echo ""
echo "  2. Train models:"
echo "     python main.py train"
echo ""
echo "  3. Start API + real-time engine:"
echo "     sudo python main.py run"
echo ""
echo "  4. Start dashboard (separate terminal):"
echo "     python main.py dashboard"
echo ""
echo "  5. (Optional) Federated learning:"
echo "     python main.py fl-server          # terminal 1"
echo "     python main.py fl-client          # terminal 2"
echo "─────────────────────────────────────────────────────"
