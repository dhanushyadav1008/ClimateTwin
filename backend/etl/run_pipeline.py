from pathlib import Path

from backend.etl.extract.imd_grid import run_imd_grid_pipeline
from backend.database.session import DATABASE_URL

DATASET_DIR = Path("/home/swami/Desktop/dataset")

REPORT_PATH = Path("backend/etl/logs/dataset_report.json")


if __name__ == "__main__":

    result = run_imd_grid_pipeline(
        db_url=DATABASE_URL,
        dataset_dir=DATASET_DIR,
        report_path=REPORT_PATH,

        # First test only
	limit_netcdf_files=None,
	limit_dates_per_file=None,
        materialize_snapshots=True,
    )

    print("=" * 60)
    print("PIPELINE COMPLETED")
    print("=" * 60)

    print(result)

