"""
Page 2 -- MCP Control Center
Root cause analysis log, action history, financial metrics, health trend.
"""

import sys
import os
import streamlit as st
from datetime import datetime
import plotly.graph_objects as go

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ui.theme import inject_css

inject_css()


def _ensure_init():
    if "mcp" not in st.session_state:
        st.info("Navigate to Pipeline Overview first to initialize the simulation.")
        st.stop()

_ensure_init()


st.markdown("""
<div class="page-title">MCP Control Center</div>
<div class="page-subtitle">Cognitive Analysis & Autonomous Remediation Hub</div>
""", unsafe_allow_html=True)

mcp = st.session_state.mcp
financial = mcp.get_financial_summary()

esc_level = 0
esc_labels = ["NORMAL", "ELEVATED", "CRITICAL"]
esc_colors = ["badge-ok", "badge-warn", "badge-crit"]

ap_text = "ENGAGED" if mcp.autopilot else "STANDBY"
ap_badge = "badge-ok" if mcp.autopilot else "badge-info"

# -- Status row --
s1, s2, s3, s4 = st.columns(4)

with s1:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">MCP Status</div>
        <div style="margin-top:8px;">
            <span class="badge {esc_colors[min(esc_level, 2)]}">
                Escalation: {esc_labels[min(esc_level, 2)]}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with s2:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Auto-Pilot</div>
        <div style="margin-top:8px;">
            <span class="badge {ap_badge}">{ap_text}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with s3:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Total Interventions</div>
        <div class="metric-value text-amber glow-amber">{financial['total_interventions']}</div>
    </div>
    """, unsafe_allow_html=True)

with s4:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Defects Prevented</div>
        <div class="metric-value text-green glow-green">{financial['total_defects_prevented']}</div>
    </div>
    """, unsafe_allow_html=True)

# -- Financial --
st.markdown(f"""
<div class="finance-banner">
    <div class="metric-label">Total Cost Savings</div>
    <div class="finance-value">{financial['total_money_saved_fmt']}</div>
    <div style="color:#64748b; font-size:12px; margin-top:4px;">
        Average per intervention: ${financial['avg_per_intervention']:,.0f}
    </div>
</div>
""", unsafe_allow_html=True)

# -- Two columns --
left_col, right_col = st.columns(2)

with left_col:
    st.markdown('<div class="section-title">Root Cause Analysis Log</div>', unsafe_allow_html=True)
    log_container = st.container(height=400)
    with log_container:
        reasoning = mcp.get_recent_reasoning(30)
        if not reasoning:
            st.markdown('<p style="color:#475569; font-size:13px;">No reasoning entries yet.</p>', unsafe_allow_html=True)
        for entry in reversed(reasoning):
            risk = entry.get("risk", "low")
            css = "critical" if risk in ("critical", "high") else "warning" if risk == "medium" else ""
            lines = entry.get("entries", [])
            body = "<br/>".join(lines[-4:])
            st.markdown(f"""
            <div class="log-entry {css}">
                <span class="log-time">{entry.get('timestamp', '')}</span>
                <span class="log-source">[RISK: {risk.upper()}]</span>
                <span class="badge {'badge-crit' if risk in ('critical','high') else 'badge-warn' if risk == 'medium' else 'badge-ok'}" style="float:right; font-size:9px;">{entry.get('actions_count', 0)} actions</span>
                <br/>{body}
            </div>
            """, unsafe_allow_html=True)

