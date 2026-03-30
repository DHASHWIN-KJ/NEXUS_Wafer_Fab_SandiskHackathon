"""
Layer 1 -- Fabrication Process Stage Simulators
Each class simulates one step of the wafer fabrication pipeline
with realistic sensor parameters, noise, and fault injection.
"""

import random
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from datetime import datetime


@dataclass
class SensorSpec:
    """Definition of a single sensor."""
    name: str
    unit: str
    nominal: float
    warn_low: float
    warn_high: float
    crit_low: float
    crit_high: float


@dataclass
class FaultProfile:
    """Definition of a fault that can be injected into a process stage."""
    name: str
    description: str
    affected_sensors: Dict[str, float]  # sensor_name -> drift_rate per step


@dataclass
class StageSnapshot:
    """Immutable snapshot of a process stage at one point in time."""
    stage_name: str
    timestamp: str
    cycle: int
    readings: Dict[str, float]
    fault_active: bool
    fault_name: Optional[str]
    health: float


class ProcessStage:
    """
    Base class for a fabrication process stage.
    Handles sensor simulation, noise, drift, and fault injection.
    """

    def __init__(self, name: str, sensors: List[SensorSpec], faults: List[FaultProfile]):
        self.name = name
        self.sensors = {s.name: s for s in sensors}
        self.faults = {f.name: f for f in faults}

        # Current sensor values -- start at nominal
        self.values: Dict[str, float] = {s.name: s.nominal for s in sensors}

        self.cycle: int = 0
        self.fault_active: bool = False
        self.fault_name: Optional[str] = None
        self._noise_phase: float = random.uniform(0, 2 * math.pi)
        self.history: List[StageSnapshot] = []
        self.command_log: List[Dict] = []

    def step(self) -> StageSnapshot:
        """Advance the simulation by one tick."""
        self.cycle += 1
        self._apply_noise()
        self._apply_drift()
        self._natural_recovery()
        self._clamp_values()

        snapshot = StageSnapshot(
            stage_name=self.name,
            timestamp=datetime.now().strftime("%H:%M:%S.%f")[:-3],
            cycle=self.cycle,
            readings={k: round(v, 4) for k, v in self.values.items()},
            fault_active=self.fault_active,
            fault_name=self.fault_name,
            health=self.compute_health(),
        )
        self.history.append(snapshot)
        if len(self.history) > 500:
            self.history = self.history[-500:]
        return snapshot

    def _apply_noise(self) -> None:
        """Gaussian + sinusoidal sensor noise."""
        t = self.cycle * 0.1 + self._noise_phase
        for name, spec in self.sensors.items():
            range_size = spec.crit_high - spec.crit_low
            noise_scale = range_size * 0.005
            noise = random.gauss(0, noise_scale) + noise_scale * 0.3 * math.sin(t + hash(name) % 10)
            self.values[name] += noise

    def _apply_drift(self) -> None:
        """Apply fault drift if a fault is active."""
        if not self.fault_active or self.fault_name is None:
            return
        profile = self.faults.get(self.fault_name)
        if profile is None:
            return
        for sensor_name, rate in profile.affected_sensors.items():
            if sensor_name in self.values:
                jitter = rate * random.uniform(0.7, 1.3)
                self.values[sensor_name] += jitter

    def _natural_recovery(self) -> None:
        """Subtle drift back toward nominal when no fault is active."""
        if self.fault_active:
            return
        for name, spec in self.sensors.items():
            delta = spec.nominal - self.values[name]
            self.values[name] += delta * 0.03

    def _clamp_values(self) -> None:
        """Clamp sensors to physically plausible bounds."""
        for name, spec in self.sensors.items():
            absolute_min = spec.crit_low - (spec.crit_high - spec.crit_low) * 0.5
            absolute_max = spec.crit_high + (spec.crit_high - spec.crit_low) * 0.5
            self.values[name] = max(absolute_min, min(absolute_max, self.values[name]))

    def inject_fault(self, fault_name: Optional[str] = None) -> str:
        """Activate a fault. If no name given, pick randomly."""
        if fault_name is None:
            fault_name = random.choice(list(self.faults.keys()))
        if fault_name not in self.faults:
            return f"Unknown fault: {fault_name}"
        self.fault_active = True
        self.fault_name = fault_name
        desc = self.faults[fault_name].description
        return f"[{self.name}] FAULT INJECTED: {fault_name} -- {desc}"

    def clear_fault(self) -> str:
        """Deactivate the current fault."""
        old = self.fault_name
        self.fault_active = False
        self.fault_name = None
        return f"[{self.name}] Fault '{old}' cleared."

    def receive_correction(self, param: str, value: float) -> Dict:
        """Accept a corrective command from the MCP."""
        if param not in self.values:
            return {"success": False, "error": f"Unknown sensor: {param}"}
        old = self.values[param]
        self.values[param] = value
        record = {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "stage": self.name,
            "param": param,
            "old": round(old, 4),
            "new": round(value, 4),
            "cycle": self.cycle,
        }
        self.command_log.append(record)
        if len(self.command_log) > 100:
            self.command_log = self.command_log[-100:]
        return {"success": True, **record}

    def compute_health(self) -> float:
        """Health score 0-100 based on deviation from nominal."""
        score = 100.0
        n = len(self.sensors)
        if n == 0:
            return score
        for name, spec in self.sensors.items():
            val = self.values[name]
            half_range = (spec.crit_high - spec.crit_low) / 2.0
            if half_range == 0:
                continue
            deviation = abs(val - spec.nominal) / half_range
            penalty = min(deviation * (100.0 / n), 100.0 / n)
            score -= penalty
        return max(0.0, round(score, 1))

    def get_readings(self) -> Dict[str, float]:
        """Return current sensor values."""
        return {k: round(v, 4) for k, v in self.values.items()}

    def get_sensor_specs(self) -> Dict[str, SensorSpec]:
        """Return sensor specifications."""
        return dict(self.sensors)


