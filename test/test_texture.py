import ee
from hyperlocal.gate import classify_texture, TEXTURE_NAMES

ee.Initialize(project="clusterdproject1-vuln")

point = ee.Geometry.Point([88.4, 23.4])

# (sand %, silt %, clay %, expected class)
cases = [
    (90, 5, 5, "sand"),
    (80, 12, 8, "loamy sand"),
    (65, 20, 15, "sandy loam"),
    (40, 40, 20, "loam"),
    (20, 65, 15, "silt loam"),
    (5, 90, 5, "silt"),
    (60, 10, 30, "sandy clay loam"),
    (35, 35, 30, "clay loam"),
    (10, 58, 32, "silty clay loam"),
    (50, 5, 45, "sandy clay"),
    (10, 45, 45, "silty clay"),
    (20, 20, 60, "clay"),
]

for sand, silt, clay, expected in cases:
    result = classify_texture(
        ee.Image.constant(sand), ee.Image.constant(silt), ee.Image.constant(clay)
    ).rename("c").reduceRegion(ee.Reducer.first(), point, 1000).getInfo()
    got = TEXTURE_NAMES[int(result["c"])]
    status = "OK  " if got == expected else "FAIL"
    print(status, (sand, silt, clay), "expected", expected, "got", got)