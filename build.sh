#!/bin/bash
set -e

PYINSTALLER=/Library/Frameworks/Python.framework/Versions/3.10/bin/pyinstaller

echo "Building push2remarkable..."
$PYINSTALLER \
    --onefile \
    --name push2remarkable \
    --distpath . \
    push2remarkable.py

echo "Signing binary..."
codesign --force --deep --sign - push2remarkable

echo ""
echo "Build complete: ./push2remarkable"
echo "You can delete the build/ folder and push2remarkable.spec if you like."
