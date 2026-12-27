import json
import time
from pathlib import Path

import ee
import pandas as pd

from hyperlocal.gate import build_gate_image, TEXTURE_NAMES
from hyperlocal.soil_layers import load_soil_property

# ---------------- Settings ----------------

SCALE = 250
BATCH_SIZE = 25
RETRIES = 3
RAW_PROPERTIES = ["sand", "silt", "clay", "bulk_density", "ph"]
SCORE_BANDS = ["texture_score", "bulk_density_score", "ph_score", "gate_score", "unfit"]
MEAN_BANDS = RAW_PROPERTIES + SCORE_BANDS

COLUMN_NAMES = {
    "sand": "sand_pct",
    "silt": "silt_pct",
    "clay": "clay_pct",
    "bulk_density": "bulk_density_g_cm3",
}


# ---------------- Images ----------------

def build_images():
    raw = ee.Image.cat([load_soil_property(name) for name in RAW_PROPERTIES])
    gate = build_gate_image()
    mean_image = ee.Image.cat([raw, gate.select(SCORE_BANDS)])
    texture_image = gate.select("texture_class")
    return mean_image, texture_image


# ---------------- Features ----------------

def make_features(areas):
    features = []
    for area in areas:
        # Round trip through JSON so every coordinate is a plain list.
        geojson = json.loads(json.dumps(area.boundary_geojson))
        geometry = ee.Geometry(geojson, None, False)
        features.append(ee.Feature(geometry, {"area_id": area.area_id}))
    return ee.FeatureCollection(features)


# ---------------- Fetching ----------------

def _fetch(collection):
    for attempt in range(RETRIES):
        try:
            return collection.getInfo()
        except ee.EEException as error:
            if attempt == RETRIES - 1:
                raise
            print("  retrying after error:", error)
            time.sleep(5)


def _to_table(info):
    return pd.DataFrame([feature["properties"] for feature in info["features"]])


# ---------------- Running the gate ----------------

def run_gate(areas, batch_size=BATCH_SIZE):
    mean_image, texture_image = build_images()
    tables = []

    for start in range(0, len(areas), batch_size):
        batch = areas[start:start + batch_size]
        print(f"Blocks {start + 1} to {start + len(batch)} of {len(areas)}")
        features = make_features(batch)

        means = mean_image.reduceRegions(
            collection=features, reducer=ee.Reducer.mean(),
            scale=SCALE, tileScale=4,
        ).select(["area_id"] + MEAN_BANDS, retainGeometry=False)

        modes = texture_image.reduceRegions(
            collection=features, reducer=ee.Reducer.mode(),
            scale=SCALE, tileScale=4,
        ).select(["area_id", "mode"], ["area_id", "texture_class"], retainGeometry=False)

        mean_table = _to_table(_fetch(means))
        mode_table = _to_table(_fetch(modes))
        tables.append(mean_table.merge(mode_table, on="area_id", how="left"))

    return pd.concat(tables, ignore_index=True)


# ---------------- Final table ----------------

def build_table(areas, results):
    info = pd.DataFrame([
        {"area_id": a.area_id, "block": a.name, "district": a.district,
         "area_sq_km": a.area_sq_km}
        for a in areas
    ])
    table = info.merge(results, on="area_id", how="left")

    table["unfit_pct"] = table["unfit"] * 100
    table["texture_name"] = table["texture_class"].apply(
        lambda value: TEXTURE_NAMES[int(round(value))] if pd.notna(value) else None
    )
    table = table.rename(columns=COLUMN_NAMES)

    columns = [
        "area_id", "block", "district", "area_sq_km",
        "sand_pct", "silt_pct", "clay_pct", "bulk_density_g_cm3", "ph",
        "texture_name", "texture_score", "bulk_density_score", "ph_score",
        "gate_score", "unfit_pct",
    ]
    return table[columns].round(3)


# ---------------- Saving ----------------

def save_table(table, path="output/gate_by_block.csv"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)
    print("Saved", len(table), "rows to", path)