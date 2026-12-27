import ee

from hyperlocal.soil_layers import SOIL_PROPERTIES, load_soil_property
from hyperlocal.gate import (
    TEXTURE_NAMES,
    classify_texture,
    score_texture,
    score_bulk_density,
    score_ph,
    calculate_gate,
    build_gate_image,
)

ee.Initialize(project="clusterdproject1-vuln")

POINT = ee.Geometry.Point([88.4, 23.4])
results = []


# ---------------- A ----------------

def check(label, ok, detail=""):
    results.append(ok)
    if ok:
        print("OK  ", label)
    else:
        print("FAIL", label, "->", detail)


def close(actual, expected, tolerance=0.01):
    return actual is not None and abs(actual - expected) <= tolerance


def const(value):
    return ee.Image.constant(value).toFloat()


def read(image):
    return image.rename("v").reduceRegion(ee.Reducer.first(), POINT, 1000).getInfo()["v"]


def read_all(image):
    return image.reduceRegion(ee.Reducer.first(), POINT, 1000).getInfo()


# ---------------- L ----------------

districts = ee.FeatureCollection("FAO/GAUL/2015/level2").filter(
    ee.Filter.eq("ADM1_NAME", "West Bengal")
)
nadia = districts.filter(ee.Filter.eq("ADM2_NAME", "Nadia")).geometry()

stack = ee.Image.cat([load_soil_property(name) for name in SOIL_PROPERTIES])
means = stack.reduceRegion(
    reducer=ee.Reducer.mean(), geometry=nadia, scale=250, maxPixels=1e9,
).getInfo()

check("loader returns every property", all(means.get(n) is not None for n in SOIL_PROPERTIES), means)
texture_sum = means["sand"] + means["silt"] + means["clay"]
check("sand + silt + clay is about 100%", 90 <= texture_sum <= 110, texture_sum)
check("pH is realistic (4 to 9)", 4 <= means["ph"] <= 9, means["ph"])
check("bulk density is in g/cm3 (0.8 to 1.8)", 0.8 <= means["bulk_density"] <= 1.8, means["bulk_density"])
check("SOC is positive", means["soc"] > 0, means["soc"])
check("CEC is positive", means["cec"] > 0, means["cec"])


# ---------------- TC ----------------

texture_cases = [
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
    (20, 20, 10, "loam"),
    (78, 14, 8, "sandy loam"),
    (75, 15, 10, "sandy loam"),
]

for sand, silt, clay, expected in texture_cases:
    number = read(classify_texture(const(sand), const(silt), const(clay)))
    got = TEXTURE_NAMES[int(number)]
    check(f"texture {(sand, silt, clay)} is {expected}", got == expected, f"got {got}")


# ---------------- TS ----------------

for number, expected in [(4, 1.0), (3, 0.8), (6, 0.5), (1, 0.3), (12, 0.3)]:
    score = read(score_texture(const(number)))
    check(f"texture score for {TEXTURE_NAMES[number]} is {expected}", close(score, expected), f"got {score}")


# ---------------- BD  ----------------

bd_cases = [
    (1, 1.50, 1.0, 0),
    (1, 1.70, 0.5, 0),
    (1, 1.85, 0.0, 1),
    (4, 1.40, 1.0, 0),
    (4, 1.525, 0.5, 0),
    (4, 1.70, 0.0, 1),
    (12, 1.00, 1.0, 0),
    (12, 1.285, 0.5, 0),
    (12, 1.50, 0.0, 1),
]

for texture_class, density, expected_score, expected_flag in bd_cases:
    score_image, dense_image = score_bulk_density(const(density), const(texture_class))
    score = read(score_image)
    flag = read(dense_image)
    label = f"bulk density {density} in {TEXTURE_NAMES[texture_class]}"
    check(f"{label} scores {expected_score}", close(score, expected_score), f"got {score}")
    check(f"{label} too-dense flag is {expected_flag}", flag == expected_flag, f"got {flag}")


# ----------------  pH  ----------------

ph_cases = [
    (4.0, 0.0), (4.5, 0.0), (5.0, 0.1), (5.5, 0.2), (5.75, 0.6),
    (6.0, 1.0), (6.8, 1.0), (7.5, 1.0), (8.0, 0.6), (8.5, 0.2),
    (9.0, 0.1), (9.5, 0.0), (10.0, 0.0),
]

for ph, expected in ph_cases:
    score = read(score_ph(const(ph)))
    check(f"pH {ph} scores {expected}", close(score, expected), f"got {score}")


# ----------------  Gate score ||unfit flag ----------------

# (name, sand, silt, clay, bulk density, pH, texture, bulk density score, pH score, gate, unfit)
gate_cases = [
    ("ideal loam",       40, 40, 20, 1.20, 6.5, 1.0, 1.0, 1.0, 1.0, 0),
    ("sandy texture",    90, 5, 5,   1.20, 6.5, 0.3, 1.0, 1.0, 0.3, 0),
    ("acidic soil",      40, 40, 20, 1.20, 5.0, 1.0, 1.0, 0.1, 0.1, 1),
    ("compacted soil",   40, 40, 20, 1.55, 6.5, 1.0, 0.4, 1.0, 0.4, 0),
    ("too dense soil",   40, 40, 20, 1.75, 6.5, 1.0, 0.0, 1.0, 0.0, 1),
]

for name, sand, silt, clay, density, ph, t_exp, b_exp, p_exp, g_exp, u_exp in gate_cases:
    gate = read_all(calculate_gate(const(sand), const(silt), const(clay), const(density), const(ph)))
    check(f"{name}: texture score", close(gate["texture_score"], t_exp), gate)
    check(f"{name}: bulk density score", close(gate["bulk_density_score"], b_exp), gate)
    check(f"{name}: pH score", close(gate["ph_score"], p_exp), gate)
    check(f"{name}: gate score is {g_exp}", close(gate["gate_score"], g_exp), gate)
    lowest = min(gate["texture_score"], gate["bulk_density_score"], gate["ph_score"])
    check(f"{name}: gate score equals the lowest score", close(gate["gate_score"], lowest, 0.001), gate)
    check(f"{name}: unfit flag is {u_exp}", gate["unfit"] == u_exp, gate)


# ----------------  Full run  ----------------

bands = ["texture_score", "bulk_density_score", "ph_score", "gate_score", "unfit"]
nadia_means = build_gate_image().select(bands).reduceRegion(
    reducer=ee.Reducer.mean(), geometry=nadia, scale=250, maxPixels=1e9,
).getInfo()

for band in bands:
    check(f"Nadia {band} is between 0 and 1", 0 <= nadia_means[band] <= 1, nadia_means[band])

lowest_average = min(nadia_means["texture_score"], nadia_means["bulk_density_score"], nadia_means["ph_score"])
check("Nadia gate score is not above the lowest average", nadia_means["gate_score"] <= lowest_average + 0.001, nadia_means)


# ---------------- Con ----------------

print()
print(f"{sum(results)} of {len(results)} checks passed")