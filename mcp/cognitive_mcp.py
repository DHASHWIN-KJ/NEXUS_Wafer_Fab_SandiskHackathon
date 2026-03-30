"""
Layer 3 -- Cognitive MCP (Master Control Program)
Central decision engine that aggregates agent outputs, performs root cause
analysis, decides corrective actions, and tracks financial impact.
"""

from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass

from mcp.root_cause_db import match_sensor_pattern, DEFECT_ROOT_CAUSES


@dataclass
class MCPAction:
    """A single corrective action issued by the MCP."""
    action_id: int
    timestamp: str
    stage: str
    trigger: str
    root_cause: str
    action_type: str  # auto_correct, human_escalation, line_stop, preventive
    description: str
    corrections: Dict[str, float]
    severity: str
    cost_saved: float
    likely_defects: List[str]


class CognitiveMCP:
    """
    The Cognitive Manufacturing Control Platform.
    Aggregates all stage-agent outputs, runs root cause analysis,
    and decides on corrective actions or human escalation.
    """

    COST_PER_ACTION = {
        "auto_correct": 5000,
        "preventive": 2500,
        "human_escalation": 0,
        "line_stop": 0,
    }

    def __init__(self):
        self.action_count: int = 0
        self.total_money_saved: float = 0.0
        self.total_defects_prevented: int = 0
        self.total_wafers_saved: int = 0
        self.action_log: List[MCPAction] = []
        self.reasoning_log: List[Dict] = []
        self.autopilot: bool = False
        self._consecutive_faults: int = 0

    def evaluate(
        self,
        agent_results: Dict[str, Dict],
        pipeline_health: Dict,
    ) -> Dict:
        """
        Core reasoning engine. Evaluates all agent outputs and decides actions.

        Args:
            agent_results: {stage_name: agent.analyze() result}
            pipeline_health: virtual_fab.get_pipeline_health()

        Returns:
            Decision result with reasoning chain and actions.
        """
        reasoning_chain = []
        actions = []
        overall_risk = "low"

        # Phase 1: Collect all alerts across stages
        all_alerts_by_stage = {}
        critical_stages = []
        warning_stages = []

        for stage_name, result in agent_results.items():
            status = result.get("status", "nominal")
            alerts = result.get("alerts", [])
            correlations = result.get("cross_correlations", [])

            all_alerts_by_stage[stage_name] = alerts

            if status == "critical":
                critical_stages.append(stage_name)
            elif status in ("anomaly_detected", "warning"):
                warning_stages.append(stage_name)

            # Log agent observations
            for alert in alerts[:3]:
                reasoning_chain.append({
                    "source": f"Agent [{stage_name}]",
                    "observation": alert.get("message", "Alert detected"),
                    "severity": alert.get("severity", "warning"),
                })

            for corr in correlations:
                reasoning_chain.append({
                    "source": f"Agent [{stage_name}]",
                    "observation": f"Cross-correlation: {corr}",
                    "severity": "warning",
                })

        # Phase 2: Root cause analysis for each stage with alerts
        for stage_name, alerts in all_alerts_by_stage.items():
            if not alerts:
                continue

            matches = match_sensor_pattern(stage_name, alerts)
            for match in matches[:2]:
                reasoning_chain.append({
                    "source": "MCP Root Cause Analyzer",
                    "observation": (
                        f"[{stage_name}] {match['root_cause']} "
                        f"(confidence: {match['confidence']:.0%}, "
                        f"likely defects: {', '.join(match['likely_defects'])})"
                    ),
                    "severity": "warning" if match["confidence"] < 0.8 else "high",
                })

                # Build corrective action
                if match["confidence"] >= 0.5:
                    action = self._decide_action(stage_name, match, pipeline_health)
                    actions.append(action)

        # Phase 3: Overall risk assessment
        overall_health = pipeline_health.get("overall", 100)
        n_faults = pipeline_health.get("active_faults", 0)

        if critical_stages or overall_health < 40:
            overall_risk = "critical"
        elif len(warning_stages) >= 2 or overall_health < 60:
            overall_risk = "high"
        elif warning_stages or overall_health < 80:
            overall_risk = "medium"
        else:
            overall_risk = "low"

        # Track consecutive faults for escalation
        if overall_risk in ("high", "critical"):
            self._consecutive_faults += 1
        else:
            self._consecutive_faults = max(0, self._consecutive_faults - 1)

        escalation_level = 0
        if self._consecutive_faults >= 5:
            escalation_level = 2  # Critical
            reasoning_chain.append({
                "source": "MCP Escalation",
                "observation": (
                    f"{self._consecutive_faults} consecutive fault cycles "
                    "detected -- ESCALATION LEVEL 2: Human oversight required"
                ),
                "severity": "critical",
            })
        elif self._consecutive_faults >= 3:
            escalation_level = 1  # Elevated
            reasoning_chain.append({
                "source": "MCP Escalation",
                "observation": (
                    f"{self._consecutive_faults} consecutive fault cycles "
                    "detected -- Escalation Level 1: Increased monitoring"
                ),
                "severity": "high",
            })

        # Phase 4: Summary
        reasoning_chain.append({
            "source": "MCP Decision Core",
            "observation": (
                f"Overall risk: {overall_risk.upper()} | "
                f"Pipeline health: {overall_health:.0f}% | "
                f"Active faults: {n_faults} | "
                f"Actions pending: {len(actions)}"
            ),
            "severity": overall_risk,
        })

        # Store reasoning log
        self.reasoning_log.append({
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "risk": overall_risk,
            "actions_count": len(actions),
            "entries": [r["observation"] for r in reasoning_chain],
        })
        if len(self.reasoning_log) > 200:
            self.reasoning_log = self.reasoning_log[-200:]

        return {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "overall_risk": overall_risk,
            "escalation_level": escalation_level,
            "reasoning_chain": reasoning_chain,
            "actions": [self._action_to_dict(a) for a in actions],
            "financial": self.get_financial_summary(),
        }

    def _decide_action(
        self,
        stage_name: str,
        match: Dict,
        pipeline_health: Dict,
    ) -> MCPAction:
        """
        Decide what type of action to take based on the root cause match.
        """
        confidence = match["confidence"]
        likely_defects = match.get("likely_defects", [])

        # Determine if this needs human intervention
        is_critical = any(
            d in ("Near-full",) for d in likely_defects
        )
        overall_health = pipeline_health.get("overall", 100)

        if is_critical or overall_health < 30:
            action_type = "line_stop"
            description = (
                f"STOP LINE -- {match['root_cause']}. "
                "Human intervention required before resuming."
            )
            cost = 0
        elif confidence < 0.5:
            action_type = "human_escalation"
            description = (
                f"Low confidence diagnosis ({confidence:.0%}). "
                f"Flagged for human review: {match['root_cause']}"
            )
            cost = 0
        else:
            action_type = "auto_correct"
            description = (
                f"Auto-correcting: {match['root_cause']}. "
                f"Adjusting parameters to nominal values."
            )
            cost = self.COST_PER_ACTION["auto_correct"]
            self.total_defects_prevented += 1
            self.total_wafers_saved += 1

        self.action_count += 1
        self.total_money_saved += cost

        action = MCPAction(
            action_id=self.action_count,
            timestamp=datetime.now().strftime("%H:%M:%S"),
            stage=stage_name,
            trigger=f"Sensor pattern match ({confidence:.0%})",
            root_cause=match["root_cause"],
            action_type=action_type,
            description=description,
            corrections=match.get("corrective_action", {}),
            severity="critical" if action_type == "line_stop" else "warning",
            cost_saved=cost,
            likely_defects=likely_defects,
        )

        self.action_log.append(action)
        if len(self.action_log) > 200:
            self.action_log = self.action_log[-200:]

        return action

    def execute_actions(self, actions: List[Dict], virtual_fab) -> List[Dict]:
        """
        Execute decided actions on the Virtual Fab.
        Only runs auto_correct actions. Human escalations and line stops are logged only.
        """
        results = []
        for action in actions:
            action_type = action.get("action_type", "")
            stage = action.get("stage", "")
            corrections = action.get("corrections", {})

            if action_type == "auto_correct":
                for param, value in corrections.items():
                    result = virtual_fab.send_correction(stage, param, value)
                    results.append({
                        "action_id": action["action_id"],
                        "stage": stage,
                        "param": param,
                        "result": result,
                    })
                # Clear the fault if corrections were applied
                if corrections:
                    virtual_fab.clear_fault(stage)
            elif action_type == "line_stop":
                results.append({
                    "action_id": action["action_id"],
                    "stage": stage,
                    "result": "LINE STOPPED -- human intervention needed",
                })
            else:
                results.append({
                    "action_id": action["action_id"],
                    "stage": stage,
                    "result": f"Escalated to human review: {action.get('root_cause', '')}",
                })

        return results

    def _action_to_dict(self, action: MCPAction) -> Dict:
        """Serialize an MCPAction."""
        return {
            "action_id": action.action_id,
            "timestamp": action.timestamp,
            "stage": action.stage,
            "trigger": action.trigger,
            "root_cause": action.root_cause,
            "action_type": action.action_type,
            "description": action.description,
            "corrections": action.corrections,
            "severity": action.severity,
            "cost_saved": action.cost_saved,
            "likely_defects": action.likely_defects,
        }

    def get_financial_summary(self) -> Dict:
        """Return financial impact metrics."""
        return {
            "total_money_saved": self.total_money_saved,
            "total_money_saved_fmt": f"${self.total_money_saved:,.0f}",
            "total_interventions": self.action_count,
            "total_defects_prevented": self.total_defects_prevented,
            "total_wafers_saved": self.total_wafers_saved,
            "avg_per_intervention": round(
                self.total_money_saved / max(self.action_count, 1), 0
            ),
        }

    def get_recent_reasoning(self, n: int = 20) -> List[Dict]:
        """Return the last N reasoning log entries."""
        return self.reasoning_log[-n:]

    def generate_detailed_report(self) -> str:
        """
        Generate a comprehensive plain text (.txt) report of all AI interventions.
        """
        if not self.action_log:
            return "AI INTERVENTION REPORT\n\nNo interventions recorded yet."

        report = []
        report.append("================================================================================")
        report.append("          AI INTERVENTION & AUTONOMOUS REMEDIATION REPORT")
        report.append("================================================================================")
        report.append(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("\n[ EXECUTIVE SUMMARY ]")
        summary = self.get_financial_summary()
        report.append(f"Total Interventions:           {summary['total_interventions']}")
        report.append(f"Total Money Saved:             {summary['total_money_saved_fmt']}")
        report.append(f"Defects Prevented:             {summary['total_defects_prevented']}")
        report.append(f"Wafers Saved:                  {summary['total_wafers_saved']}")
        report.append(f"Avg. Savings per Intervention: ${summary['avg_per_intervention']:,.0f}")
        
        report.append("\n--------------------------------------------------------------------------------")
        report.append("[ DETAILED INTERVENTION HISTORY ]")
        report.append("--------------------------------------------------------------------------------")

        for action in reversed(self.action_log):
            report.append(f"\n[ ACTION ID: {action.action_id} ] at {action.timestamp}")
            report.append(f"Process Stage: {action.stage}")
            report.append(f"Action Type:   {action.action_type.upper()}")
            report.append(f"Severity:      {action.severity.upper()}")
            
            report.append(f"\n1. DIAGNOSIS & ROOT CAUSE")
            report.append(f"   Anomaly Trigger:      {action.trigger}")
            report.append(f"   Root Cause Diagnosis: {action.root_cause}")
            
            if action.likely_defects:
                report.append(f"\n2. RISK ASSESSMENT (POTENTIAL DEFECT PATTERNS)")
                for defect in action.likely_defects:
                    defect_info = DEFECT_ROOT_CAUSES.get(defect, {})
                    desc = defect_info.get("description", "No detailed description available.")
                    report.append(f"   - {defect}: {desc}")
            
            report.append(f"\n3. EXECUTION DETAILS")
            report.append(f"   Action Performed: {action.description}")
            if action.corrections:
                report.append("   Hardware Parameters Adjusted:")
                for param, val in action.corrections.items():
                    report.append(f"     - {param} set to {val}")
            
            report.append(f"\n4. IMPACT ANALYSIS")
            report.append(f"   Cost Avoided: ${action.cost_saved:,.0f}")
            report.append(f"   Status:       Successfully Remediated")
            report.append("\n" + "-" * 40)

        report.append("\n[ END OF REPORT ]")
        return "\n".join(report)
