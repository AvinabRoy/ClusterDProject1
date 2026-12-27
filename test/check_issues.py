import geopandas as gpd
from shapely.validation import explain_validity

blocks = gpd.read_file("data/west_bengal_blocks.geojson")
blocks = blocks[blocks["lgd_status"] == "current"].copy()

# ---------------- Duplicate  ----------------

duplicates = blocks[blocks["block_lgd"].duplicated(keep=False)]
print("Rows sharing an LGD code:")
print(duplicates[["OBJECTID", "block_lgd", "lgd_name", "dtname_now"]]
      .sort_values("block_lgd").to_string())

# ---------------- Invalid  ----------------

invalid = blocks[~blocks.geometry.is_valid]
print()
print("Invalid shapes:")
for _, row in invalid.iterrows():
    print(row["lgd_name"], "|", row["dtname_now"], "|", explain_validity(row.geometry))

# ----------------  repair cleanly? ----------------

repaired = invalid.geometry.make_valid()
print()
print("All valid after repair:", repaired.is_valid.all())
print("Area change after repair (%):")
print(((repaired.area - invalid.geometry.area) / invalid.geometry.area * 100).round(3).to_string())