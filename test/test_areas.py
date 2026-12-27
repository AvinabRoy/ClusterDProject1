from hyperlocal.selection.areas import Area

results = []


# ---------------- A ----------------

def check(label, ok, detail=""):
    results.append(ok)
    if ok:
        print("OK  ", label)
    else:
        print("FAIL", label, "->", detail)


# ---------------- A square  known centre ----------------

square = {
    "type": "Polygon",
    "coordinates": [[[88.4, 23.4], [88.5, 23.4], [88.5, 23.5],
                     [88.4, 23.5], [88.4, 23.4]]],
}


# ---------------- Automatic centroid and ar ----------------

area = Area("T1", "Test block", square, district="Test district")
check("centroid latitude is 23.45", abs(area.centroid_coords[0] - 23.45) < 0.001, area.centroid_coords)
check("centroid longitude is 88.45", abs(area.centroid_coords[1] - 88.45) < 0.001, area.centroid_coords)
check("approximate area is about 114 km2", 105 <= area.area_sq_km <= 120, area.area_sq_km)


# ---------------- Exact area passed  ----------------

exact = Area("T2", "Exact area", square, area_sq_km=50.0)
check("an exact area is kept", exact.area_sq_km == 50.0, exact.area_sq_km)


# ---------------- Invalid  ----------------

try:
    Area("T3", "Bad type", square, area_type="city")
    check("an invalid area type is rejected", False, "no error was raised")
except ValueError:
    check("an invalid area type is rejected", True)


# ---------------- Dictionary ----------------

data = area.to_dict()
expected_keys = ["area_id", "name", "district", "area_type",
                 "centroid_coords", "area_sq_km", "boundary_geojson"]
check("to_dict has every field", all(key in data for key in expected_keys), list(data))
check("district is stored", data["district"] == "Test district", data["district"])


# ---------------- S ----------------

print()
print(f"{sum(results)} of {len(results)} checks passed")