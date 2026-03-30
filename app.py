"""
Self-Healing Autonomous Wafer Fab -- Main Entry + Pipeline Overview
Dark theme with glassmorphism, animations, and real-time pipeline control.
"""

import sys
import os
import time
import streamlit as st
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from simulation.virtual_fab import VirtualFab
from simulation.fab_process import STAGE_ORDER
from agents.stage_agent import StageAgent
from mcp.cognitive_mcp import CognitiveMCP

from ui.theme import inject_css

st.set_page_config(
    page_title="Wafer Fab Mission Control",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject Global Premium Theme
inject_css()

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

def _init():
    if "fab" not in st.session_state:
        st.session_state.fab = VirtualFab()
    if "agents" not in st.session_state:
        fab = st.session_state.fab
        st.session_state.agents = {
            name: StageAgent(fab.stages[name]) for name in STAGE_ORDER
        }
    if "mcp" not in st.session_state:
        st.session_state.mcp = CognitiveMCP()
    if "autopilot" not in st.session_state:
        st.session_state.autopilot = False
    if "log_entries" not in st.session_state:
        st.session_state.log_entries = []
    if "telemetry" not in st.session_state:
        st.session_state.telemetry = {name: [] for name in STAGE_ORDER}
    if "health_history" not in st.session_state:
        st.session_state.health_history = []

_init()


def add_log(message, level="info", source="SYSTEM"):
    st.session_state.log_entries.append({
        "time": datetime.now().strftime("%H:%M:%S"),
        "message": message,
        "level": level,
        "source": source,
    })
    if len(st.session_state.log_entries) > 150:
        st.session_state.log_entries = st.session_state.log_entries[-150:]


def run_step():
    """Execute one full simulation cycle."""
    fab = st.session_state.fab
    agents = st.session_state.agents
    mcp = st.session_state.mcp

    snapshots = fab.step()

    for name in STAGE_ORDER:
        snap = snapshots[name]
        st.session_state.telemetry[name].append(snap.readings)
        if len(st.session_state.telemetry[name]) > 200:
            st.session_state.telemetry[name] = st.session_state.telemetry[name][-200:]

    health = fab.get_pipeline_health()
    st.session_state.health_history.append(health["overall"])
    if len(st.session_state.health_history) > 200:
        st.session_state.health_history = st.session_state.health_history[-200:]

    agent_results = {}
    for name in STAGE_ORDER:
        readings = snapshots[name].readings
        result = agents[name].analyze(readings)
        agent_results[name] = result

        if result["status"] != "nominal":
            for alert in result.get("alerts", [])[:2]:
                add_log(alert.get("message", "Alert"), alert.get("severity", "warning"), f"Agent [{name}]")
            for corr in result.get("cross_correlations", []):
                add_log(f"Correlation: {corr}", "warning", f"Agent [{name}]")

    mcp_result = mcp.evaluate(agent_results, health)

    for entry in mcp_result.get("reasoning_chain", [])[-3:]:
        sev = entry.get("severity", "info")
        if sev in ("high", "critical"):
            add_log(entry["observation"], sev, entry["source"])

    if st.session_state.autopilot and mcp_result.get("actions"):
        mcp.execute_actions(mcp_result["actions"], fab)
        for action in mcp_result["actions"]:
            if action["action_type"] == "auto_correct":
                add_log(f"AUTO-CORRECTED: {action['description']}", "success", "MCP")
            elif action["action_type"] == "line_stop":
                add_log(f"LINE STOP: {action['description']}", "critical", "MCP")
            else:
                add_log(f"ESCALATED: {action['description']}", "warning", "MCP")


# ---------------------------------------------------------------------------
# Pipeline Overview page
# ---------------------------------------------------------------------------

st.markdown("""
<div class="page-title">Pipeline Overview</div>
<div class="page-subtitle">Fabrication pipeline status, real-time controls, and event log</div>
""", unsafe_allow_html=True)

fab = st.session_state.fab
mcp = st.session_state.mcp
health = fab.get_pipeline_health()
financial = mcp.get_financial_summary()

# -- Autopilot live banner --
if st.session_state.autopilot:
    st.markdown(f"""
    <div style="background: rgba(52, 211, 153, 0.08); border: 1px solid rgba(52, 211, 153, 0.25);
                border-radius: 10px; padding: 8px 18px; margin-bottom: 14px;
                display: flex; align-items: center; justify-content: space-between;">
        <div style="display: flex; align-items: center;">
            <span class="live-indicator"></span>
            <span style="color: #34d399; font-weight: 700; font-size: 12px; letter-spacing: 1.2px; text-transform: uppercase;">
                Auto-Pilot Active -- Live Monitoring
            </span>
        </div>
        <span style="color: #64748b; font-size: 11px; font-family: JetBrains Mono;">
            Cycle {fab.cycle} | {datetime.now().strftime('%H:%M:%S')}
        </span>
    </div>
    """, unsafe_allow_html=True)

# -- Top metrics --
m1, m2, m3, m4, m5 = st.columns(5)

with m1:
    h_val = health["overall"]
    h_color = "text-green glow-green" if h_val >= 80 else "text-amber glow-amber" if h_val >= 50 else "text-red glow-red"
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Pipeline Health</div>
        <div class="metric-value {h_color}">{h_val:.0f}%</div>
    </div>
    """, unsafe_allow_html=True)

with m2:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Cycle</div>
        <div class="metric-value text-cyan glow-cyan">{fab.cycle}</div>
    </div>
    """, unsafe_allow_html=True)

