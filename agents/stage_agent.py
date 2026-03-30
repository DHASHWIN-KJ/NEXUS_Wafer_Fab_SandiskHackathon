"""
Layer 2 -- Inter-Stage AI Anomaly Detection Agent
Monitors sensor readings from a process stage and detects anomalies
using threshold checks, trend analysis, and cross-sensor correlation.
"""

import numpy as np
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional

from simulation.fab_process import ProcessStage, SensorSpec


class StageAgent:
    """
    AI agent that sits between process stages and monitors for anomalies.
    One agent instance per stage.
    """

    def __init__(self, stage: ProcessStage, window_size: int = 30):
        self.stage = stage
        self.stage_name = stage.name
        self.window_size = window_size

        # Rolling windows for each sensor
        self.windows: Dict[str, deque] = {
            name: deque(maxlen=window_size)
            for name in stage.sensors
        }

        self.reading_count: int = 0
        self.alert_history: List[Dict] = []

        # Cross-correlation rules per stage
        self._correlation_rules = self._build_correlation_rules()

    def analyze(self, readings: Dict[str, float]) -> Dict:
        """
        Analyze current sensor readings for anomalies.

        Returns dict with status, alerts, and cross-correlations.
        """
        self.reading_count += 1
        alerts = []
        status = "nominal"

        # Update rolling windows
        for name, value in readings.items():
            if name in self.windows:
                self.windows[name].append(value)

        # --- Threshold checks ---
        for name, spec in self.stage.sensors.items():
            value = readings.get(name)
            if value is None:
                continue

            severity = None
            direction = None

            if value < spec.crit_low:
                severity = "critical"
                direction = "low"
            elif value > spec.crit_high:
                severity = "critical"
                direction = "high"
            elif value < spec.warn_low:
                severity = "warning"
                direction = "low"
            elif value > spec.warn_high:
                severity = "warning"
                direction = "high"

            if severity:
                alerts.append({
                    "sensor": name,
                    "value": round(value, 4),
                    "nominal": spec.nominal,
                    "unit": spec.unit,
                    "severity": severity,
                    "direction": direction,
                    "message": (
                        f"{name} is {'below' if direction == 'low' else 'above'} "
                        f"{'critical ' if severity == 'critical' else ''}"
                        f"threshold: {value:.2f} {spec.unit} "
                        f"(nominal: {spec.nominal} {spec.unit})"
                    ),
                })

        # --- Trend analysis ---
        trend_alerts = self._check_trends()
        alerts.extend(trend_alerts)

        # --- Cross-sensor correlation ---
        correlations = self._check_correlations(readings, alerts)

        # Determine overall status
        severities = [a["severity"] for a in alerts]
        if "critical" in severities:
            status = "critical"
        elif "warning" in severities:
            status = "anomaly_detected"
        elif trend_alerts:
            status = "warning"

        result = {
            "stage": self.stage_name,
            "status": status,
            "reading_id": self.reading_count,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "alerts": alerts,
            "cross_correlations": correlations,
            "sensor_trends": {
                name: self._get_trend(name) for name in self.stage.sensors
            },
        }

        if alerts:
            self.alert_history.append({
                "reading_id": self.reading_count,
                "timestamp": result["timestamp"],
                "status": status,
                "alert_count": len(alerts),
            })
            if len(self.alert_history) > 100:
                self.alert_history = self.alert_history[-100:]

        return result

    def _check_trends(self) -> List[Dict]:
        """Detect concerning trends via linear regression on rolling windows."""
        trend_alerts = []
        for name, window in self.windows.items():
            if len(window) < 10:
                continue
            recent = list(window)[-10:]
            x = np.arange(len(recent))
            try:
                slope = np.polyfit(x, recent, 1)[0]
            except (np.linalg.LinAlgError, ValueError):
                continue

            spec = self.stage.sensors.get(name)
            if spec is None:
                continue

            nominal_range = spec.warn_high - spec.warn_low
            if nominal_range == 0:
                continue

            drift_rate = abs(slope) / nominal_range
            if drift_rate > 0.03:
                trend_alerts.append({
                    "sensor": name,
                    "severity": "warning",
                    "type": "trend",
                    "direction": "rising" if slope > 0 else "falling",
                    "message": (
                        f"{name} trending {'up' if slope > 0 else 'down'} "
                        f"(rate: {slope:.4f}/step)"
                    ),
                    "slope": round(slope, 4),
                })
        return trend_alerts

    def _get_trend(self, sensor_name: str) -> str:
        """Get simple trend label for a sensor."""
        window = self.windows.get(sensor_name)
        if window is None or len(window) < 5:
            return "stable"
        recent = list(window)[-5:]
        try:
            slope = np.polyfit(np.arange(len(recent)), recent, 1)[0]
        except (np.linalg.LinAlgError, ValueError):
            return "stable"

        spec = self.stage.sensors.get(sensor_name)
        if spec is None:
            return "stable"

        threshold = (spec.warn_high - spec.warn_low) * 0.01
        if slope > threshold:
            return "rising"
        elif slope < -threshold:
            return "falling"
        return "stable"

    def _build_correlation_rules(self) -> List[Dict]:
        """Build cross-sensor correlation rules based on stage type."""
        rules = {
            "Oxidation": [
                {
                    "sensors": ["oxygen_flow_rate", "oxide_thickness"],
                    "condition": "both_low",
                    "conclusion": "O2 supply line obstruction -- reduced flow is thinning the oxide layer",
                },
                {
                    "sensors": ["furnace_temperature", "oxide_thickness"],
                    "condition": "temp_high_thickness_varies",
                    "conclusion": "Furnace thermal runaway -- uncontrolled oxidation rate",
                },
            ],
            "Lithography": [
                {
                    "sensors": ["uv_intensity", "exposure_time"],
                    "condition": "uv_low_time_high",
                    "conclusion": "UV lamp degradation -- system compensating with longer exposure",
                },
                {
                    "sensors": ["alignment_error", "stage_vibration"],
                    "condition": "both_high",
                    "conclusion": "Stage vibration causing alignment drift -- mechanical issue",
                },
            ],
            "Etching": [
                {
                    "sensors": ["chamber_pressure", "etch_rate"],
                    "condition": "both_low",
                    "conclusion": "Chamber pressure leak causing reduced etch rate -- seal degradation",
                },
                {
                    "sensors": ["gas_flow_cl2", "etch_rate", "plasma_density"],
                    "condition": "all_low",
                    "conclusion": "Gas line contamination -- Cl2 flow restriction affecting plasma and etch",
                },
                {
                    "sensors": ["rf_power", "plasma_density"],
                    "condition": "power_high_density_varies",
                    "conclusion": "RF impedance mismatch -- power not coupling efficiently to plasma",
                },
            ],
            "Ion Implantation": [
                {
                    "sensors": ["beam_current", "implant_dose", "beam_uniformity"],
                    "condition": "all_low",
                    "conclusion": "Ion source degradation -- declining beam quality across all metrics",
                },
                {
                    "sensors": ["wafer_temperature", "beam_uniformity"],
                    "condition": "temp_high_uniformity_low",
                    "conclusion": "Cooling system failure -- overheating causing beam distortion",
                },
            ],
        }
        return rules.get(self.stage_name, [])

    def _check_correlations(
        self, readings: Dict[str, float], alerts: List[Dict]
    ) -> List[str]:
        """Check for cross-sensor correlations based on alert patterns."""
        alert_sensors = {a["sensor"]: a for a in alerts}
        correlations = []

        for rule in self._correlation_rules:
            involved = rule["sensors"]
            # Check if at least 2 of the involved sensors are in alert state
            alerted = [s for s in involved if s in alert_sensors]
            if len(alerted) >= 2:
                correlations.append(rule["conclusion"])

        return correlations

    def get_alert_summary(self) -> Dict:
        """Return stats on accumulated alerts."""
        total = len(self.alert_history)
        return {
            "total_alerts": total,
            "total_readings": self.reading_count,
            "alert_rate": round(total / max(self.reading_count, 1) * 100, 1),
        }
