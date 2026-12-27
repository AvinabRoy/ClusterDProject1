import geopandas as gpd

blocks = gpd.read_file("data/west_bengal_blocks.geojson")

# ----------------  blocks without  LGD code ----------------

no_code = blocks[blocks["lgd_status"] == "no_code"]
print("Rows with no LGD code:")
print(no_code[["OBJECTID", "block_name", "lgd_name", "district", "dtname_now", "block_lgd"]].to_string())

# ---------------- BPD ----------------

print()
print("Blocks per district:")
print(blocks["dtname_now"].value_counts().sort_index().to_string())

# ---------------- Shape and data quality ----------------

print()
print("CRS:", blocks.crs)
print("Invalid shapes:", (~blocks.geometry.is_valid).sum())
print("Empty shapes:", blocks.geometry.is_empty.sum())
print("Duplicate LGD codes:", blocks["block_lgd"].dropna().duplicated().sum())
print("Missing LGD names:", blocks["lgd_name"].isna().sum())

# ----------------  changed ----------------

old = blocks["district"].astype(str).str.upper().str.strip()
new = blocks["dtname_now"].astype(str).str.upper().str.strip()
moved = blocks[old != new]
print()
print("Blocks where the old and current district differ:", len(moved))
print(moved[["lgd_name", "district", "dtname_now"]].to_string())