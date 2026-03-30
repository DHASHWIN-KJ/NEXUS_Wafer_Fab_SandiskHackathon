"""
Part 2 -- Defect Root Cause Explainer
Takes a classified defect type and produces a structured explanation
of root causes, affected processes, and recommended actions.
"""

from typing import Dict, List
from mcp.root_cause_db import DEFECT_ROOT_CAUSES, get_root_cause_for_defect


def explain_defect(defect_class: str, confidence: float = 0.0) -> Dict:
    """
    Generate a structured explanation for a detected wafer defect.

    Args:
        defect_class: One of the 8 defect class names
        confidence: Classification confidence (0-1)

    Returns:
        Dict with description, root causes, process stages,
        corrective actions, and severity assessment.
    """
    info = get_root_cause_for_defect(defect_class)

    # Build severity assessment based on defect type and confidence
    severity = info.get("severity", "unknown")
    if confidence >= 0.95:
        confidence_note = "Very high confidence -- classification is reliable."
    elif confidence >= 0.80:
        confidence_note = "High confidence -- likely correct classification."
    elif confidence >= 0.60:
        confidence_note = (
            "Moderate confidence -- consider secondary verification."
        )
    else:
        confidence_note = (
            "Low confidence -- manual inspection strongly recommended."
        )

    # Build impact assessment
    impact = _assess_impact(defect_class, severity)

    return {
        "defect_class": defect_class,
        "confidence": confidence,
        "confidence_note": confidence_note,
        "description": info.get("description", ""),
        "severity": severity,
        "process_stages": info.get("process_stages", []),
        "root_causes": info.get("root_causes", []),
        "sensor_signatures": info.get("sensor_signatures", {}),
        "corrective_actions": info.get("corrective_actions", []),
        "impact": impact,
    }


def _assess_impact(defect_class: str, severity: str) -> Dict:
    """Assess the financial and production impact of a defect."""
    impact_data = {
        "Center": {
            "yield_impact": "10-30% of die in center region affected",
            "estimated_cost": "$5,000 - $15,000 per wafer lot",
            "urgency": "Medium -- can continue with monitoring",
            "wafer_salvageable": True,
        },
        "Donut": {
            "yield_impact": "15-40% of die in annular region affected",
            "estimated_cost": "$8,000 - $20,000 per wafer lot",
            "urgency": "Medium -- process adjustment needed",
            "wafer_salvageable": True,
        },
        "Edge-Loc": {
            "yield_impact": "5-15% of die at affected edge section",
            "estimated_cost": "$3,000 - $8,000 per wafer lot",
            "urgency": "Medium -- check handling equipment",
            "wafer_salvageable": True,
        },
        "Edge-Ring": {
            "yield_impact": "15-25% of die around full edge",
            "estimated_cost": "$8,000 - $18,000 per wafer lot",
            "urgency": "High -- systematic process issue",
            "wafer_salvageable": True,
        },
        "Loc": {
            "yield_impact": "2-8% of die at contamination point",
            "estimated_cost": "$1,500 - $5,000 per wafer lot",
            "urgency": "Low -- localized, run chamber clean",
            "wafer_salvageable": True,
        },
        "Random": {
            "yield_impact": "Variable, typically 5-20% scattered",
            "estimated_cost": "$3,000 - $12,000 per wafer lot",
            "urgency": "Medium -- investigate environment",
            "wafer_salvageable": True,
        },
        "Scratch": {
            "yield_impact": "10-40% along scratch path",
            "estimated_cost": "$5,000 - $22,000 per wafer lot",
            "urgency": "High -- immediate handling audit needed",
            "wafer_salvageable": False,
        },
        "Near-full": {
            "yield_impact": "70-100% of die affected",
            "estimated_cost": "$25,000 - $50,000 per wafer lot",
            "urgency": "CRITICAL -- STOP LINE, full investigation",
            "wafer_salvageable": False,
        },
    }

    return impact_data.get(defect_class, {
        "yield_impact": "Unknown",
        "estimated_cost": "Unknown",
        "urgency": "Manual assessment required",
        "wafer_salvageable": None,
    })


def format_explanation_text(explanation: Dict) -> str:
    """
    Format the explanation dict into readable text for the UI.
    """
    lines = []
    lines.append(f"DEFECT: {explanation['defect_class']}")
    lines.append(f"Confidence: {explanation['confidence']:.1%}")
    lines.append(f"Severity: {explanation['severity'].upper()}")
    lines.append(f"Note: {explanation['confidence_note']}")
    lines.append("")

    lines.append("DESCRIPTION:")
    lines.append(explanation.get("description", "N/A"))
    lines.append("")

    lines.append("LIKELY ROOT CAUSES:")
    for i, cause in enumerate(explanation.get("root_causes", []), 1):
        lines.append(f"  {i}. {cause}")
    lines.append("")

    lines.append("AFFECTED PROCESS STAGES:")
    for stage in explanation.get("process_stages", []):
        lines.append(f"  - {stage}")
    lines.append("")

    lines.append("RECOMMENDED ACTIONS:")
    for i, action in enumerate(explanation.get("corrective_actions", []), 1):
        lines.append(f"  {i}. {action}")
    lines.append("")

    impact = explanation.get("impact", {})
    lines.append("IMPACT ASSESSMENT:")
    lines.append(f"  Yield Impact: {impact.get('yield_impact', 'N/A')}")
    lines.append(f"  Estimated Cost: {impact.get('estimated_cost', 'N/A')}")
    lines.append(f"  Urgency: {impact.get('urgency', 'N/A')}")
    salvage = impact.get("wafer_salvageable")
    if salvage is True:
        lines.append("  Wafer Salvageable: Yes (with rework)")
    elif salvage is False:
        lines.append("  Wafer Salvageable: No (scrap)")
    else:
        lines.append("  Wafer Salvageable: Unknown")

    return "\n".join(lines)
