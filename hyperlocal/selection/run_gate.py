import ee

from hyperlocal.selection.blocks import load_blocks
from hyperlocal.selection.gate_by_area import run_gate, build_table, save_table

ee.Initialize(project="clusterdproject1-vuln")

# ---------------- Settings ----------------

LIMIT = 10  # number of blocks to run; set to None to run all of them

# ---------------- Run ----------------

areas = load_blocks()
if LIMIT:
    areas = areas[:LIMIT]

results = run_gate(areas)
table = build_table(areas, results)

missing = table["gate_score"].isna().sum()
print("Blocks with no gate score:", missing)

save_table(table)
print(table.head().to_string())