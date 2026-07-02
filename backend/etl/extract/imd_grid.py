from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

import geopandas as gpd
import pandas as pd
import xarray as xr
from shapely.geometry import Point
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database.models import Base, SourceEnum
from backend.etl.load.loader import load_rows


STATE_CODE_OVERRIDES = {
    "Andaman and Nicobar": "AN",
    "Andhra Pradesh": "AP",
    "Arunachal Pradesh": "AR",
    "Assam": "AS",
    "Bihar": "BR",
    "Chandigarh": "CH",
    "Chhattisgarh": "CT",
    "Dadra and Nagar Haveli": "DN",
    "Daman and Diu": "DD",
    "Delhi": "DL",
    "Goa": "GA",
    "Gujarat": "GJ",
    "Haryana": "HR",
    "Himachal Pradesh": "HP",
    "Jammu and Kashmir": "JK",
    "Jharkhand": "JH",
    "Karnataka": "KA",
    "Kerala": "KL",
    "Lakshadweep": "LD",
    "Madhya Pradesh": "MP",
    "Maharashtra": "MH",
    "Manipur": "MN",
    "Meghalaya": "ML",
    "Mizoram": "MZ",
    "Nagaland": "NL",
    "Odisha": "OR",
    "Puducherry": "PY",
    "Punjab": "PB",
    "Rajasthan": "RJ",
    "Sikkim": "SK",
    "Tamil Nadu": "TN",
    "Tripura": "TR",
    "Uttar Pradesh": "UP",
    "Uttarakhand": "UT",
    "West Bengal": "WB",
}


@dataclass(frozen=True)
class DiscoveredAssets:
    netcdf_files: list[Path]
    csv_files: list[Path]
    district_geojson: Path


def discover_imd_assets(base_dir: Path) -> DiscoveredAssets:
    netcdf_files = sorted(
        path for path in base_dir.glob("RF25_ind*_rfp25.nc") if path.name != "RF25_indselect_rfp25.nc"
    )
    csv_files = sorted(base_dir.glob("RF_*_1901-2021.csv"))
    district_geojson = base_dir / "india_district.geojson"
    return DiscoveredAssets(netcdf_files=netcdf_files, csv_files=csv_files, district_geojson=district_geojson)


def build_dataset_report(assets: DiscoveredAssets) -> dict:
    report = {"netcdf": [], "csv": {}, "geojson": {}}

    for path in assets.netcdf_files:
        ds = xr.open_dataset(path)
        try:
            report["netcdf"].append(
                {
                    "file": path.name,
                    "dims": dict(ds.sizes),
                    "coords": list(ds.coords),
                    "data_vars": list(ds.data_vars),
                    "global_attrs": dict(ds.attrs),
                    "variables": {
                        name: {
                            "dims": list(da.dims),
                            "shape": list(da.shape),
                            "dtype": str(da.dtype),
                            "attrs": dict(da.attrs),
                        }
                        for name, da in ds.data_vars.items()
                    },
                }
            )
        finally:
            ds.close()

    for path in assets.csv_files:
        df = pd.read_csv(path)
        report["csv"][path.name] = {
            "shape": list(df.shape),
            "columns": list(df.columns),
            "dtypes": {column: str(dtype) for column, dtype in df.dtypes.items()},
        }

    gdf = gpd.read_file(assets.district_geojson)
    report["geojson"] = {
        "feature_count": int(len(gdf)),
        "columns": list(gdf.columns),
        "crs": str(gdf.crs),
        "geometry_types": {k: int(v) for k, v in gdf.geometry.geom_type.value_counts().to_dict().items()},
    }
    return report


def state_code_from_name(name: str) -> str:
    return STATE_CODE_OVERRIDES.get(name, name[:2].upper())


def extract_district_reference_rows(district_geojson_path: Path) -> list[dict]:
    gdf = gpd.read_file(district_geojson_path)
    rows = []
    for _, row in gdf.iterrows():
        rows.append(
            {
                "state_name": row["NAME_1"],
                "state_code": state_code_from_name(row["NAME_1"]),
                "district_name": row["NAME_2"],
                "district_code": int(row["ID_2"]),
                "geojson_ref": f"{district_geojson_path.name}#ID_2={int(row['ID_2'])}",
                "geometry_wkt": row.geometry.wkt,
            }
        )
    return rows


def _grid_points_for_time_slice(data_array) -> gpd.GeoDataFrame:
    df = data_array.to_dataframe(name="rainfall_mm").reset_index()
    lon_col = next(col for col in df.columns if col.upper() == "LONGITUDE")
    lat_col = next(col for col in df.columns if col.upper() == "LATITUDE")
    time_col = next(col for col in df.columns if col.upper() == "TIME")
    df = df.dropna(subset=["rainfall_mm"])
    geometry = [Point(lon, lat) for lon, lat in zip(df[lon_col], df[lat_col])]
    gdf = gpd.GeoDataFrame(df, geometry=geometry, crs="EPSG:4326")
    gdf = gdf.rename(columns={time_col: "date"})
    return gdf


