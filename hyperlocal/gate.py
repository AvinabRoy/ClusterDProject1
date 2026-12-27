import ee

from hyperlocal.soil_layers import load_soil_property

# ---------------- Settings ----------------

TEXTURE_NAMES = {
    1: "sand", 2: "loamy sand", 3: "sandy loam", 4: "loam",
    5: "silt loam", 6: "silt", 7: "sandy clay loam", 8: "clay loam",
    9: "silty clay loam", 10: "sandy clay", 11: "silty clay", 12: "clay",
}

TEXTURE_SCORES = {
    4: 1.0,
    5: 0.8, 3: 0.8, 8: 0.8, 7: 0.8, 9: 0.8,
    6: 0.5, 2: 0.5, 10: 0.5, 11: 0.5,
    1: 0.3, 12: 0.3,
}

SANDY_CLASSES = [1, 2, 3]
CLAYEY_CLASSES = [10, 11, 12]
BD_LIMITS = {
    "sandy":  {"ideal": 1.60, "restrict": 1.80},
    "medium": {"ideal": 1.40, "restrict": 1.65},
    "clayey": {"ideal": 1.10, "restrict": 1.47},
}

PH_POINTS = [(4.5, 0.0), (5.5, 0.2), (6.0, 1.0), (7.5, 1.0), (8.5, 0.2), (9.5, 0.0)]

UNFIT_SCORE = 0.2


# ---------------- Texture ----------------

def classify_texture(sand, silt, clay):
    total = sand.add(silt).add(clay)
    sa = sand.divide(total).multiply(100)
    si = silt.divide(total).multiply(100)
    cl = clay.divide(total).multiply(100)

    rules = [
        (3, cl.gte(7).And(cl.lt(20)).And(sa.gt(52)).And(si.add(cl.multiply(2)).gte(30))
              .Or(cl.lt(7).And(si.lt(50)).And(sa.gt(43)).And(si.add(cl.multiply(2)).gte(30)))),
        (2, si.add(cl.multiply(1.5)).gte(15)
              .And(si.add(cl.multiply(2)).lt(30))),
        (1, si.add(cl.multiply(1.5)).lt(15)),
        (4, cl.gte(7).And(cl.lt(27)).And(si.gte(28)).And(si.lt(50))
              .And(sa.lte(52))),
        (5, si.gte(50).And(cl.gte(12)).And(cl.lt(27))
              .Or(si.gte(50).And(si.lt(80)).And(cl.lt(12)))),
        (6, si.gte(80).And(cl.lt(12))),
        (7, cl.gte(20).And(cl.lt(35)).And(si.lt(28)).And(sa.gt(45))),
        (8, cl.gte(27).And(cl.lt(40)).And(sa.gt(20)).And(sa.lte(45))),
        (9, cl.gte(27).And(cl.lt(40)).And(sa.lte(20))),
        (10, cl.gte(35).And(sa.gt(45))),
        (11, cl.gte(40).And(si.gte(40))),
        (12, cl.gte(40).And(sa.lte(45)).And(si.lt(40))),
    ]

    texture = ee.Image.constant(0).toFloat()
    for number, condition in rules:
        texture = texture.where(condition, number)

    return texture.updateMask(total).updateMask(texture.gt(0))


def score_texture(texture_class):
    score = ee.Image.constant(0).toFloat()
    for number, value in TEXTURE_SCORES.items():
        score = score.where(texture_class.eq(number), value)
    return score.updateMask(texture_class.mask())


# ---------------- Bulk density ----------------

def _texture_group(class_number):
    if class_number in SANDY_CLASSES:
        return "sandy"
    if class_number in CLAYEY_CLASSES:
        return "clayey"
    return "medium"


def _limit_image(texture_class, key):
    codes = list(range(1, 13))
    values = [BD_LIMITS[_texture_group(code)][key] for code in codes]
    return texture_class.remap(codes, values)


def score_bulk_density(bulk_density, texture_class):
    ideal = _limit_image(texture_class, "ideal")
    restrict = _limit_image(texture_class, "restrict")

    score = (restrict.subtract(bulk_density)
             .divide(restrict.subtract(ideal))
             .clamp(0, 1))
    too_dense = bulk_density.gte(restrict)
    return score, too_dense


# ---------------- pH ----------------

def score_ph(ph):
    score = ee.Image.constant(0).toFloat()

    for (x0, y0), (x1, y1) in zip(PH_POINTS[:-1], PH_POINTS[1:]):
        in_segment = ph.gte(x0).And(ph.lt(x1))
        line = ph.subtract(x0).multiply((y1 - y0) / (x1 - x0)).add(y0)
        score = score.where(in_segment, line)

    score = score.where(ph.gte(PH_POINTS[-1][0]), PH_POINTS[-1][1])
    score = score.where(ph.lt(PH_POINTS[0][0]), PH_POINTS[0][1])
    return score.updateMask(ph.mask())


# ---------------- The gate ----------------

def calculate_gate(sand, silt, clay, bulk_density, ph):
    texture_class = classify_texture(sand, silt, clay)
    texture_score = score_texture(texture_class)
    bd_score, too_dense = score_bulk_density(bulk_density, texture_class)
    ph_score = score_ph(ph)

    gate_score = texture_score.min(bd_score).min(ph_score)
    unfit = gate_score.lte(UNFIT_SCORE).Or(too_dense)

    return ee.Image.cat([
        texture_class.rename("texture_class"),
        texture_score.rename("texture_score"),
        bd_score.rename("bulk_density_score"),
        ph_score.rename("ph_score"),
        gate_score.rename("gate_score"),
        unfit.rename("unfit"),
    ])


def build_gate_image():
    return calculate_gate(
        load_soil_property("sand"),
        load_soil_property("silt"),
        load_soil_property("clay"),
        load_soil_property("bulk_density"),
        load_soil_property("ph"),
    )