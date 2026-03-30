"""
Layer 3 -- Root Cause Knowledge Base
Maps defect patterns and sensor anomaly signatures to root causes,
affected process stages, and recommended corrective actions.
"""

from typing import Dict, List


# -----------------------------------------------------------------------
# Defect Pattern Root Cause Database
# Used by both the MCP (Part 1) and the Defect Explainer (Part 2)
# -----------------------------------------------------------------------

DEFECT_ROOT_CAUSES: Dict[str, Dict] = {
    "Center": {
        "description": (
            "Defects concentrated in the central region of the wafer. "
            "The wafer center receives different process conditions due to "
            "gas flow dynamics, spin effects, and thermal distribution."
        ),
        "process_stages": ["Etching", "Oxidation"],
        "root_causes": [
            "Non-uniform gas distribution in the plasma etch chamber -- "
            "center of the showerhead delivering different flow than the edges",
            "CMP (Chemical Mechanical Planarization) rotator speed variation "
            "causing uneven polishing at the wafer center",
            "Temperature gradient in oxidation furnace -- center hotter or "
            "cooler than the periphery during thermal processing",
        ],
        "sensor_signatures": {
            "Etching": {
                "gas_flow_cl2": "deviation from nominal",
                "plasma_density": "non-uniform",
                "etch_rate": "varies from center to edge",
            },
            "Oxidation": {
                "furnace_temperature": "gradient present",
                "oxide_thickness": "thinner or thicker at center",
            },
        },
        "corrective_actions": [
            "Recalibrate gas flow controller to ensure uniform distribution",
            "Adjust CMP pad conditioning and pressure profile",
            "Check furnace heater zone calibration for thermal uniformity",
        ],
        "severity": "medium",
    },
    "Donut": {
        "description": (
            "Ring-shaped defect pattern where the center is cleaner than "
            "the surrounding annular region. Often caused by processes where "
            "radial distribution is non-uniform."
        ),
        "process_stages": ["Lithography", "Etching"],
        "root_causes": [
            "Re-deposition of dissolved photoresist solids during the develop "
            "step -- center rinsing is more effective than the edges",
            "Non-uniform deposition or etching where processing conditions "
            "vary significantly with radial distance from center",
            "Radial temperature gradient in the processing chamber causing "
            "a donut-shaped zone of different etch/deposition rates",
        ],
        "sensor_signatures": {
            "Lithography": {
                "resist_thickness": "thicker in annular ring",
                "uv_intensity": "may vary radially",
            },
            "Etching": {
                "chamber_pressure": "slight non-uniformity",
                "etch_rate": "varies radially",
            },
        },
        "corrective_actions": [
            "Adjust developer rinse timing and flow rate profile",
            "Recalibrate chamber heater zones for radial uniformity",
            "Inspect and clean showerhead for uniform gas delivery",
        ],
        "severity": "medium",
    },
    "Edge-Loc": {
        "description": (
            "Defects localized at a specific section of the wafer edge. "
            "Unlike Edge-Ring (full circumference), Edge-Loc is concentrated "
            "in one angular region, indicating a directional process issue."
        ),
        "process_stages": ["Lithography", "Ion Implantation"],
        "root_causes": [
            "Wafer handling robot arm calibration drift -- contact damage "
            "at a specific edge location during pick-and-place operations",
            "Localized contamination from FOUP (wafer carrier) contact point",
            "Uneven heating during diffusion at a specific angular position "
            "due to furnace boat placement issues",
        ],
        "sensor_signatures": {
            "Lithography": {
                "alignment_error": "offset in one direction",
                "stage_vibration": "spikes during load/unload",
            },
            "Ion Implantation": {
                "beam_uniformity": "asymmetric",
            },
        },
        "corrective_actions": [
            "Recalibrate wafer handling robot arm end-effector position",
            "Inspect and clean FOUP contact points",
            "Check furnace boat loading mechanism for angular alignment",
        ],
        "severity": "medium",
    },
    "Edge-Ring": {
        "description": (
            "Continuous ring of defects around the full circumference of "
            "the wafer edge. This is a systematic process issue affecting "
            "the entire periphery uniformly."
        ),
        "process_stages": ["Lithography", "Etching"],
        "root_causes": [
            "Edge bead removal (EBR) failure during spin coating -- "
            "excess photoresist remaining at the wafer edge",
            "Spin coater RPM instability causing non-uniform coating at edges",
            "Electrostatic chuck edge effects during plasma etching -- "
            "different clamping force at the wafer periphery",
            "Scanner leveling problems during lithography causing "
            "edge-of-field exposure issues",
        ],
        "sensor_signatures": {
            "Lithography": {
                "resist_thickness": "elevated at edge",
                "uv_intensity": "edge vs center difference",
            },
            "Etching": {
                "chamber_pressure": "edge flow pattern",
                "etch_rate": "different at wafer edge",
            },
        },
        "corrective_actions": [
            "Recalibrate edge bead removal nozzle position and solvent flow",
            "Adjust spin coater acceleration ramp profile",
            "Inspect and replace electrostatic chuck if edge wear detected",
            "Recalibrate scanner leveling and tilt correction",
        ],
        "severity": "high",
    },
    "Loc": {
        "description": (
            "Localized cluster of defects at a specific point on the wafer, "
            "not at the edge. Typically caused by point-source contamination "
            "or a single equipment component shedding particles."
        ),
        "process_stages": ["Etching", "Oxidation"],
        "root_causes": [
            "Particle shedding from equipment component (showerhead, "
            "chamber wall, or wafer chuck) onto the wafer surface",
            "Localized contamination from a defective gas delivery nozzle",
            "Residue from previous wafer processing not fully cleaned",
        ],
        "sensor_signatures": {
            "Etching": {
                "plasma_density": "localized anomaly",
                "chamber_pressure": "micro-fluctuation",
            },
            "Oxidation": {
                "chamber_humidity": "spike event",
            },
        },
        "corrective_actions": [
            "Run chamber cleaning cycle (plasma clean or wet clean)",
            "Inspect showerhead and chuck for particle sources",
            "Review maintenance log for component wear schedules",
        ],
        "severity": "low",
    },
    "Random": {
        "description": (
            "Defects scattered randomly across the wafer without a clear "
            "spatial pattern. Caused by transient, non-systematic events "
            "rather than a consistent process issue."
        ),
        "process_stages": ["Oxidation", "Lithography", "Etching", "Ion Implantation"],
        "root_causes": [
            "Cleanroom environmental disturbance -- HEPA filter degradation "
            "allowing particle counts to rise temporarily",
            "Intermittent equipment fault causing sporadic process excursions",
            "Transient vibration from adjacent equipment or facility work",
            "Human-introduced contamination during manual operations",
        ],
        "sensor_signatures": {
            "Etching": {
                "chamber_pressure": "intermittent fluctuations",
                "plasma_density": "brief instabilities",
            },
            "Lithography": {
                "stage_vibration": "transient spikes",
            },
        },
        "corrective_actions": [
            "Audit cleanroom HEPA filtration system and particle counters",
            "Run full equipment diagnostics on all process chambers",
            "Check facility systems (HVAC, vibration isolation) for anomalies",
            "Review cleanroom protocol compliance logs",
        ],
        "severity": "medium",
    },
    "Scratch": {
        "description": (
            "Linear or curvilinear marks on the wafer surface caused by "
            "physical contact with a foreign object or contaminated surface. "
            "Scratches break circuit traces and cause immediate yield loss."
        ),
        "process_stages": ["Lithography", "Ion Implantation"],
        "root_causes": [
            "Contaminated wafer handling robot arm -- particles on the "
            "end-effector or vacuum pad scratching the wafer during transfer",
            "Worn or damaged FOUP (carrier) cassette rails that the wafer "
            "slides against during loading/unloading",
            "Manual handling error during maintenance or inspection",
            "CMP pad surface defect dragging across the wafer",
        ],
        "sensor_signatures": {
            "Lithography": {
                "stage_vibration": "irregular contact signature",
                "alignment_error": "shift detected during load",
            },
        },
        "corrective_actions": [
            "Inspect and clean robot arm end-effectors and vacuum pads",
            "Replace worn FOUP cassette components",
            "Audit wafer transport path for any contact points",
            "Review CMP pad conditioning and replacement schedule",
        ],
        "severity": "high",
    },
    "Near-full": {
        "description": (
            "Defects covering nearly the entire wafer surface. This is the "
            "most severe pattern, indicating a catastrophic or widespread "
            "process failure affecting the whole wafer."
        ),
        "process_stages": ["Oxidation", "Etching", "Ion Implantation"],
        "root_causes": [
            "Major equipment malfunction -- complete process parameter "
            "excursion (e.g., chamber lost vacuum, heater failure)",
            "Bulk contamination event -- wrong chemical or gas mixture "
            "delivered to the process chamber",
            "Complete cooling system failure causing thermal damage",
            "Photomask defect in lithography exposing the entire wafer "
            "to incorrect pattern",
        ],
        "sensor_signatures": {
            "Etching": {
                "chamber_pressure": "far out of range",
                "rf_power": "anomalous",
                "gas_flow_cl2": "incorrect",
            },
            "Oxidation": {
                "furnace_temperature": "extreme deviation",
                "oxygen_flow_rate": "incorrect",
            },
            "Ion Implantation": {
                "beam_current": "anomalous",
                "acceleration_voltage": "out of range",
            },
        },
        "corrective_actions": [
            "STOP LINE IMMEDIATELY -- do not process additional wafers",
            "Full equipment inspection and root cause investigation required",
            "Verify all gas and chemical supply lines for correct connections",
            "Human intervention mandatory before resuming production",
        ],
        "severity": "critical",
    },
}


