import ee

DEPTH_LAYERS = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}

SOIL_PROPERTIES = {
    "sand":         ("sand_mean",     "sand",     10,  "%"),
    "silt":         ("silt_mean",     "silt",     10,  "%"),
    "clay":         ("clay_mean",     "clay",     10,  "%"),
    "bulk_density": ("bdod_mean",     "bdod",     100, "g/cm3"),
    "ph":           ("phh2o_mean",    "phh2o",    10,  "pH"),
    "soc":          ("soc_mean",      "soc",      10,  "g/kg"),
    "cec":          ("cec_mean",      "cec",      10,  "cmol/kg"),
    "nitrogen":     ("nitrogen_mean", "nitrogen", 100, "g/kg"),
}


def load_soil_property(name):
    asset_name, prefix, divisor, _unit = SOIL_PROPERTIES[name]
    image = ee.Image(f"projects/soilgrids-isric/{asset_name}")

    weighted_sum = ee.Image(0)
    for depth, thickness in DEPTH_LAYERS.items():
        band = image.select(f"{prefix}_{depth}_mean")
        weighted_sum = weighted_sum.add(band.multiply(thickness))

    total_thickness = sum(DEPTH_LAYERS.values())
    return weighted_sum.divide(total_thickness).divide(divisor).rename(name)