# ---------------------------------------------------------------------------
# Concrete Process Stages
# ---------------------------------------------------------------------------

def create_oxidation_stage() -> ProcessStage:
    """Stage 1: Thermal Oxidation -- grows SiO2 layer on wafer."""
    sensors = [
        SensorSpec("furnace_temperature", "C", 1050.0, 1020.0, 1080.0, 1000.0, 1100.0),
        SensorSpec("oxygen_flow_rate", "sccm", 500.0, 450.0, 550.0, 400.0, 600.0),
        SensorSpec("oxide_thickness", "nm", 100.0, 90.0, 110.0, 80.0, 120.0),
        SensorSpec("chamber_humidity", "%", 2.0, 0.0, 5.0, 0.0, 8.0),
    ]
    faults = [
        FaultProfile(
            "temperature_oscillation",
            "Furnace heater controller malfunction causing temperature swings",
            {"furnace_temperature": 8.5, "oxide_thickness": -1.5},
        ),
        FaultProfile(
            "o2_flow_blockage",
            "Partial obstruction in oxygen supply line reducing flow",
            {"oxygen_flow_rate": -10.0, "oxide_thickness": -2.0},
        ),
        FaultProfile(
            "humidity_contamination",
            "Moisture ingress into furnace chamber",
            {"chamber_humidity": 1.2, "oxide_thickness": 0.8},
        ),
    ]
    return ProcessStage("Oxidation", sensors, faults)


def create_lithography_stage() -> ProcessStage:
    """Stage 2: Lithography -- UV patterning through photomask."""
    sensors = [
        SensorSpec("uv_intensity", "mW/cm2", 120.0, 110.0, 130.0, 100.0, 140.0),
        SensorSpec("resist_thickness", "nm", 500.0, 470.0, 530.0, 440.0, 560.0),
        SensorSpec("alignment_error", "um", 0.0, -0.3, 0.3, -0.8, 0.8),
        SensorSpec("stage_vibration", "um", 0.1, 0.0, 0.3, 0.0, 0.5),
        SensorSpec("exposure_time", "ms", 50.0, 45.0, 55.0, 40.0, 60.0),
    ]
    faults = [
        FaultProfile(
            "uv_lamp_degradation",
            "UV lamp aging causes reduced and unstable intensity",
            {"uv_intensity": -4.0, "exposure_time": 1.5},
        ),
        FaultProfile(
            "resist_spin_defect",
            "Spin coater RPM instability causing uneven resist coating",
            {"resist_thickness": 6.5},
        ),
        FaultProfile(
            "stage_misalignment",
            "Stepper motor drift causing alignment errors",
            {"alignment_error": 0.15, "stage_vibration": 0.04},
        ),
        FaultProfile(
            "vibration_spike",
            "External vibration source affecting stage stability",
            {"stage_vibration": 0.08, "alignment_error": 0.06},
        ),
    ]
    return ProcessStage("Lithography", sensors, faults)


