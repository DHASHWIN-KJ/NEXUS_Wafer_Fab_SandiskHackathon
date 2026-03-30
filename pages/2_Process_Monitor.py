"""
Page 1 -- Process Monitor
Per-stage sensor telemetry with anomaly-highlighted charts.
"""

import sys
import os
import streamlit as st
import plotly.graph_objects as go
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from simulation.fab_process import STAGE_ORDER
from ui.theme import inject_css

inject_css()


def _ensure_init():
    if "fab" not in st.session_state:
        st.info("Navigate to Pipeline Overview first to initialize the simulation.")
        st.stop()

_ensure_init()


def create_anomaly_chart(values, sensor_name, nominal, warn_low, warn_high, crit_low, crit_high, unit):
    """
    Create a chart with bold anomaly differentiation.
    Normal = cyan, Warning = bright amber, Critical = pulsing red.
    Y-axis zooms to data range so drifts are clearly visible.
    """
    fig = go.Figure()

    n = len(values)
    xs = list(range(n))

    # -- Compute y-axis range that makes anomalies visible --
    # Tight range around data + thresholds so small drifts look big
    all_boundary = [warn_low, warn_high, crit_low, crit_high, nominal]
    if n > 0:
        all_boundary.extend([min(values), max(values)])
    y_min = min(all_boundary)
    y_max = max(all_boundary)
    y_pad = (y_max - y_min) * 0.15
    y_range = [y_min - y_pad, y_max + y_pad]

    # -- Background zones (STRONG opacity for dark theme) --
    # Normal zone (green tinted)
    fig.add_hrect(
        y0=warn_low, y1=warn_high,
        fillcolor="rgba(52, 211, 153, 0.08)", line_width=0, layer="below",
    )

    # Warning zones (amber -- clearly visible)
    fig.add_hrect(
        y0=crit_low, y1=warn_low,
        fillcolor="rgba(251, 191, 36, 0.12)", line_width=0, layer="below",
    )
    fig.add_hrect(
        y0=warn_high, y1=crit_high,
        fillcolor="rgba(251, 191, 36, 0.12)", line_width=0, layer="below",
    )

    # Critical zones (red -- unmissable)
    fig.add_hrect(
        y0=y_range[0], y1=crit_low,
        fillcolor="rgba(248, 113, 113, 0.15)", line_width=0, layer="below",
    )
    fig.add_hrect(
        y0=crit_high, y1=y_range[1],
        fillcolor="rgba(248, 113, 113, 0.15)", line_width=0, layer="below",
    )

    # -- Threshold lines (visible, labeled) --
    fig.add_hline(
        y=nominal, line_dash="dot", line_color="rgba(56, 189, 248, 0.5)", line_width=1,
        annotation_text=f"Nominal {nominal}", annotation_font_size=9,
        annotation_font_color="#38bdf8", annotation_position="bottom left",
    )
    fig.add_hline(
        y=warn_low, line_dash="dash", line_color="rgba(251, 191, 36, 0.5)", line_width=1,
        annotation_text="Warn Lo", annotation_font_size=8,
        annotation_font_color="#fbbf24", annotation_position="bottom right",
    )
    fig.add_hline(
        y=warn_high, line_dash="dash", line_color="rgba(251, 191, 36, 0.5)", line_width=1,
        annotation_text="Warn Hi", annotation_font_size=8,
        annotation_font_color="#fbbf24", annotation_position="top right",
    )
    fig.add_hline(
        y=crit_low, line_dash="dash", line_color="rgba(248, 113, 113, 0.6)", line_width=1.5,
        annotation_text="CRIT Lo", annotation_font_size=8,
        annotation_font_color="#f87171", annotation_position="bottom right",
    )
    fig.add_hline(
        y=crit_high, line_dash="dash", line_color="rgba(248, 113, 113, 0.6)", line_width=1.5,
        annotation_text="CRIT Hi", annotation_font_size=8,
        annotation_font_color="#f87171", annotation_position="top right",
    )

    if n > 0:
        v_arr = np.array(values)

        normal_mask = (v_arr >= warn_low) & (v_arr <= warn_high)
        warn_mask = ((v_arr < warn_low) & (v_arr >= crit_low)) | ((v_arr > warn_high) & (v_arr <= crit_high))
        crit_mask = (v_arr < crit_low) | (v_arr > crit_high)

        # -- Ghost line (dim full trace for continuity) --
        fig.add_trace(go.Scatter(
            x=xs, y=values, mode="lines",
            line=dict(color="rgba(148, 163, 184, 0.15)", width=1),
            showlegend=False, hoverinfo="skip",
        ))

        # -- Normal segments (cyan, solid) --
        normal_y = [v if normal_mask[i] else None for i, v in enumerate(values)]
        fig.add_trace(go.Scatter(
            x=xs, y=normal_y, mode="lines", connectgaps=False,
            line=dict(color="#22d3ee", width=2.5),
            name="Normal",
            hovertemplate=f"<b>{sensor_name}</b><br>Step: %{{x}}<br>Value: %{{y:.4f}} {unit}<br>Status: NORMAL<extra></extra>",
        ))

        # -- Warning segments (bright amber, thicker, with circle markers) --
        warn_y = [v if warn_mask[i] else None for i, v in enumerate(values)]
        fig.add_trace(go.Scatter(
            x=xs, y=warn_y, mode="lines+markers", connectgaps=False,
            line=dict(color="#fbbf24", width=3.5),
            marker=dict(size=6, color="#fbbf24", symbol="circle",
                        line=dict(color="#000", width=1)),
            name="Warning",
            hovertemplate=f"<b>{sensor_name}</b><br>Step: %{{x}}<br>Value: %{{y:.4f}} {unit}<br>Status: WARNING<extra></extra>",
        ))

        # -- Critical segments (bright red, thickest, diamond markers) --
        crit_y = [v if crit_mask[i] else None for i, v in enumerate(values)]
        fig.add_trace(go.Scatter(
            x=xs, y=crit_y, mode="lines+markers", connectgaps=False,
            line=dict(color="#ef4444", width=4),
            marker=dict(size=8, color="#ef4444", symbol="diamond",
                        line=dict(color="#fef2f2", width=1.5)),
            name="Critical",
            hovertemplate=f"<b>{sensor_name}</b><br>Step: %{{x}}<br>Value: %{{y:.4f}} {unit}<br>Status: CRITICAL<extra></extra>",
        ))

        # -- Vertical anomaly bands (BOLD red shading) --
        i_start = None
        for i, v in enumerate(values):
            is_anomaly = v < warn_low or v > warn_high
            if is_anomaly and i_start is None:
                i_start = i
            elif not is_anomaly and i_start is not None:
                is_crit = any(values[j] < crit_low or values[j] > crit_high for j in range(i_start, i))
                fill_color = "rgba(239, 68, 68, 0.18)" if is_crit else "rgba(251, 191, 36, 0.12)"
                border_color = "rgba(239, 68, 68, 0.5)" if is_crit else "rgba(251, 191, 36, 0.4)"
                fig.add_vrect(
                    x0=i_start - 0.5, x1=i - 0.5,
                    fillcolor=fill_color,
                    line=dict(width=1.5, color=border_color, dash="dot"),
                    layer="below",
                )
                i_start = None
        if i_start is not None:
            is_crit = any(values[j] < crit_low or values[j] > crit_high for j in range(i_start, n))
            fill_color = "rgba(239, 68, 68, 0.18)" if is_crit else "rgba(251, 191, 36, 0.12)"
            border_color = "rgba(239, 68, 68, 0.5)" if is_crit else "rgba(251, 191, 36, 0.4)"
            fig.add_vrect(
                x0=i_start - 0.5, x1=n - 0.5,
                fillcolor=fill_color,
                line=dict(width=1.5, color=border_color, dash="dot"),
                layer="below",
            )

    fig.update_layout(
        height=240,
        margin=dict(l=0, r=0, t=30, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="JetBrains Mono", color="#64748b", size=10),
        title=dict(text=f"{sensor_name} ({unit})", font=dict(size=11, color="#94a3b8"), x=0),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(
            showgrid=True, gridcolor="rgba(148,163,184,0.08)", zeroline=False,
            range=y_range,
        ),
        legend=dict(
            orientation="h", yanchor="top", y=-0.05,
            font=dict(size=9, color="#94a3b8"),
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    return fig


# ---------------------------------------------------------------------------
# Page layout
# ---------------------------------------------------------------------------

st.markdown("""
<div class="page-title">Process Monitor</div>
<div class="page-subtitle">Real-Time Sensor Telemetry & Anomaly Analysis</div>
""", unsafe_allow_html=True)

fab = st.session_state.fab

selected_stage = st.radio(
    "Select Stage", STAGE_ORDER, horizontal=True, key="monitor_stage",
)

stage = fab.stages[selected_stage]
telemetry = st.session_state.get("telemetry", {}).get(selected_stage, [])

# Status cards
health = stage.compute_health()
h_color = "text-green glow-green" if health >= 80 else "text-amber glow-amber" if health >= 50 else "text-red glow-red"
badge = "badge-ok" if health >= 80 else "badge-warn" if health >= 50 else "badge-crit"
badge_text = "OK" if health >= 80 else "WARNING" if health >= 50 else "CRITICAL"
fault_info = f"Active: {stage.fault_name}" if stage.fault_active else "None"

s1, s2, s3 = st.columns(3)
with s1:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Stage Health</div>
        <div class="metric-value {h_color}">{health:.0f}%</div>
        <span class="badge {badge}">{badge_text}</span>
    </div>
    """, unsafe_allow_html=True)

with s2:
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Cycle</div>
        <div class="metric-value text-cyan">{stage.cycle}</div>
    </div>
    """, unsafe_allow_html=True)

with s3:
    f_color = "text-red glow-red" if stage.fault_active else "text-green glow-green"
    st.markdown(f"""
    <div class="glass-card">
        <div class="metric-label">Fault Status</div>
        <div class="metric-value {f_color}" style="font-size:16px;">{fault_info}</div>
    </div>
    """, unsafe_allow_html=True)

# Sensor charts with anomaly highlighting
st.markdown('<div class="section-title">Sensor Telemetry</div>', unsafe_allow_html=True)

sensor_specs = stage.get_sensor_specs()
sensor_names = list(sensor_specs.keys())

for row_start in range(0, len(sensor_names), 2):
    cols = st.columns(2)
    for col_idx, sensor_idx in enumerate(range(row_start, min(row_start + 2, len(sensor_names)))):
        sensor_name = sensor_names[sensor_idx]
        spec = sensor_specs[sensor_name]
        values = [t.get(sensor_name, spec.nominal) for t in telemetry] if telemetry else []

        with cols[col_idx]:
            fig = create_anomaly_chart(
                values, sensor_name,
                spec.nominal, spec.warn_low, spec.warn_high,
                spec.crit_low, spec.crit_high, spec.unit,
            )
            st.plotly_chart(fig, use_container_width=True, key=f"chart_{selected_stage}_{sensor_name}")

# Sensor table
st.markdown('<div class="section-title">Current Sensor Readings</div>', unsafe_allow_html=True)

readings = stage.get_readings()
table_data = []
for name, spec in sensor_specs.items():
    val = readings.get(name, spec.nominal)
    deviation = ((val - spec.nominal) / spec.nominal * 100) if spec.nominal != 0 else 0

    if val < spec.crit_low or val > spec.crit_high:
        status = "CRITICAL"
    elif val < spec.warn_low or val > spec.warn_high:
        status = "WARNING"
    else:
        status = "OK"

    agents = st.session_state.get("agents", {})
    agent = agents.get(selected_stage)
    trend = agent._get_trend(name) if agent and hasattr(agent, '_get_trend') else "N/A"

    table_data.append({
        "Sensor": name,
        "Value": f"{val:.4f}",
        "Unit": spec.unit,
        "Nominal": f"{spec.nominal}",
        "Deviation": f"{deviation:+.2f}%",
        "Status": status,
        "Trend": trend,
    })

st.dataframe(table_data, use_container_width=True, hide_index=True)