# -----------------------------------------------------------------------
# Sensor-to-Root-Cause Mapping (used by MCP for real-time diagnosis)
# -----------------------------------------------------------------------

SENSOR_FAULT_MAP: Dict[str, List[Dict]] = {
    "Oxidation": [
        {
            "pattern": {"furnace_temperature": "high", "oxide_thickness": "high"},
            "root_cause": "Furnace thermal runaway -- heater controller malfunction",
            "likely_defects": ["Center", "Donut"],
            "action": {"furnace_temperature": 1050.0},
        },
        {
            "pattern": {"oxygen_flow_rate": "low", "oxide_thickness": "low"},
            "root_cause": "O2 supply line obstruction reducing oxidation rate",
            "likely_defects": ["Center", "Random"],
            "action": {"oxygen_flow_rate": 500.0},
        },
        {
            "pattern": {"chamber_humidity": "high"},
            "root_cause": "Moisture contamination in furnace chamber",
            "likely_defects": ["Random", "Loc"],
            "action": {"chamber_humidity": 2.0},
        },
    ],
    "Lithography": [
        {
            "pattern": {"uv_intensity": "low", "exposure_time": "high"},
            "root_cause": "UV lamp degradation -- reduced output being compensated by longer exposure",
            "likely_defects": ["Edge-Ring", "Donut"],
            "action": {"uv_intensity": 120.0, "exposure_time": 50.0},
        },
        {
            "pattern": {"alignment_error": "high", "stage_vibration": "high"},
            "root_cause": "Stage vibration causing alignment drift -- mechanical fault",
            "likely_defects": ["Edge-Loc", "Scratch"],
            "action": {"alignment_error": 0.0, "stage_vibration": 0.1},
        },
        {
            "pattern": {"resist_thickness": "high"},
            "root_cause": "Spin coater RPM instability -- uneven resist distribution",
            "likely_defects": ["Edge-Ring", "Donut"],
            "action": {"resist_thickness": 500.0},
        },
    ],
    "Etching": [
        {
            "pattern": {"chamber_pressure": "low", "etch_rate": "low"},
            "root_cause": "Chamber seal degradation causing pressure leak and reduced etch rate",
            "likely_defects": ["Center", "Random"],
            "action": {"chamber_pressure": 100.0, "etch_rate": 200.0},
        },
        {
            "pattern": {"gas_flow_cl2": "low", "etch_rate": "low", "plasma_density": "low"},
            "root_cause": "Cl2 gas line contamination restricting flow -- affects plasma and etch",
            "likely_defects": ["Center", "Donut"],
            "action": {"gas_flow_cl2": 50.0, "etch_rate": 200.0, "plasma_density": 1.0},
        },
        {
            "pattern": {"rf_power": "high", "plasma_density": "high"},
            "root_cause": "RF generator calibration drift -- excessive power delivery",
            "likely_defects": ["Random", "Near-full"],
            "action": {"rf_power": 300.0, "plasma_density": 1.0},
        },
    ],
    "Ion Implantation": [
        {
            "pattern": {"beam_current": "low", "implant_dose": "low", "beam_uniformity": "low"},
            "root_cause": "Ion source degradation -- declining beam quality across all metrics",
            "likely_defects": ["Center", "Near-full"],
            "action": {"beam_current": 500.0, "implant_dose": 1.0, "beam_uniformity": 98.0},
        },
        {
            "pattern": {"wafer_temperature": "high", "beam_uniformity": "low"},
            "root_cause": "Cooling system failure causing wafer overheating and beam distortion",
            "likely_defects": ["Edge-Loc", "Random"],
            "action": {"wafer_temperature": 25.0, "beam_uniformity": 98.0},
        },
        {
            "pattern": {"acceleration_voltage": "high"},
            "root_cause": "High-voltage power supply ripple -- voltage regulation fault",
            "likely_defects": ["Random", "Near-full"],
            "action": {"acceleration_voltage": 100.0},
        },
    ],
}