with right_col:
    st.markdown('<div class="section-title">Action History</div>', unsafe_allow_html=True)
    
    # Download Report Button
    report_content = mcp.generate_detailed_report()
    st.download_button(
        label="📥 Download AI Intervention Report",
        data=report_content,
        file_name=f"ai_intervention_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
        mime="text/plain",
        help="Download a detailed explanation of all AI corrections and root cause analyses.",
        use_container_width=True,
    )
    
    action_container = st.container(height=360) # Reduced height slightly to accommodate button
    with action_container:
        if not mcp.action_log:
            st.markdown('<p style="color:#475569; font-size:13px;">No actions taken yet.</p>', unsafe_allow_html=True)
        for action in reversed(mcp.action_log[-30:]):
            action_type = action.action_type
            if action_type == "auto_correct":
                css = "success"
                type_badge = '<span class="badge badge-ok">AUTO-FIX</span>'
            elif action_type == "line_stop":
                css = "critical"
                type_badge = '<span class="badge badge-crit">LINE STOP</span>'
            else:
                css = "warning"
                type_badge = '<span class="badge badge-warn">ESCALATED</span>'

            defects_str = ", ".join(action.likely_defects) if action.likely_defects else "N/A"
            st.markdown(f"""
            <div class="log-entry {css}">
                <span class="log-time">{action.timestamp}</span>
                {type_badge}
                <span style="float:right; color:#34d399; font-weight:700; font-size:11px; font-family:JetBrains Mono;">
                    +${action.cost_saved:,.0f}
                </span>
                <br/><span style="color:#94a3b8;">Stage:</span> <span style="color:#e2e8f0;">{action.stage}</span>
                <br/><span style="color:#94a3b8;">Root Cause:</span> <span style="color:#e2e8f0;">{action.root_cause}</span>
                <br/><span style="color:#94a3b8;">Action:</span> <span style="color:#e2e8f0;">{action.description}</span>
                <br/><span style="color:#94a3b8;">Likely Defects:</span> <span style="color:#fbbf24;">{defects_str}</span>
            </div>
            """, unsafe_allow_html=True)

# -- Health trend --
st.markdown('<div class="section-title">Pipeline Health Trend</div>', unsafe_allow_html=True)

health_data = st.session_state.get("health_history", [])
if health_data:
    fig = go.Figure()

    # Color-coded health line
    import numpy as np
    h_arr = np.array(health_data)
    xs = list(range(len(health_data)))

    # Segment by health level
    ok_y = [v if v >= 80 else None for v in health_data]
    warn_y = [v if 50 <= v < 80 else None for v in health_data]
    crit_y = [v if v < 50 else None for v in health_data]

    fig.add_trace(go.Scatter(x=xs, y=ok_y, mode="lines", connectgaps=False,
                             line=dict(color="#34d399", width=2), name="Healthy", showlegend=True))
    fig.add_trace(go.Scatter(x=xs, y=warn_y, mode="lines", connectgaps=False,
                             line=dict(color="#fbbf24", width=2.5), name="Warning", showlegend=True))
    fig.add_trace(go.Scatter(x=xs, y=crit_y, mode="lines+markers", connectgaps=False,
                             line=dict(color="#f87171", width=3),
                             marker=dict(size=4, color="#f87171"), name="Critical", showlegend=True))

    # Fill
    fig.add_trace(go.Scatter(x=xs, y=health_data, mode="lines", line=dict(width=0),
                             fill="tozeroy", fillcolor="rgba(34,211,238,0.03)",
                             showlegend=False, hoverinfo="skip"))

    fig.add_hline(y=80, line_dash="dot", line_color="rgba(52,211,153,0.3)",
                  annotation_text="Healthy", annotation_font_size=9, annotation_font_color="#34d399")
    fig.add_hline(y=50, line_dash="dot", line_color="rgba(248,113,113,0.3)",
                  annotation_text="Critical", annotation_font_size=9, annotation_font_color="#f87171")

    fig.update_layout(
        height=220, margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="JetBrains Mono", color="#64748b"),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=True, gridcolor="rgba(148,163,184,0.06)", range=[0, 105]),
        legend=dict(orientation="h", yanchor="top", y=-0.05, font=dict(size=9, color="#64748b"),
                    bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig, use_container_width=True, key="health_trend")
else:
    st.markdown('<p style="color:#475569;">Run simulation steps to see the health trend.</p>', unsafe_allow_html=True)
