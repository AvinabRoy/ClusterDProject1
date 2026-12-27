import ee
from hyperlocal.gate import build_gate_image, TEXTURE_NAMES

ee.Initialize(project="clusterdproject1-vuln")

# Temporary test area: Nadia district. Block boundaries come later.
districts = ee.FeatureCollection("FAO/GAUL/2015/level2").filter(
    ee.Filter.eq("ADM1_NAME", "West Bengal")
)
nadia = districts.filter(ee.Filter.eq("ADM2_NAME", "Nadia")).geometry()

gate = build_gate_image()

# Average of each score. The unfit flag is 0 or 1, so its average is
# the share of unfit land.
score_bands = ["texture_score", "bulk_density_score", "ph_score", "gate_score", "unfit"]
means = gate.select(score_bands).reduceRegion(
    reducer=ee.Reducer.mean(), geometry=nadia, scale=250, maxPixels=1e9,
).getInfo()

# Most common texture class.
common = gate.select("texture_class").reduceRegion(
    reducer=ee.Reducer.mode(), geometry=nadia, scale=250, maxPixels=1e9,
).getInfo()

for name in score_bands[:-1]:
    print(f"{name:20s} {means[name]:.3f}")
print(f"{'unfit land':20s} {means['unfit'] * 100:.1f}%")
print("most common texture:", TEXTURE_NAMES[int(round(common["texture_class"]))])