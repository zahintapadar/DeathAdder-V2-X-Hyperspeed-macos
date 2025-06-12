#!/bin/bash
# This script preserves your pyenv environment when using sudo

# Get the actual Python interpreter path (not the shim)
PYTHON_PATH=$(pyenv which python3)

# If pyenv is not available, fall back to regular which
if [ $? -ne 0 ]; then
    PYTHON_PATH=$(which python3)
fi

# Get the site-packages directory
SITE_PACKAGES=$(python3 -c "import site; print(site.getsitepackages()[0])")

# Get the current PATH
CURRENT_PATH=$PATH

# Run the GUI with sudo, preserving the Python interpreter and PYTHONPATH
sudo PYTHONPATH="$SITE_PACKAGES" PATH="$CURRENT_PATH" "$PYTHON_PATH" $1
