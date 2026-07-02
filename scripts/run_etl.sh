#!/bin/bash
# Runs the IMD ETL pipeline (Extract -> Transform -> Validate -> Load).
# Must be run from the repo root (ClimateTwin/) with the venv activated.

set -e

echo "Running IMD ETL pipeline..."
python3 -m backend.scripts_run_imd_etl

echo ""
echo "Done. Check backend/etl/logs/etl_run.log for full details."
echo "Verify via API: start the server and GET /api/v1/districts"
