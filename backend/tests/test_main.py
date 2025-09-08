import json
import pytest
from fastapi.testclient import TestClient
import main

@pytest.fixture
def client(tmp_path, monkeypatch):
    temp_rules = tmp_path / "temp_rules.json"
    temp_rules.write_text(json.dumps({
        "departments": [
            {"name": "Insurance", "rule": "value > 1000"},
            {"name": "Mail", "rule": "weight <= 1"},
            {"name": "Regular", "rule": "1 < weight <= 10"},
            {"name": "Heavy", "rule": "weight > 10"}
        ]
    }))
    monkeypatch.setattr(main, "RULES_FILE", temp_rules)
    return TestClient(main.app)


def test_get_rules(client):
    response = client.get("/rules")
    assert response.status_code == 200
    data = response.json()
    assert "departments" in data
    assert len(data["departments"]) == 4
    names = [d["name"] for d in data["departments"]]
    assert "Mail" in names
    assert "Insurance" in names


def test_update_rules(client):
    new_rules = {
        "departments": [
            {"name": "TestDept", "rule": "weight > 0"}
        ]
    }
    response = client.post("/rules", json=new_rules)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    with open(main.RULES_FILE) as f:
        content = json.load(f)
    assert content["departments"][0]["name"] == "TestDept"


def test_reevaluate(client):
    parcels = [
        {"receipient": "Alice", "weight": 0.5, "value": 200},
        {"receipient": "Bob", "weight": 12, "value": 1500},
        {"receipient": "Charlie", "weight": 5, "value": 50}
    ]
    response = client.post("/re-evaluate", json=parcels)
    assert response.status_code == 200
    updated = response.json()["parcels"]

    assert updated[0]["departments"] == "Mail"
    assert updated[1]["departments"] == "Insurance → Heavy"
    assert updated[2]["departments"] == "Regular"


def test_parsing_valid(client):
    xml_content = """
    <root>
        <Parcel>
            <Weight>0.5</Weight>
            <Value>200</Value>
            <Receipient><Name>Alice</Name></Receipient>
        </Parcel>
        <Parcel>
            <Weight>12</Weight>
            <Value>1500</Value>
            <Receipient><Name>Bob</Name></Receipient>
        </Parcel>
    </root>
    """
    files = {"file": ("test.xml", xml_content, "application/xml")}
    response = client.post("/parse-xml", files=files)
    assert response.status_code == 200
    parcels = response.json()["parcels"]

    assert parcels[0]["receipient"] == "Alice"
    assert parcels[0]["departments"] == "Mail"
    assert parcels[1]["receipient"] == "Bob"
    assert parcels[1]["departments"] == "Insurance → Heavy"


def test_parsing_missing_fields(client):
    xml_content = """
    <root>
        <Parcel>
            <Weight></Weight>
            <Receipient><Name>Unknown</Name></Receipient>
        </Parcel>
    </root>
    """
    files = {"file": ("test.xml", xml_content, "application/xml")}
    response = client.post("/parse-xml", files=files)
    assert response.status_code == 200
    parcels = response.json()["parcels"]
    assert parcels[0]["receipient"] == "Unknown"
    assert parcels[0]["departments"] == "Unassigned"


def test_parse_xml_no_rules(tmp_path, monkeypatch):
    """Test parsing XML when the rules file is missing."""
    missing_file = tmp_path / "missing.json"
    monkeypatch.setattr(main, "RULES_FILE", missing_file)
    client = TestClient(main.app)

    xml_content = """
    <root>
        <Parcel>
            <Weight>2</Weight>
            <Value>50</Value>
            <Receipient><Name>Test</Name></Receipient>
        </Parcel>
    </root>
    """
    files = {"file": ("test.xml", xml_content, "application/xml")}
    response = client.post("/parse-xml", files=files)
    assert response.status_code == 200
    parcels = response.json()["parcels"]
    assert parcels[0]["receipient"] == "Test"
    assert parcels[0]["departments"] == "Unassigned"