def get_root_cause_for_defect(defect_class: str) -> Dict:
    """Look up root cause info for a detected defect pattern."""
    return DEFECT_ROOT_CAUSES.get(defect_class, {
        "description": "Unknown defect pattern",
        "process_stages": [],
        "root_causes": ["No root cause information available"],
        "corrective_actions": ["Manual inspection recommended"],
        "severity": "unknown",
    })


def match_sensor_pattern(
    stage_name: str,
    alerts: List[Dict],
) -> List[Dict]:
    """
    Match current sensor alerts against known fault patterns.
    Returns list of matched root causes with confidence.
    """
    if stage_name not in SENSOR_FAULT_MAP:
        return []

    # Build a set of which sensors are high/low
    alert_directions = {}
    for alert in alerts:
        sensor = alert.get("sensor")
        direction = alert.get("direction")
        if sensor and direction:
            alert_directions[sensor] = direction

    matches = []
    for rule in SENSOR_FAULT_MAP[stage_name]:
        pattern = rule["pattern"]
        matched_count = 0
        for sensor, expected_dir in pattern.items():
            actual_dir = alert_directions.get(sensor)
            if actual_dir == expected_dir:
                matched_count += 1
            elif actual_dir is not None:
                # Sensor is alerted but in different direction -- partial match
                matched_count += 0.3

        if matched_count >= 1:
            confidence = matched_count / len(pattern)
            matches.append({
                "root_cause": rule["root_cause"],
                "likely_defects": rule["likely_defects"],
                "corrective_action": rule["action"],
                "confidence": round(min(confidence, 1.0), 2),
                "pattern_match": f"{matched_count}/{len(pattern)} sensors matched",
            })

    # Sort by confidence descending
    matches.sort(key=lambda x: x["confidence"], reverse=True)
    return matches
