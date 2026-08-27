"""
PRAVIX — Clinical Rule-Based Triage Engine

Deterministic, auditable clinical triage engine (GREEN / YELLOW / RED).
Rules and thresholds are stored in a configurable data structure for clinical review and auditing.

Rule Priority:
  1. RED (Emergency / Urgent Intervention Required)
  2. YELLOW (Moderate Risk / Prompt Clinical Review Required)
  3. GREEN (Low Risk / Routine Monitoring)
"""

from typing import Dict, Any, List, Tuple, Optional
from backend.app.models.enums import RiskLevel


# --- Configurable Clinical Triage Thresholds ---
TRIAGE_RULES = {
    "red": [
        {"metric": "spo2", "op": "<", "value": 90, "reason": "Severe Hypoxia (SpO2 < 90%)"},
        {"metric": "temperature", "op": ">", "value": 40.0, "reason": "Hyperpyrexia (Temp > 40°C)"},
        {"metric": "pulse", "op": ">", "value": 140, "reason": "Severe Tachycardia (Pulse > 140 bpm)"},
        {"metric": "pulse", "op": "<", "value": 40, "reason": "Severe Bradycardia (Pulse < 40 bpm)"},
        {"metric": "bp_systolic", "op": ">", "value": 180, "reason": "Hypertensive Crisis (Systolic BP > 180 mmHg)"},
        {"metric": "bp_diastolic", "op": ">", "value": 120, "reason": "Hypertensive Crisis (Diastolic BP > 120 mmHg)"},
        {"symptom": "chest_pain", "reason": "Chest Pain (Possible Cardiac Event)"},
        {"symptom": "shortness_of_breath", "reason": "Severe Respiratory Distress"},
    ],
    "yellow": [
        {"metric": "spo2", "op": "<", "value": 94, "reason": "Mild Hypoxia (SpO2 < 94%)"},
        {"metric": "temperature", "op": ">", "value": 38.5, "reason": "Fever (Temp > 38.5°C)"},
        {"metric": "pulse", "op": ">", "value": 100, "reason": "Tachycardia (Pulse > 100 bpm)"},
        {"metric": "pulse", "op": "<", "value": 50, "reason": "Bradycardia (Pulse < 50 bpm)"},
        {"metric": "bp_systolic", "op": ">", "value": 140, "reason": "Elevated Blood Pressure (Systolic BP > 140 mmHg)"},
        {"metric": "bp_diastolic", "op": ">", "value": 90, "reason": "Elevated Blood Pressure (Diastolic BP > 90 mmHg)"},
        {"symptom": "vomiting", "reason": "Persistent Vomiting"},
        {"duration_gt": 5, "reason": "Prolonged Symptom Duration (> 5 days)"},
    ],
    "default": RiskLevel.GREEN,
}


def evaluate_metric_rule(rule: Dict[str, Any], vitals: Dict[str, Any]) -> bool:
    """Evaluate a single numerical vitals rule."""
    metric = rule["metric"]
    if metric not in vitals or vitals[metric] is None:
        return False

    val = vitals[metric]
    target = rule["value"]
    op = rule["op"]

    if op == "<":
        return val < target
    elif op == ">":
        return val > target
    elif op == "<=":
        return val <= target
    elif op == ">=":
        return val >= target
    elif op == "==":
        return val == target
    return False


def evaluate_symptom_rule(rule: Dict[str, Any], symptoms_data: Dict[str, Any]) -> bool:
    """Evaluate a single symptom or duration rule."""
    if "symptom" in rule:
        target_symptom = rule["symptom"]
        extracted = symptoms_data.get("extracted_symptoms", [])
        if isinstance(extracted, list):
            for s in extracted:
                if isinstance(s, dict) and s.get("symptom") == target_symptom:
                    return True
                elif isinstance(s, str) and s == target_symptom:
                    return True

        red_flags = symptoms_data.get("red_flags", [])
        if target_symptom in red_flags:
            return True

    if "duration_gt" in rule:
        duration = symptoms_data.get("duration_days", 0) or 0
        if duration > rule["duration_gt"]:
            return True

    return False


def assess_triage(
    vitals: Optional[Dict[str, Any]] = None,
    symptoms: Optional[Dict[str, Any]] = None,
    history: Optional[Dict[str, Any]] = None,
) -> Tuple[RiskLevel, Dict[str, Any]]:
    """
    Evaluates clinical triage rules in priority order (RED first, then YELLOW, else GREEN).

    Returns:
      (RiskLevel, rule_trace_dict)
    """
    vitals_data = vitals or {}
    symptoms_data = symptoms or {}

    fired_red_rules = []
    fired_yellow_rules = []

    # 1. Evaluate RED Rules
    for rule in TRIAGE_RULES["red"]:
        if "metric" in rule:
            if evaluate_metric_rule(rule, vitals_data):
                fired_red_rules.append(rule["reason"])
        elif "symptom" in rule:
            if evaluate_symptom_rule(rule, symptoms_data):
                fired_red_rules.append(rule["reason"])

    if fired_red_rules:
        risk_level = RiskLevel.RED
        rule_trace = {
            "risk_level": risk_level.value,
            "primary_reason": fired_red_rules[0],
            "fired_rules": fired_red_rules,
            "evaluated_vitals": vitals_data,
            "evaluated_symptoms": symptoms_data,
        }
        return risk_level, rule_trace

    # 2. Evaluate YELLOW Rules
    for rule in TRIAGE_RULES["yellow"]:
        if "metric" in rule:
            if evaluate_metric_rule(rule, vitals_data):
                fired_yellow_rules.append(rule["reason"])
        elif "symptom" in rule or "duration_gt" in rule:
            if evaluate_symptom_rule(rule, symptoms_data):
                fired_yellow_rules.append(rule["reason"])

    if fired_yellow_rules:
        risk_level = RiskLevel.YELLOW
        rule_trace = {
            "risk_level": risk_level.value,
            "primary_reason": fired_yellow_rules[0],
            "fired_rules": fired_yellow_rules,
            "evaluated_vitals": vitals_data,
            "evaluated_symptoms": symptoms_data,
        }
        return risk_level, rule_trace

    # 3. Default to GREEN
    risk_level = RiskLevel.GREEN
    rule_trace = {
        "risk_level": risk_level.value,
        "primary_reason": "All vitals and symptoms within normal baseline parameters.",
        "fired_rules": [],
        "evaluated_vitals": vitals_data,
        "evaluated_symptoms": symptoms_data,
    }
    return risk_level, rule_trace