def create_etching_stage() -> ProcessStage:
    """Stage 3: Plasma Etching -- removes material to create patterns."""
    sensors = [
        SensorSpec("chamber_pressure", "mTorr", 100.0, 90.0, 110.0, 80.0, 120.0),
        SensorSpec("rf_power", "W", 300.0, 270.0, 330.0, 240.0, 360.0),
        SensorSpec("gas_flow_cl2", "sccm", 50.0, 40.0, 60.0, 30.0, 70.0),
        SensorSpec("etch_rate", "nm/min", 200.0, 180.0, 220.0, 160.0, 240.0),
        SensorSpec("plasma_density", "a.u.", 1.0, 0.85, 1.15, 0.7, 1.3),
    ]
    faults = [
        FaultProfile(
            "pressure_leak",
            "Chamber seal degradation causing slow pressure loss",
            {"chamber_pressure": -3.5, "etch_rate": -2.0},
        ),
        FaultProfile(
            "rf_power_drift",
            "RF generator calibration drift affecting plasma",
            {"rf_power": 6.0, "plasma_density": 0.03},
        ),
        FaultProfile(
            "gas_contamination",
            "Cl2 gas line contamination reducing flow and etch quality",
            {"gas_flow_cl2": -3.0, "etch_rate": -4.5, "plasma_density": -0.02},
        ),
        FaultProfile(
            "plasma_instability",
            "Plasma flickering due to impedance mismatch",
            {"plasma_density": -0.06, "etch_rate": -3.0},
        ),
    ]
    return ProcessStage("Etching", sensors, faults)


def create_implantation_stage() -> ProcessStage:
    """Stage 4: Ion Implantation -- doping the wafer with impurities."""
    sensors = [
        SensorSpec("beam_current", "uA", 500.0, 450.0, 550.0, 400.0, 600.0),
        SensorSpec("acceleration_voltage", "keV", 100.0, 90.0, 110.0, 80.0, 120.0),
        SensorSpec("implant_dose", "ions/cm2 x1e15", 1.0, 0.8, 1.2, 0.6, 1.4),
        SensorSpec("wafer_temperature", "C", 25.0, 20.0, 35.0, 15.0, 50.0),
        SensorSpec("beam_uniformity", "%", 98.0, 95.0, 100.0, 90.0, 100.0),
    ]
    faults = [
        FaultProfile(
            "beam_current_drift",
            "Ion source degradation causing beam current fluctuations",
            {"beam_current": -8.0, "implant_dose": -0.03, "beam_uniformity": -0.45},
        ),
        FaultProfile(
            "voltage_instability",
            "High-voltage power supply ripple",
            {"acceleration_voltage": 3.5, "beam_uniformity": -0.35},
        ),
        FaultProfile(
            "dose_nonuniformity",
            "Beam scanning asymmetry causing uneven implantation",
            {"implant_dose": 0.04, "beam_uniformity": -0.65},
        ),
        FaultProfile(
            "wafer_overheating",
            "Cooling system malfunction during implantation",
            {"wafer_temperature": 2.5, "beam_uniformity": -0.3},
        ),
    ]
    return ProcessStage("Ion Implantation", sensors, faults)


# Factory function
STAGE_FACTORIES = {
    "Oxidation": create_oxidation_stage,
    "Lithography": create_lithography_stage,
    "Etching": create_etching_stage,
    "Ion Implantation": create_implantation_stage,
}

STAGE_ORDER = ["Oxidation", "Lithography", "Etching", "Ion Implantation"]
