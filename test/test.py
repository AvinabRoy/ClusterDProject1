import ee

ee.Initialize(project="clusterdproject1-vuln")

districts = ee.FeatureCollection("FAO/GAUL/2015/level2").filter(
    ee.Filter.eq("ADM1_NAME", "West Bengal")
)
nadia = districts.filter(ee.Filter.eq("ADM2_NAME", "Nadia"))

ph = ee.Image("OpenLandMap/SOL/SOL_PH-H2O_USDA-4C1A2A_M/v02").select("b0")

result = ph.reduceRegion(
    reducer=ee.Reducer.mean(),
    geometry=nadia.geometry(),
    scale=250,
    maxPixels=1e9,
).getInfo()

print("Mean topsoil pH (x10 scaled):", result["b0"])
print("Mean topsoil pH:", result["b0"] / 10)