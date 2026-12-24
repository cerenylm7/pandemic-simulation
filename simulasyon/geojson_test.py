import json

with open("../data/turkiye_provinces.geojson", "r", encoding="utf-8") as f:
    data = json.load(f)

print(json.dumps(data["features"][0]["properties"], indent=4, ensure_ascii=False))
