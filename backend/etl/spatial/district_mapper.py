from pathlib import Path

import geopandas as gpd
import pandas as pd
import xarray as xr
from shapely.geometry import Point

GEOJSON_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "geojson"
    / "india_district.geojson"
)
RF25_PATH = Path("/home/swami/Desktop/dataset/RF25_ind2025_rfp25.nc")


def load_districts():
    return gpd.read_file(GEOJSON_PATH)


def load_rainfall_points(day_index=0):
    ds = xr.open_dataset(RF25_PATH)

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
        crs="EPSG:4326"
    )

    return gdf


if __name__ == "__main__":

    districts = load_districts()

    rainfall = load_rainfall_points()

    print("=" * 60)
    print("DISTRICTS")
    print("=" * 60)
    print(len(districts))

    print()

    print("=" * 60)
    print("RAINFALL POINTS")
    print("=" * 60)
    print(len(rainfall))

    print()

    print("=" * 60)
    print("FIRST 5 RAINFALL POINTS")
    print("=" * 60)
    print(
        rainfall[
            [
                "LATITUDE",
                "LONGITUDE",
                "rainfall_mm",
                "geometry"
            ]
        ].head()
    )
