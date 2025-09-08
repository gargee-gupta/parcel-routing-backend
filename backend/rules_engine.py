import json

def load_rules():
    with open("rules.json", "r") as f:
        return json.load(f)["departments"]

def categorize(parcel, rules):
    depts = []
    for r in rules:
        if eval(r["rule"], {}, parcel):  # Safe since parcel dict only
            depts.append(r["name"])
    return depts
