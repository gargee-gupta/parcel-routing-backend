from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import json
from pydantic import BaseModel
from pathlib import Path
import xml.etree.ElementTree as ET
from typing import List

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # in production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RULES_FILE = Path("rules.json")

class Rule(BaseModel):
    name: str
    rule: str

class DepartmentsPayload(BaseModel):
    departments: List[Rule]


def load_rules():
    if RULES_FILE.exists():
        with open(RULES_FILE, "r") as f:
            data = json.load(f)
            return data.get("departments", [])
    return []


@app.post("/parse-xml")
async def parse_xml(file: UploadFile = File(...)):
    contents = await file.read()
    root = ET.fromstring(contents)

    rules = load_rules()
    parcels = []

    for parcel in root.findall(".//Parcel"):  
        receipient_elem = parcel.find("Receipient")
        receipient = receipient_elem.findtext("Name", "")
        weight_text = parcel.findtext("Weight")
        try:
            weight = float(weight_text) if weight_text else None
        except ValueError:
            weight = None

        value_text = parcel.findtext("Value")
        try:
            value = float(value_text) if value_text else None
        except ValueError:
            value = None

        #weight = float(parcel.findtext("Weight", "0") or None)
        #value = float(parcel.findtext("Value", "0") or None)

        matched_departments = []
        for rule in rules:
            try:
                if eval(rule["rule"], {}, {"weight": weight, "value": value}):
                    matched_departments.append(rule["name"])
            except Exception as e:
                print(f"Error evaluating rule {rule}: {e}")

        parcels.append({
            "receipient": receipient,
            "weight": weight,
            "value": value,
            "departments": " → ".join(matched_departments) if matched_departments else "Unassigned"
        })

    return {"parcels": parcels}

@app.get("/rules")
def get_rules():
    if RULES_FILE.exists():
        with open(RULES_FILE, "r") as f:
            data = json.load(f)
            return data
    return {"departments": []}

@app.post("/rules")
def update_rules(payload: DepartmentsPayload):
    with open(RULES_FILE, "w") as f:
        json.dump(payload.model_dump(), f, indent=2)
    return {"status": "success", "updated": len(payload.departments)}

@app.post("/re-evaluate")
def reevaluate_parcels(parcels: List[dict]):
    rules = load_rules()
    updated_parcels = []

    for parcel in parcels:
        weight = float(parcel.get("weight", 0))
        value = float(parcel.get("value", 0))
        matched_departments = []
        
        parcel["departments"] = ""

        for rule in rules:
            try:
                if eval(rule["rule"], {}, {"weight": weight, "value": value}):
                    matched_departments.append(rule["name"])
            except Exception as e:
                print(f"Error evaluating rule {rule}: {e}")

        parcel["departments"] = " → ".join(matched_departments) if matched_departments else "Unassigned"
        updated_parcels.append(parcel)

    return {"parcels": updated_parcels}
