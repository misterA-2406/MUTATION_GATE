#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
python /tests/run_eval.py
