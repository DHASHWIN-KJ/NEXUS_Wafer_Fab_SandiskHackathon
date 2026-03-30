"""
Shared dark theme CSS injector.
Import and call inject_css() at the top of every page.
"""

import streamlit as st


def inject_css():
    st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600;700&family=Orbitron:wght@400;500;600;700;800;900&display=swap');

    /* ---- Advanced Multi-Layer Background System ---- */
    .stApp {
        background: #020617;
        background-color: #020617;
        font-family: 'Inter', -apple-system, sans-serif;
        color: #f8fafc;
        overflow-x: hidden;
    }

    /* Layer 1: Atmospheric Corner Glows (Pulsing) */
    .stApp::before {
        content: "";
        position: fixed;
        top: 0; left: 0; width: 100%; height: 100%;
        background: 
            radial-gradient(circle at 15% 15%, rgba(14, 165, 233, 0.12) 0%, transparent 45%),
            radial-gradient(circle at 85% 85%, rgba(129, 140, 248, 0.12) 0%, transparent 45%),
            radial-gradient(circle at 50% 50%, rgba(2, 6, 23, 1) 0%, transparent 100%);
        z-index: -3;
        animation: glow-pulse 10s ease-in-out infinite alternate;
        pointer-events: none;
    }

    /* Layer 2: Moving Cyber Grid (Perspective) */
    .stApp::after {
        content: "";
        position: fixed;
        top: 0; left: 0; width: 100%; height: 100%;
        background: 
            linear-gradient(rgba(14, 165, 233, 0.05) 1px, transparent 1px),
            linear-gradient(90deg, rgba(14, 165, 233, 0.05) 1px, transparent 1px);
        background-size: 50px 50px;
        background-position: center bottom;
        transform: perspective(300px) rotateX(45deg) translateY(-20%);
        z-index: -2;
        animation: grid-scroll 30s linear infinite;
        opacity: 0.6;
        pointer-events: none;
        mask-image: radial-gradient(circle at 50% 55%, black 15%, transparent 85%);
    }

    @keyframes glow-pulse {
        0%, 100% { transform: scale(1); opacity: 0.8; }
        50% { transform: scale(1.1); opacity: 1; }
    }

    @keyframes grid-scroll {
        0% { background-position: center 0px; }
        100% { background-position: center 500px; }
    }

    /* Layer 3: Cinematic Scan Line Sweep */
    [data-testid="stAppViewContainer"]::before {
        content: "";
        position: fixed;
        top: 0; left: 0; width: 100%; height: 2px;
        background: linear-gradient(90deg, transparent, rgba(14, 165, 233, 0.4), transparent);
        z-index: 9999;
        pointer-events: none;
        animation: scanning 8s linear infinite;
        box-shadow: 0 0 15px rgba(14, 165, 233, 0.2);
    }

    @keyframes scanning {
        0% { top: -5%; }
        100% { top: 105%; }
    }

    /* ---- Hide Streamlit defaults ---- */
    header {visibility: hidden;}
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    [data-testid="stSidebarNav"] { padding-top: 1rem; }

    /* ---- Premium Sidebar ---- */
    section[data-testid="stSidebar"] {
        background: rgba(2, 6, 23, 0.85) !important;
        border-right: 1px solid rgba(14, 165, 233, 0.15);
        backdrop-filter: blur(24px);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
        border-radius: 8px;
        margin-bottom: 4px;
        transition: all 0.2s;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
        background: rgba(14, 165, 233, 0.08);
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-selected="true"] {
        background: rgba(14, 165, 233, 0.12);
        border-left: 3px solid #0ea5e9;
    }

    /* ---- HUD Layout Elements ---- */
    .hud-container {
        border: 1px solid rgba(14, 165, 233, 0.15);
        border-radius: 4px;
        padding: 4px;
        position: relative;
        background: rgba(15, 23, 42, 0.3);
    }
    .hud-container::before, .hud-container::after {
        content: "";
        position: absolute;
        width: 12px; height: 12px;
        border: 2px solid #0ea5e9;
    }
    .hud-container::before { top: -2px; left: -2px; border-right: 0; border-bottom: 0; }
    .hud-container::after { bottom: -2px; right: -2px; border-left: 0; border-top: 0; }

    /* ---- Premium High-Tech Glass Card ---- */
    .glass-card {
        background: rgba(15, 23, 42, 0.45);
        border: 1px solid rgba(14, 165, 233, 0.15);
        border-top: 1px solid rgba(255, 255, 255, 0.08); 
        border-radius: 2px; /* Sharper industrial look */
        padding: 22px;
        margin-bottom: 18px;
        backdrop-filter: blur(16px);
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.4);
        position: relative;
        overflow: hidden;
        transition: all 0.4s cubic-bezier(0.165, 0.84, 0.44, 1);
    }
    
    /* Technical corners */
    .glass-card::after {
        content: "";
        position: absolute;
        top: 0; right: 0;
        width: 25px; height: 25px;
        background: linear-gradient(135deg, transparent 50%, rgba(14, 165, 233, 0.1) 50%);
        pointer-events: none;
    }

    .glass-card:hover {
        border-color: rgba(14, 165, 233, 0.4);
        transform: translateY(-2px);
        box-shadow: 0 15px 50px rgba(0, 0, 0, 0.5), 0 0 25px rgba(14, 165, 233, 0.15);
        background: rgba(15, 23, 42, 0.55);
    }

    /* ---- Technical Typography ---- */
    .page-title {
        font-family: 'Orbitron', sans-serif;
        font-size: 34px;
        font-weight: 900;
        background: linear-gradient(135deg, #f8fafc 0%, #0ea5e9 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: 2px;
        margin-bottom: 2px;
        text-transform: uppercase;
    }
    .page-subtitle {
        color: rgba(148, 163, 184, 0.8);
        font-size: 13px;
        letter-spacing: 1.5px;
        margin-bottom: 28px;
        text-transform: uppercase;
        font-weight: 600;
        border-left: 4px solid #0ea5e9;
        padding-left: 12px;
    }

    .metric-label {
        color: #94a3b8;
        font-size: 10px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 2px;
        display: block;
        margin-bottom: 8px;
    }
    .metric-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 34px;
        font-weight: 800;
        line-height: 0.9;
    }

    /* ---- Glowing Effects ---- */
    .text-cyan { color: #22d3ee; filter: drop-shadow(0 0 10px rgba(34, 211, 238, 0.4)); }
    .text-green { color: #2dd4bf; filter: drop-shadow(0 0 10px rgba(45, 212, 191, 0.4)); }
    .text-amber { color: #fbbf24; filter: drop-shadow(0 0 10px rgba(251, 191, 36, 0.4)); }
    .text-red { color: #f43f5e; filter: drop-shadow(0 0 12px rgba(244, 63, 94, 0.4)); }
    .text-purple { color: #818cf8; filter: drop-shadow(0 0 10px rgba(129, 140, 248, 0.4)); }

    /* ---- HUD Badges ---- */
    .badge {
        padding: 5px 12px;
        border-radius: 2px;
        font-size: 9px;
        font-weight: 900;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(15, 23, 42, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    .badge::before { content: ""; width: 7px; height: 7px; border-radius: 1px; }
    
    .badge-ok { color: #2dd4bf; border-color: rgba(45, 212, 191, 0.3); }
    .badge-ok::before { background: #2dd4bf; box-shadow: 0 0 10px #2dd4bf; }
    
    .badge-warn { color: #fbbf24; border-color: rgba(251, 191, 36, 0.3); }
    .badge-warn::before { background: #fbbf24; }

    .badge-crit { 
        color: #f43f5e; border-color: rgba(244, 63, 94, 0.3);
        animation: badge-pulse 1.2s infinite;
    }
    .badge-crit::before { background: #f43f5e; box-shadow: 0 0 12px #f43f5e; }

    @keyframes badge-pulse {
        0%, 100% { background: rgba(244, 63, 94, 0.1); opacity: 1; }
        50% { background: rgba(244, 63, 94, 0.2); opacity: 0.8; }
    }

    /* ---- Section Headings ---- */
    .section-title {
        font-family: 'Orbitron', sans-serif;
        color: #f1f5f9;
        font-size: 15px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 2px;
        margin: 40px 0 20px 0;
        display: flex;
        align-items: center;
        gap: 16px;
    }
    .section-title::before {
        content: "["; color: #0ea5e9; font-size: 18px;
    }
    .section-title::after {
        content: "]"; color: #0ea5e9; font-size: 18px;
    }

    /* ---- Finance banner (Mission Center) ---- */
    .finance-banner {
        padding: 30px;
        text-align: center;
        backdrop-filter: blur(16px);
        margin: 20px 0;
        position: relative;
        overflow: hidden;
    }
    .finance-value {
        font-family: 'Orbitron', sans-serif;
        font-size: 48px;
        font-weight: 900;
        background: linear-gradient(135deg, #2dd4bf, #0ea5e9, #818cf8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-shadow: 0 10px 30px rgba(14, 165, 233, 0.2);
    }

    /* ---- Futuristic Pipeline ---- */
    .pipeline-node {
        background: rgba(15, 23, 42, 0.3);
        border: 1px solid rgba(14, 165, 233, 0.15);
        border-radius: 4px;
        padding: 16px;
        position: relative;
        transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
    }
    .pipeline-node::before {
        content: ""; position: absolute; top:0; left:0; width: 4px; height: 100%;
        background: rgba(14, 165, 233, 0.2);
    }
    .pipeline-node:hover { transform: scale(1.02); background: rgba(15, 23, 42, 0.5); }
    .pipeline-node.ok::before { background: #2dd4bf; box-shadow: 0 0 15px rgba(45, 212, 191, 0.4); }
    .pipeline-node.warn::before { background: #fbbf24; box-shadow: 0 0 15px rgba(251, 191, 36, 0.4); }
    .pipeline-node.crit::before { background: #f43f5e; box-shadow: 0 0 20px rgba(244, 63, 94, 0.5); }

    .pipeline-arrow { font-size: 20px; color: rgba(14, 165, 233, 0.3); }

    /* ---- Event Log Entry ---- */
    .log-entry {
        background: rgba(15, 23, 42, 0.4);
        border-left: 2px solid rgba(148, 163, 184, 0.2);
        padding: 10px 16px;
        margin-bottom: 8px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        border-radius: 0 6px 6px 0;
        transition: 0.2s;
    }
    .log-entry:hover { background: rgba(30, 41, 59, 0.5); border-left-width: 4px; }
    .log-entry.warning { border-left-color: #fbbf24; background: rgba(251, 191, 36, 0.05); }
    .log-entry.critical { border-left-color: #f43f5e; background: rgba(244, 63, 94, 0.05); }
    .log-entry.success { border-left-color: #2dd4bf; background: rgba(45, 212, 191, 0.05); }

    /* ---- Buttons (Hacker Look) ---- */
    .stButton > button {
        background: rgba(15, 23, 42, 0.6);
        color: #0ea5e9;
        border: 1px solid rgba(14, 165, 233, 0.3);
        border-radius: 4px;
        font-family: 'Orbitron', sans-serif;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        transition: all 0.3s;
    }
    .stButton > button:hover {
        background: #0ea5e9;
        color: #020617;
        box-shadow: 0 0 15px rgba(14, 165, 233, 0.4);
        border-color: #0ea5e9;
    }

    /* ---- Dataframe & Table Fixes ---- */
    .stDataFrame { border: 1px solid rgba(14, 165, 233, 0.1) !important; border-radius: 8px !important; }
    
    /* ---- Autopilot banner ---- */
    .ap-active-banner {
        background: rgba(45, 212, 191, 0.08);
        border: 1px solid rgba(45, 212, 191, 0.3);
        border-radius: 4px;
        padding: 12px 24px;
        margin-bottom: 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        position: relative;
    }
</style>
""", unsafe_allow_html=True)
