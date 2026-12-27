import geopandas as gpd
from shapely.geometry import mapping
from shapely.ops import unary_union

from hyperlocal.selection.areas import Area, RURAL_BLOCK

# ---------------- Settings ----------------

BLOCKS_FILE = "data/west_bengal_blocks.geojson"
AREA_CRS = "EPSG:6933"  # equal-area projection, used only to measure area


# ---------------- Clean ----------------

def _polygons_only(geometry):
    if geometry.geom_type in ("Polygon", "MultiPolygon"):
        return geometry
    parts = [part for part in geometry.geoms
             if part.geom_type in ("Polygon", "MultiPolygon")]
    return unary_union(parts)


def clean_blocks(blocks):
    blocks = blocks[blocks["lgd_status"] == "current"].copy()
    blocks["geometry"] = blocks.geometry.make_valid().apply(_polygons_only)
    return blocks.reset_index(drop=True)


# ---------------- Load ----------------

def load_blocks(path=BLOCKS_FILE):
    blocks = clean_blocks(gpd.read_file(path))
    areas_km2 = blocks.to_crs(AREA_CRS).area / 1e6

    areas = []
    for index, row in blocks.iterrows():
        areas.append(Area(
            area_id=f"WB-{int(row['block_lgd'])}",
            name=row["lgd_name"],
            boundary_geojson=mapping(row.geometry),
            district=row["dtname_now"],
            area_type=RURAL_BLOCK,
            area_sq_km=round(float(areas_km2[index]), 2),
        ))

    ids = [area.area_id for area in areas]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate block IDs found")
    return areas