def aggregate_netcdf_to_district_rainfall(
    netcdf_path: Path,
    district_geojson_path: Path,
    limit_dates: int | None = None,
    district_filter: Iterable[tuple[str, str]] | None = None,
) -> list[dict]:
    districts = gpd.read_file(district_geojson_path)[["NAME_1", "NAME_2", "geometry", "ID_2"]].copy()
    districts = districts.rename(columns={"NAME_1": "state_name", "NAME_2": "district_name", "ID_2": "district_code"})
    districts["state_code"] = districts["state_name"].map(state_code_from_name)
    districts["geojson_ref"] = districts["district_code"].map(lambda value: f"{district_geojson_path.name}#ID_2={int(value)}")

    if district_filter:
        district_filter = set(district_filter)
        districts = districts[
            districts.apply(lambda row: (row["state_name"], row["district_name"]) in district_filter, axis=1)
        ]

    ds = xr.open_dataset(netcdf_path)
    try:
        rainfall = ds[next(iter(ds.data_vars))]
        if limit_dates is not None:
            rainfall = rainfall.isel(TIME=slice(0, limit_dates))

        rows = []
        for time_value in rainfall.coords["TIME"].values:
            day_slice = rainfall.sel(TIME=time_value)
            points = _grid_points_for_time_slice(day_slice)
            joined = gpd.sjoin(points, districts, how="inner", predicate="intersects")
            if joined.empty:
                continue
            aggregated = (
                joined.groupby(["state_name", "state_code", "district_name", "district_code", "geojson_ref"], as_index=False)
                .agg(rainfall_mm=("rainfall_mm", "mean"), grid_cell_count=("rainfall_mm", "size"))
            )
            current_date = pd.Timestamp(time_value).date()
            for _, row in aggregated.iterrows():
                rows.append(
                    {
                        "state_name": row["state_name"],
                        "state_code": row["state_code"],
                        "district_name": row["district_name"],
                        "date": current_date,
                        "rainfall_mm": float(row["rainfall_mm"]),
                        "temperature_c": None,
                        "humidity_pct": None,
                        "source": SourceEnum.IMD,
                        "source_version": netcdf_path.stem,
                        "geojson_ref": row["geojson_ref"],
                        "raw_payload": {
                            "netcdf_file": netcdf_path.name,
                            "aggregation": "district_mean_of_grid_points_intersecting_polygon",
                            "grid_cell_count": int(row["grid_cell_count"]),
                            "district_code": int(row["district_code"]),
                        },
                    }
                )
        return rows
    finally:
        ds.close()


def materialize_climate_snapshots(db, source: SourceEnum = SourceEnum.IMD) -> dict:
    from backend.database.models import ClimateSnapshot, RawClimateRecord

    records = db.query(RawClimateRecord).filter(RawClimateRecord.source == source).all()
    upserted = 0
    for record in records:
        snapshot = (
            db.query(ClimateSnapshot)
            .filter_by(district_id=record.district_id, date=record.date)
            .first()
        )
        if snapshot is None:
            snapshot = ClimateSnapshot(
                district_id=record.district_id,
                date=record.date,
                rainfall_mm=record.rainfall_mm,
                temperature_c=record.temperature_c,
                humidity_pct=record.humidity_pct,
                aqi=record.aqi,
                is_predicted=False,
                source_flags={"source": source.value, "source_version": record.source_version},
            )
            db.add(snapshot)
        else:
            snapshot.rainfall_mm = record.rainfall_mm
            snapshot.temperature_c = record.temperature_c
            snapshot.humidity_pct = record.humidity_pct
            snapshot.aqi = record.aqi
            snapshot.is_predicted = False
            snapshot.source_flags = {"source": source.value, "source_version": record.source_version}
        upserted += 1
    db.commit()
    return {"upserted": upserted}


def run_imd_grid_pipeline(
    db_url: str,
    dataset_dir: Path,
    report_path: Path | None = None,
    limit_netcdf_files: int | None = None,
    limit_dates_per_file: int | None = None,
    district_filter: Iterable[tuple[str, str]] | None = None,
    materialize_snapshots: bool = False,
) -> dict:
    assets = discover_imd_assets(dataset_dir)
    report = build_dataset_report(assets)
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(pd.Series(report).to_json(indent=2), encoding="utf-8")

    netcdf_files = assets.netcdf_files[:limit_netcdf_files] if limit_netcdf_files is not None else assets.netcdf_files
    extracted_rows = []
    for netcdf_path in netcdf_files:
        extracted_rows.extend(
            aggregate_netcdf_to_district_rainfall(
                netcdf_path=netcdf_path,
                district_geojson_path=assets.district_geojson,
                limit_dates=limit_dates_per_file,
                district_filter=district_filter,
            )
        )

    engine = create_engine(db_url, connect_args={"check_same_thread": False} if db_url.startswith("sqlite") else {})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    session = SessionLocal()
    try:
        load_summary = load_rows(session, extracted_rows, source=SourceEnum.IMD, source_version="imd_grid_pipeline")
        snapshot_summary = materialize_climate_snapshots(session, source=SourceEnum.IMD) if materialize_snapshots else None
    finally:
        session.close()

    return {
        "assets": {
            "netcdf_count": len(assets.netcdf_files),
            "csv_count": len(assets.csv_files),
            "district_geojson": str(assets.district_geojson),
        },
        "rows_extracted": len(extracted_rows),
        "load_summary": load_summary,
        "snapshot_summary": snapshot_summary,
        "report_path": str(report_path) if report_path is not None else None,
    }
