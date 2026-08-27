"""
PRAVIX Test Suite — Triage Engine Threshold Boundary Tests

Tests exact boundary values right at cutoff limits to ensure deterministic, auditable triage logic:
- SpO2:
  - < 90  => RED
  - < 94  => YELLOW (when 90 <= SpO2 < 94)
  - >= 94 => GREEN (if normal)
- Temperature:
  - > 40.0 => RED (40.1 => RED, 40.0 => YELLOW/GREEN)
  - > 38.0 => YELLOW (38.1 => YELLOW, 38.0 => GREEN)
- BP Systolic:
  - > 180  => RED (181 => RED, 180 => YELLOW/GREEN)
  - > 140  => YELLOW (141 => YELLOW, 140 => GREEN)
"""

import pytest
from backend.app.services.triage_engine import assess_triage
from backend.app.models.enums import RiskLevel


def test_spo2_boundary_red():
    # SpO2 = 89 (below 90 limit => RED)
    vitals = {"spo2": 89, "temperature": 37.0, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.RED
    assert "Severe Hypoxia (SpO2 < 90%)" in trace["fired_rules"]


def test_spo2_boundary_yellow():
    # SpO2 = 90 (not RED, but below 94 limit => YELLOW)
    vitals = {"spo2": 90, "temperature": 37.0, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.YELLOW
    assert "Mild Hypoxia (SpO2 < 94%)" in trace["fired_rules"]


def test_spo2_boundary_green():
    # SpO2 = 94 (at/above 94 limit => GREEN)
    vitals = {"spo2": 94, "temperature": 37.0, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.GREEN


def test_temperature_boundary_red():
    # Temperature = 40.1 (above 40.0 => RED)
    vitals = {"spo2": 98, "temperature": 40.1, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.RED
    assert "Hyperpyrexia (Temp > 40°C)" in trace["fired_rules"]


def test_temperature_boundary_40_is_yellow():
    # Temperature = 40.0 (not > 40.0, so not RED, but > 38.5 => YELLOW)
    vitals = {"spo2": 98, "temperature": 40.0, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.YELLOW
    assert "Fever (Temp > 38.5°C)" in trace["fired_rules"]


def test_temperature_boundary_38_is_green():
    # Temperature = 38.0 (at limit, not > 38.5 => GREEN)
    vitals = {"spo2": 98, "temperature": 38.0, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.GREEN


def test_temperature_boundary_38_6_is_yellow():
    # Temperature = 38.6 (> 38.5 => YELLOW)
    vitals = {"spo2": 98, "temperature": 38.6, "pulse": 75, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.YELLOW


def test_bp_systolic_boundary_red():
    # Systolic = 181 (> 180 => RED)
    vitals = {"spo2": 98, "temperature": 37.0, "pulse": 75, "bp_systolic": 181, "bp_diastolic": 100}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.RED


def test_bp_systolic_boundary_180_is_yellow():
    # Systolic = 180 (not > 180 => NOT RED, but > 140 => YELLOW)
    vitals = {"spo2": 98, "temperature": 37.0, "pulse": 75, "bp_systolic": 180, "bp_diastolic": 90}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.YELLOW


def test_bp_systolic_boundary_140_is_green():
    # Systolic = 140 (not > 140 => GREEN)
    vitals = {"spo2": 98, "temperature": 37.0, "pulse": 75, "bp_systolic": 140, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.GREEN


def test_red_precedence_over_yellow():
    # Both RED condition (SpO2=88) and YELLOW condition (temperature=38.6) present
    # RED must fire first and dominate
    vitals = {"spo2": 88, "temperature": 38.6, "pulse": 80, "bp_systolic": 120, "bp_diastolic": 80}
    symptoms = {}
    risk, trace = assess_triage(vitals, symptoms)
    assert risk == RiskLevel.RED
    assert "Severe Hypoxia (SpO2 < 90%)" in trace["fired_rules"]
