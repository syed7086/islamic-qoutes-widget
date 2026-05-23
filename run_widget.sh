#!/bin/bash

# Exit immediately if any command fails
set -e

# 1. Check if python3 is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed or not in your PATH."
    exit 1
fi

# 2. Check if the project folder exists where you are running this
if [ ! -d "islamic_widget" ]; then
    echo "Error: 'islamic_widget' directory not found."
    echo "Please run this script from the project's root directory."
    exit 1
fi

echo "Starting the Islamic Widget..."

# 3. Set PYTHONPATH to current working directory and run the module
PYTHONPATH="$(pwd)" python3 -m islamic_widget.main