from hyperlocal.selection.blocks import load_blocks

areas = load_blocks()
results = []


# ---------------- A ----------------

def check(label, ok, detail=""):
    results.append(ok)
    if ok:
        print("OK  ", label)
    else:
        print("FAIL", label, "->", detail)


# ---------------- Checks ----------------

check("341 blocks loaded", len(areas) == 341, len(areas))
check("block IDs are unique", len({a.area_id for a in areas}) == len(areas))
check("every block has a name", all(a.name for a in areas))
check("every block has a district", all(a.district for a in areas))
check("22 districts", len({a.district for a in areas}) == 22,
      len({a.district for a in areas}))
check("every area is positive", all(a.area_sq_km > 0 for a in areas))
check("boundaries are polygons",
      all(a.boundary_geojson["type"] in ("Polygon", "MultiPolygon") for a in areas))
check("centroids lie inside West Bengal's extent",
      all(21.0 <= a.centroid_coords[0] <= 27.5 and 85.5 <= a.centroid_coords[1] <= 90.0
          for a in areas))


# ---------------- C ----------------

by_size = sorted(areas, key=lambda a: a.area_sq_km)
print()
print("Total area (km2):", round(sum(a.area_sq_km for a in areas)))
print("Smallest:", by_size[0].name, by_size[0].area_sq_km, "km2")
print("Largest: ", by_size[-1].name, by_size[-1].area_sq_km, "km2")
print("Example:", areas[0].area_id, areas[0].name, areas[0].district, areas[0].centroid_coords)

print()
print(f"{sum(results)} of {len(results)} checks passed")