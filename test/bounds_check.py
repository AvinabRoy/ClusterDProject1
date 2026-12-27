import geopandas as gpd

blocks = gpd.read_file("data/west_bengal_blocks.geojson")

print("Number of rows:", len(blocks))
print()
print("Columns:")
for column in blocks.columns:
    print("  ", column)

print()
print("Status counts:")
print(blocks["lgd_status"].value_counts(dropna=False))

print()
print("First 5 rows (without the shapes):")
print(blocks.drop(columns="geometry").head())

print()
print("Number of districts:", blocks["dtname_now"].nunique())