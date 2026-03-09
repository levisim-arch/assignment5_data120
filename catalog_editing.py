import pandas as pd

#in a separate file so i don't have to rescrape every time

catalog = pd.read_csv("catalog.csv")

seen = set()
filtered = []

#reconstruct dataframe with filtered out duplicates
for _, row in catalog.iterrows():
    course = row["Course Number"]
    equiv_str = row["Equivalent courses"]
    equiv_list = [e.strip() for e in equiv_str.split(",")] if pd.notna(equiv_str) else []
    
    if course not in seen:
        filtered.append(row)
        seen.add(course)
        for e in equiv_list:
            seen.add(e)

deduplicated = pd.DataFrame(filtered)
deduplicated.to_csv("deduplicated.csv")

#clean and change data shape to tall
catalog = catalog.dropna(subset=["Course Name", "Instructor(s)"], how="all")
catalog["Terms offered"] = catalog["Terms offered"].str.split(",")
catalog_exploded = catalog.explode("Terms offered")
catalog_exploded["Terms offered"] = catalog_exploded["Terms offered"].str.strip().str.capitalize()

departments = catalog_exploded.groupby(["Department", "Terms offered"]).size().reset_index(name="Number of classes")
departments.to_csv("departments.csv")
