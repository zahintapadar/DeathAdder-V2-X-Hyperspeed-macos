#!/bin/bash
# This script runs the Razer GUI with proper Python environment and sudo privileges

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Find a local virtual environment Python (.venv preferred, then venv)
VENV_PYTHON=""
for candidate in \
    "$SCRIPT_DIR/.venv/bin/python" \
    "$SCRIPT_DIR/.venv/bin/python3" \
    "$SCRIPT_DIR/venv/bin/python" \
    "$SCRIPT_DIR/venv/bin/python3"
do
    if [ -f "$candidate" ]; then
        VENV_PYTHON="$candidate"
        break
    fi
done

if [ -z "$VENV_PYTHON" ]; then
    echo "Error: No virtual environment found in $SCRIPT_DIR/.venv or $SCRIPT_DIR/venv"
    echo "Please create one first:"
    echo "  python3 -m venv .venv"
    echo "  source .venv/bin/activate"
    echo "  pip install -r requirements.txt"
    exit 1
fi

# Get the GUI script path
GUI_SCRIPT="$SCRIPT_DIR/${1:-razer_gui.py}"

# Check if the GUI script exists
if [ ! -f "$GUI_SCRIPT" ]; then
    echo "Error: GUI script not found at $GUI_SCRIPT"
    exit 1
fi

# Run with sudo, preserving the environment
sudo "$VENV_PYTHON" "$GUI_SCRIPT"
