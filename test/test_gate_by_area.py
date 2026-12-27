import ee

from hyperlocal.selection.blocks import load_blocks
from hyperlocal.selection.gate_by_area import run_gate, build_table

ee.Initialize(project="clusterdproject1-vuln")

# ---------------- Helper ----------------

results = []


def check(label, ok, detail=""):
    results.append(ok)
    if ok:
        print("OK  ", label)
    else:
        print("FAIL", label, "->", detail)


# ---------------- Run on five blocks ----------------

areas = load_blocks()[:5]
table = build_table(areas, run_gate(areas, batch_size=5))

# ---------------- Checks ----------------

check("one row per block", len(table) == 5, len(table))
check("block IDs match", list(table["area_id"]) == [a.area_id for a in areas])
check("no missing gate scores", table["gate_score"].notna().all(), table["gate_score"].tolist())

for column in ["texture_score", "bulk_density_score", "ph_score", "gate_score"]:
    check(f"{column} is between 0 and 1", table[column].between(0, 1).all(), table[column].tolist())

check("unfit_pct is between 0 and 100", table["unfit_pct"].between(0, 100).all())

lowest = table[["texture_score", "bulk_density_score", "ph_score"]].min(axis=1)
check("gate score is not above the lowest score", (table["gate_score"] <= lowest + 0.002).all())

total = table["sand_pct"] + table["silt_pct"] + table["clay_pct"]
check("sand + silt + clay is about 100%", total.between(90, 110).all(), total.tolist())
check("pH is realistic", table["ph"].between(4, 9.5).all(), table["ph"].tolist())
check("texture names are present", table["texture_name"].notna().all())

print()
print(table.to_string())
print()
print(f"{sum(results)} of {len(results)} checks passed")