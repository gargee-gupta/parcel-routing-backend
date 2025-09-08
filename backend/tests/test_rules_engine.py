import pytest
from rules_engine import categorize

@pytest.fixture
def rules():
    return [
        {"name": "Insurance", "rule": "value > 1000"},
        {"name": "Mail", "rule": "weight <= 1"},
        {"name": "Regular", "rule": "1 < weight <= 10"},
        {"name": "Heavy", "rule": "weight > 10"}
    ]

def test_insurance_rule(rules):
    parcel = {"weight": 0.5, "value": 1500}
    depts = categorize(parcel, rules)
    assert "Insurance" in depts
    assert "Mail" in depts 
    assert "Heavy" not in depts

def test_regular_rule(rules):
    parcel = {"weight": 5, "value": 100}
    depts = categorize(parcel, rules)
    assert depts == ["Regular"]

def test_heavy_rule(rules):
    parcel = {"weight": 20, "value": 50}
    depts = categorize(parcel, rules)
    assert depts == ["Heavy"]

def test_mail_rule(rules):
    parcel = {"weight": 0.1, "value": 50} 
    depts = categorize(parcel, rules)
    assert "Mail" in depts

def test_edge_cases(rules):
    assert categorize({"weight": 1, "value": 100}, rules) == ["Mail"]
    assert categorize({"weight": 10, "value": 100}, rules) == ["Regular"]
    assert categorize({"weight": 2, "value": 1000}, rules) == ["Regular"]
    assert categorize({"weight": 2, "value": 1000.01}, rules) == ["Insurance", "Regular"]