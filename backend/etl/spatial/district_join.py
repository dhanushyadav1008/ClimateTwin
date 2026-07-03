from pathlib import Path

import geopandas as gpd

from point_builder import build_rainfall_points


GEOJSON_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "geojson"
    / "india_district.geojson"
)

def load_districts() -> gpd.GeoDataFrame:
    """Load India district polygons."""
    districts = gpd.read_file(GEOJSON_PATH)
    districts = districts[["NAME_1", "NAME_2", "geometry"]]
    return districts


def assign_districts() -> gpd.GeoDataFrame:
    """Assign each rainfall point to its containing district."""

    rainfall_points = build_rainfall_points()

    districts = load_districts()

    joined = gpd.sjoin(
        rainfall_points,
        districts,
        how="inner",
        predicate="within"
    )

    return joined


if __name__ == "__main__":

    joined = assign_districts()

    print("=" * 60)
    print("DISTRICT JOIN COMPLETE")
    print("=" * 60)

    print()

    print("Total mapped rainfall points:")
    print(len(joined))

    print()

    print(
        joined[
            [
                "NAME_1",
                "NAME_2",
                "rainfall_mm"
            ]
        ].head(20)
    )
