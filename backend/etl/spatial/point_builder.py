from pathlib import Path

import geopandas as gpd
import xarray as xr
from shapely.geometry import Point


DATASET_PATH = Path("/home/swami/Desktop/dataset/RF25_ind2025_rfp25.nc")


def build_rainfall_points(day_index: int = 0) -> gpd.GeoDataFrame:
    """
    Build rainfall GeoDataFrame for one day from the RF25 dataset.
    """

    ds = xr.open_dataset(DATASET_PATH)

    rainfall = ds["RAINFALL"].isel(TIME=day_index)

    df = rainfall.to_dataframe(name="rainfall_mm").reset_index()

    df = df.dropna(subset=["rainfall_mm"])

    geometry = [
        Point(lon, lat)
        for lon, lat in zip(df["LONGITUDE"], df["LATITUDE"])
    ]

    gdf = gpd.GeoDataFrame(
        df,
        geometry=geometry,
        crs="EPSG:4326",
    )

    return gdf


if __name__ == "__main__":

    rainfall_points = build_rainfall_points()

    print("=" * 60)
    print("RAINFALL POINTS CREATED")
    print("=" * 60)

    print()

    print("Total rainfall points:")
    print(len(rainfall_points))

    print()

    print(rainfall_points.head())
