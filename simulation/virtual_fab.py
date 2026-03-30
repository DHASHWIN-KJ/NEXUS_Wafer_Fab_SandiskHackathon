"""
Layer 1 -- Virtual Fab Pipeline Orchestrator
Manages the full wafer fabrication pipeline: runs all stages in sequence,
tracks overall health, and coordinates fault injection / correction.
"""

from typing import Dict, List, Optional
from datetime import datetime

from simulation.fab_process import (
    ProcessStage,
    StageSnapshot,
    STAGE_FACTORIES,
    STAGE_ORDER,
)


class VirtualFab:
    """
    Orchestrates the 4-stage fabrication pipeline.
    Each call to step() advances all stages by one tick.
    """

    def __init__(self):
        self.stages: Dict[str, ProcessStage] = {}
        for name in STAGE_ORDER:
            self.stages[name] = STAGE_FACTORIES[name]()

        self.cycle: int = 0
        self.wafers_processed: int = 0
        self.event_log: List[Dict] = []

    @property
    def stage_order(self) -> List[str]:
        return list(STAGE_ORDER)

    def step(self) -> Dict[str, StageSnapshot]:
        """Advance all stages by one tick. Returns snapshots keyed by stage name."""
        self.cycle += 1
        snapshots = {}
        for name in STAGE_ORDER:
            snapshots[name] = self.stages[name].step()

        # Count a wafer as processed every 10 cycles
        if self.cycle % 10 == 0:
            self.wafers_processed += 1

        return snapshots

    def inject_fault(self, stage_name: str, fault_name: Optional[str] = None) -> str:
        """Inject a fault into a specific stage."""
        stage = self.stages.get(stage_name)
        if stage is None:
            return f"Unknown stage: {stage_name}"
        msg = stage.inject_fault(fault_name)
        self._log_event("FAULT_INJECTED", stage_name, msg)
        return msg

    def clear_fault(self, stage_name: str) -> str:
        """Clear fault in a specific stage."""
        stage = self.stages.get(stage_name)
        if stage is None:
            return f"Unknown stage: {stage_name}"
        msg = stage.clear_fault()
        self._log_event("FAULT_CLEARED", stage_name, msg)
        return msg

    def send_correction(self, stage_name: str, param: str, value: float) -> Dict:
        """Send a corrective command to a stage."""
        stage = self.stages.get(stage_name)
        if stage is None:
            return {"success": False, "error": f"Unknown stage: {stage_name}"}
        result = stage.receive_correction(param, value)
        if result.get("success"):
            self._log_event("CORRECTION_APPLIED", stage_name,
                          f"Set {param} = {value}")
        return result

    def get_pipeline_health(self) -> Dict:
        """Compute overall pipeline health and per-stage health."""
        stage_health = {}
        for name in STAGE_ORDER:
            stage_health[name] = self.stages[name].compute_health()

        overall = sum(stage_health.values()) / len(stage_health) if stage_health else 100.0
        active_faults = sum(1 for s in self.stages.values() if s.fault_active)

        return {
            "overall": round(overall, 1),
            "stages": stage_health,
            "active_faults": active_faults,
            "cycle": self.cycle,
            "wafers_processed": self.wafers_processed,
        }

    def get_active_faults(self) -> List[Dict]:
        """Return list of currently active faults across all stages."""
        faults = []
        for name in STAGE_ORDER:
            stage = self.stages[name]
            if stage.fault_active:
                faults.append({
                    "stage": name,
                    "fault": stage.fault_name,
                    "description": stage.faults[stage.fault_name].description
                    if stage.fault_name in stage.faults else "Unknown",
                })
        return faults

    def get_all_readings(self) -> Dict[str, Dict[str, float]]:
        """Return current sensor readings for all stages."""
        return {name: self.stages[name].get_readings() for name in STAGE_ORDER}

    def reset(self) -> None:
        """Full reset of all stages."""
        for name in STAGE_ORDER:
            self.stages[name] = STAGE_FACTORIES[name]()
        self.cycle = 0
        self.wafers_processed = 0
        self.event_log.clear()

    def _log_event(self, event_type: str, stage: str, message: str) -> None:
        self.event_log.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "type": event_type,
            "stage": stage,
            "message": message,
            "cycle": self.cycle,
        })
        if len(self.event_log) > 200:
            self.event_log = self.event_log[-200:]