with m3:
    af = health['active_faults']
    af_color = "text-red glow-red" if af > 0 else "text-green glow-green"
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Active Faults</div>
        <div class="metric-value {af_color}">{af}</div>
    </div>
    """, unsafe_allow_html=True)

with m4:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Wafers Processed</div>
        <div class="metric-value text-purple">{fab.wafers_processed}</div>
    </div>
    """, unsafe_allow_html=True)

with m5:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Interventions</div>
        <div class="metric-value text-amber">{mcp.action_count}</div>
    </div>
    """, unsafe_allow_html=True)

# -- Financial banner --
st.markdown(f"""
<div class="finance-banner">
    <div class="metric-label">Total Money Saved by Autonomous Remediation</div>
    <div class="finance-value">{financial['total_money_saved_fmt']}</div>
    <div style="color:#64748b; font-size:12px; margin-top:4px;">
        {financial['total_defects_prevented']} defects prevented &middot;
        {financial['total_wafers_saved']} wafers saved
    </div>
</div>
""", unsafe_allow_html=True)

# -- Pipeline visualization --
st.markdown('<div class="section-title">Fabrication Pipeline</div>', unsafe_allow_html=True)

pipe_cols = st.columns([3, 1, 3, 1, 3, 1, 3])

for i, name in enumerate(STAGE_ORDER):
    col_idx = i * 2
    stage_health = health["stages"][name]
    stage = fab.stages[name]

    if stage_health >= 80:
        css = "ok"
        badge_html = '<span class="badge badge-ok">OK</span>'
    elif stage_health >= 50:
        css = "warn"
        badge_html = '<span class="badge badge-warn">WARNING</span>'
    else:
        css = "crit"
        badge_html = '<span class="badge badge-crit">CRITICAL</span>'

    h_color = "text-green" if stage_health >= 80 else "text-amber" if stage_health >= 50 else "text-red"
    fault_line = ""
    if stage.fault_active:
        fault_line = f'<div style="color:#f87171; font-size:10px; margin-top:6px; font-family:JetBrains Mono;">Fault: {stage.fault_name}</div>'

    with pipe_cols[col_idx]:
        st.markdown(f"""
        <div class="pipeline-node {css}">
            <div class="stage-name">{name}</div>
            <div class="stage-health {h_color}">{stage_health:.0f}%</div>
            {badge_html}
            {fault_line}
        </div>
        """, unsafe_allow_html=True)

    if i < len(STAGE_ORDER) - 1:
        with pipe_cols[col_idx + 1]:
            st.markdown('<div class="pipeline-arrow">&#8594;</div>', unsafe_allow_html=True)

# -- Controls --
st.markdown('<div class="section-title">Controls</div>', unsafe_allow_html=True)

c1, c2, c3, c4, c5, c6 = st.columns(6)

with c1:
    if st.button("Run Step", use_container_width=True, disabled=st.session_state.autopilot):
        run_step()
        st.rerun()

with c2:
    if st.button("Run 10 Steps", use_container_width=True, disabled=st.session_state.autopilot):
        for _ in range(10):
            run_step()
        st.rerun()

with c3:
    fault_stage = st.selectbox("Stage", STAGE_ORDER, key="fault_stage_sel", label_visibility="collapsed")

with c4:
    stage_obj = fab.stages[fault_stage]
    fault_names = list(stage_obj.faults.keys())
    fault_name = st.selectbox("Fault", fault_names, key="fault_name_sel", label_visibility="collapsed")

with c5:
    if st.button("Inject Fault", use_container_width=True):
        msg = fab.inject_fault(fault_stage, fault_name)
        add_log(msg, "critical", "OPERATOR")
        st.rerun()

with c6:
    st.session_state.autopilot = st.toggle("Auto-Pilot", value=st.session_state.autopilot, key="ap_toggle")
    st.session_state.mcp.autopilot = st.session_state.autopilot

# -- Event log --
st.markdown('<div class="section-title">Event Timeline</div>', unsafe_allow_html=True)

log_container = st.container(height=300)
with log_container:
    entries = list(reversed(st.session_state.log_entries[-50:]))
    if not entries:
        st.markdown('<p style="color:#475569; font-size:13px;">No events yet. Click "Run Step" or enable Auto-Pilot to start.</p>', unsafe_allow_html=True)
    for entry in entries:
        level = entry.get("level", "info")
        css_class = ""
        if level in ("critical", "high"):
            css_class = "critical"
        elif level == "warning":
            css_class = "warning"
        elif level == "success":
            css_class = "success"

        st.markdown(f"""
        <div class="log-entry {css_class}">
            <span class="log-time">{entry['time']}</span>
            <span class="log-source">[{entry['source']}]</span>
            {entry['message']}
        </div>
        """, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# AUTO-PILOT CONTINUOUS LOOP
# When autopilot is ON, run a step and trigger a page rerun after a delay.
# This creates a live monitoring effect where all UI elements update in real time.
# ---------------------------------------------------------------------------

if st.session_state.autopilot:
    run_step()
    time.sleep(1.5)
    st.rerun()

