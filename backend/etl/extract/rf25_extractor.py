from pathlib import Path
import pandas as pd
import xarray as xr

DATASET_PATH = Path("/home/swami/Desktop/dataset/RF25_ind2025_rfp25.nc")


def load_dataset():
    return xr.open_dataset(DATASET_PATH)


def extract_day(ds, day_index=0):
    """Extract one day's rainfall grid into a DataFrame."""

    rainfall = ds["RAINFALL"].isel(TIME=day_index)

    df = rainfall.to_dataframe(name="rainfall_mm").reset_index()

    # Keep only valid rainfall values
    df = df.dropna(subset=["rainfall_mm"])

    return df

if __name__ == "__main__":

    ds = load_dataset()

    df = extract_day(ds)

    print("=" * 60)
    print("FIRST 10 ROWS")
    print("=" * 60)

    print(df.head(10))

    print()

    print("=" * 60)
    print("TOTAL GRID CELLS")
    print("=" * 60)

    print(len(df))

    print()

    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    print(df.describe())
