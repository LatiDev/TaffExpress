#!/bin/sh
set -eu

data_dir=/home/node/.n8n
marker="$data_dir/.imported"

if [ -f "$marker" ]; then
    echo "Already imported, skipping."
    exit 0
fi

n8n import:workflow --separate --input=/import/workflows

touch "$marker"
