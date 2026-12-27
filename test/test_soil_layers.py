import ee
from hyperlocal.soil_layers import SOIL_PROPERTIES, load_soil_property

ee.Initialize(project="clusterdproject1-vuln")

# Temporary test area: Nadia district. Block boundaries come later.
districts = ee.FeatureCollection("FAO/GAUL/2015/level2").filter(
    ee.Filter.eq("ADM1_NAME", "West Bengal")
)
nadia = districts.filter(ee.Filter.eq("ADM2_NAME", "Nadia")).geometry()

# Stack all eight properties into one image and average over the district.
stack = ee.Image.cat([load_soil_property(name) for name in SOIL_PROPERTIES])
means = stack.reduceRegion(
    reducer=ee.Reducer.mean(),
    geometry=nadia,
    scale=250,
    maxPixels=1e9,
).getInfo()

for name, (_asset, _prefix, _divisor, unit) in SOIL_PROPERTIES.items():
    print(f"{name:13s} {means[name]:8.2f} {unit}")