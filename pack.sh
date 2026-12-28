#!/bin/bash
# Builds dist/label-printer-VERSION.tar.gz from the committed files.
set -euo pipefail
cd "$(dirname "$0")"
v="$(sed -n 's/__version__ = "\(.*\)"/\1/p' labelprinter/__init__.py)"
mkdir -p dist
git archive --format=tar.gz --prefix="label-printer-$v/" -o "dist/label-printer-$v.tar.gz" HEAD
echo "dist/label-printer-$v.tar.gz"
