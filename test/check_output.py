import pandas as pd

table = pd.read_csv("output/gate_by_block.csv")

# ---------------- Completeness ----------------

print("Rows:", len(table))
print("Blocks with no gate score:", table["gate_score"].isna().sum())
missing = table.isna().sum()
print("Columns with missing values:", missing[missing > 0].to_dict() or "none")

# ---------------- Spread of the scores ----------------

score_columns = ["texture_score", "bulk_density_score", "ph_score", "gate_score", "unfit_pct"]
print()
print(table[score_columns].describe().round(3).to_string())

# ---------------- Which factor limits each block ----------------

limiting = table[["texture_score", "bulk_density_score", "ph_score"]].idxmin(axis=1)
print()
print("Lowest of the three scores, by block count:")
print(limiting.value_counts().to_string())

# ---------------- Lowest and highest blocks ----------------

columns = ["block", "district", "texture_name", "ph", "bulk_density_g_cm3",
           "gate_score", "unfit_pct"]
print()
print("Lowest 10 gate scores:")
print(table.nsmallest(10, "gate_score")[columns].to_string(index=False))
print()
print("Highest 10 gate scores:")
print(table.nlargest(10, "gate_score")[columns].to_string(index=False))

# ---------------- Average by district ----------------

print()
print("Average gate score by district:")
print(table.groupby("district")["gate_score"].mean().round(3).sort_values().to_string())

# ---------------- Sundarbans region blocks ----------------

sundarbans = ["Gosaba", "Basanti", "Canning-I", "Canning-Ii", "Kultali", "Namkhana",
              "Pathar Pratima", "Sagar", "Kak Dwip", "Mathurapur-Ii", "Hingalganj",
              "Sandeshkhali-I", "Sandeshkhali-Ii"]
print()
print("Sundarbans region blocks:")
print(table[table["block"].isin(sundarbans)][columns].to_string(index=False))