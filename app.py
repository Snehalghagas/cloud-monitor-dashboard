"""
Smart Cloud Monitoring & Alert System
======================================
A professional-grade dashboard for real-time system resource monitoring
with a simulated cloud server mode, smart alerting, and data persistence.

Author  : Senior Python Full-Stack Developer
Stack   : Streamlit · psutil · pandas · numpy · plotly
Purpose : Production-quality observability tool
"""

# ── Standard Library ──────────────────────────────────────────────────────────
import time
import math
import datetime
import os
from collections import deque

# ── Third-Party ───────────────────────────────────────────────────────────────
import streamlit as st
import psutil
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ═══════════════════════════════════════════════════════════════════════════════
#  CONSTANTS & CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════════════

LOG_FILE          = "cloud_metrics.csv"
MAX_HISTORY       = 120
ALERT_COOLDOWN_S  = 30
AUTOSCALE_CYCLES  = 3

METRIC_COLUMNS = [
    "timestamp", "cpu_pct", "mem_pct",
    "disk_pct", "net_sent_mb", "net_recv_mb",
    "mode",
]

# ── SVG Icon Library ──────────────────────────────────────────────────────────

ICONS = {
    "satellite": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/></svg>',
    "cpu": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v2M15 2v2M9 20v2M15 20v2M2 9h2M2 15h2M20 9h2M20 15h2"/></svg>',
    "memory": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2M12 12v3M8 12v3M16 12v3"/></svg>',
    "disk": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/></svg>',
    "network": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="6" height="6" rx="1"/><rect x="16" y="2" width="6" height="6" rx="1"/><rect x="9" y="16" width="6" height="6" rx="1"/><path d="M5 8v4h14V8M12 12v4"/></svg>',
    "alert": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "check": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    "zap": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    "monitor": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>',
    "logs": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
    "settings": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
    "download": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
    "server": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/></svg>',
}

# ═══════════════════════════════════════════════════════════════════════════════
#  STREAMLIT PAGE SETUP
# ═══════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title            = "CloudWatch Pro",
    page_icon             = "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>⬡</text></svg>",
    layout                = "wide",
    initial_sidebar_state = "expanded",
)

# ═══════════════════════════════════════════════════════════════════════════════
#  CUSTOM CSS
# ═══════════════════════════════════════════════════════════════════════════════

def inject_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@300;400;500;600&family=DM+Sans:wght@300;400;500;600&display=swap');

        :root {
            --bg-void:       #080c14;
            --bg-base:       #0b1120;
            --bg-surface:    #0f1829;
            --bg-raised:     #141f36;
            --bg-overlay:    #1a2844;
            --line:          rgba(99, 145, 255, 0.10);
            --line-bright:   rgba(99, 145, 255, 0.22);
            --cyan:          #4fc3f7;
            --cyan-dim:      rgba(79, 195, 247, 0.55);
            --green:         #69f0ae;
            --green-dim:     rgba(105, 240, 174, 0.55);
            --amber:         #ffca28;
            --amber-dim:     rgba(255, 202, 40, 0.55);
            --red:           #ef5350;
            --red-dim:       rgba(239, 83, 80, 0.55);
            --violet:        #b39ddb;
            --pink:          #f48fb1;
            --text-hi:       #e8edf5;
            --text-mid:      #8a9bbf;
            --text-lo:       #4a5a7a;
            --mono:          'IBM Plex Mono', monospace;
            --sans:          'DM Sans', sans-serif;
            --radius:        6px;
            --radius-lg:     10px;
        }

        html, body, [class*="css"] {
            font-family: var(--sans) !important;
            background-color: var(--bg-void) !important;
            color: var(--text-hi) !important;
        }

        .stApp {
            background:
                radial-gradient(ellipse 80% 40% at 15% 0%, rgba(15,30,70,0.7) 0%, transparent 60%),
                radial-gradient(ellipse 50% 30% at 85% 100%, rgba(10,25,55,0.5) 0%, transparent 60%),
                var(--bg-void) !important;
        }

        [data-testid="stSidebar"] {
            background: var(--bg-base) !important;
            border-right: 1px solid var(--line-bright) !important;
        }
        [data-testid="stSidebar"] * { color: var(--text-hi) !important; }
        [data-testid="stSidebarContent"] { padding-top: 1.5rem; }

        [data-testid="metric-container"] {
            background: var(--bg-surface);
            border: 1px solid var(--line);
            border-top: 1px solid var(--line-bright);
            border-radius: var(--radius-lg);
            padding: 18px 20px;
            transition: border-color 0.2s ease, transform 0.15s ease;
        }
        [data-testid="metric-container"]:hover {
            border-color: var(--line-bright);
            transform: translateY(-1px);
        }
        [data-testid="stMetricLabel"] {
            color: var(--text-lo) !important;
            font-family: var(--mono) !important;
            font-size: 0.68rem !important;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            font-weight: 500;
        }
        [data-testid="stMetricValue"] {
            color: var(--cyan) !important;
            font-family: var(--mono) !important;
            font-size: 1.85rem !important;
            font-weight: 600;
            letter-spacing: -0.02em;
        }
        [data-testid="stMetricDelta"] {
            font-family: var(--mono) !important;
            font-size: 0.75rem !important;
        }

        .stTabs [data-baseweb="tab-list"] {
            background: var(--bg-surface);
            border-radius: var(--radius-lg) var(--radius-lg) 0 0;
            gap: 2px;
            padding: 4px;
            border: 1px solid var(--line);
            border-bottom: none;
        }
        .stTabs [data-baseweb="tab"] {
            background: transparent;
            color: var(--text-lo) !important;
            border-radius: var(--radius);
            padding: 7px 18px;
            font-family: var(--mono) !important;
            font-size: 0.78rem;
            font-weight: 500;
            letter-spacing: 0.04em;
            border: 1px solid transparent !important;
        }
        .stTabs [aria-selected="true"] {
            background: var(--bg-raised) !important;
            color: var(--cyan) !important;
            border-color: var(--line-bright) !important;
        }
        .stTabs [data-baseweb="tab-panel"] {
            background: var(--bg-surface);
            border: 1px solid var(--line);
            border-top: none;
            border-radius: 0 0 var(--radius-lg) var(--radius-lg);
            padding: 20px;
        }

        .stButton > button {
            background: var(--bg-raised);
            border: 1px solid var(--line-bright);
            color: var(--text-hi);
            border-radius: var(--radius);
            font-family: var(--mono);
            font-size: 0.78rem;
            letter-spacing: 0.04em;
            padding: 7px 16px;
            transition: all 0.15s ease;
        }
        .stButton > button:hover {
            background: var(--bg-overlay);
            border-color: var(--cyan);
            color: var(--cyan);
        }

        .stSlider > div > div > div > div { background: var(--cyan) !important; }
        .stSlider [data-testid="stThumbValue"] {
            font-family: var(--mono) !important;
            font-size: 0.72rem !important;
            background: var(--bg-overlay) !important;
            color: var(--cyan) !important;
            border: 1px solid var(--line-bright) !important;
        }

        .stSelectbox > div > div {
            background: var(--bg-surface) !important;
            border-color: var(--line-bright) !important;
            border-radius: var(--radius) !important;
            font-family: var(--mono) !important;
            font-size: 0.82rem !important;
        }

        .streamlit-expanderHeader {
            background: var(--bg-raised) !important;
            border: 1px solid var(--line) !important;
            border-radius: var(--radius) !important;
            font-family: var(--mono) !important;
            font-size: 0.78rem !important;
            color: var(--text-mid) !important;
        }
        .streamlit-expanderContent {
            background: var(--bg-surface) !important;
            border: 1px solid var(--line) !important;
            border-top: none !important;
        }

        .stDataFrame { border: 1px solid var(--line) !important; border-radius: var(--radius-lg); overflow: hidden; }
        [data-testid="stDataFrameResizable"] { font-family: var(--mono) !important; font-size: 0.76rem !important; }

        hr { border-color: var(--line) !important; }

        .alert-critical {
            background: linear-gradient(90deg, rgba(239,83,80,0.10) 0%, rgba(239,83,80,0.03) 100%);
            border-left: 3px solid var(--red);
            border-radius: 0 var(--radius) var(--radius) 0;
            padding: 9px 14px;
            margin: 5px 0;
            font-family: var(--mono);
            font-size: 0.76rem;
            color: var(--text-hi);
            animation: pulse-border 2s ease-in-out infinite;
        }
        .alert-warning {
            background: linear-gradient(90deg, rgba(255,202,40,0.08) 0%, rgba(255,202,40,0.02) 100%);
            border-left: 3px solid var(--amber);
            border-radius: 0 var(--radius) var(--radius) 0;
            padding: 9px 14px;
            margin: 5px 0;
            font-family: var(--mono);
            font-size: 0.76rem;
            color: var(--text-hi);
        }
        .alert-ok {
            background: linear-gradient(90deg, rgba(105,240,174,0.07) 0%, rgba(105,240,174,0.02) 100%);
            border-left: 3px solid var(--green);
            border-radius: 0 var(--radius) var(--radius) 0;
            padding: 9px 14px;
            margin: 5px 0;
            font-family: var(--mono);
            font-size: 0.76rem;
            color: var(--green);
        }

        .scale-badge {
            background: linear-gradient(90deg, rgba(179,157,219,0.12), rgba(179,157,219,0.04));
            border: 1px solid rgba(179,157,219,0.3);
            border-radius: 4px;
            padding: 5px 10px;
            font-size: 0.70rem;
            font-family: var(--mono);
            color: var(--violet);
            display: block;
            margin: 4px 0;
        }

        .section-label {
            font-family: var(--mono);
            font-size: 0.64rem;
            color: var(--text-lo);
            letter-spacing: 0.16em;
            text-transform: uppercase;
            margin: 14px 0 8px 0;
            padding-bottom: 5px;
            border-bottom: 1px solid var(--line);
        }

        .status-dot {
            display: inline-block;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: var(--green);
            box-shadow: 0 0 8px var(--green);
            animation: blink 2s ease-in-out infinite;
            margin-right: 6px;
            vertical-align: middle;
        }
        .status-dot.warn { background: var(--amber); box-shadow: 0 0 8px var(--amber); }
        .status-dot.crit { background: var(--red);   box-shadow: 0 0 8px var(--red);   animation: blink 0.8s ease-in-out infinite; }

        .page-title {
            font-family: var(--mono);
            font-size: 1.35rem;
            font-weight: 600;
            color: var(--text-hi);
            letter-spacing: 0.03em;
            margin: 0;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .page-title svg { color: var(--cyan); flex-shrink: 0; }
        .page-subtitle {
            font-family: var(--mono);
            font-size: 0.65rem;
            color: var(--text-lo);
            letter-spacing: 0.18em;
            text-transform: uppercase;
            margin: 4px 0 18px 0;
        }
        .title-accent { color: var(--cyan); }

        .info-table {
            width: 100%;
            border-collapse: collapse;
            font-family: var(--mono);
            font-size: 0.78rem;
        }
        .info-table th {
            text-align: left;
            color: var(--text-lo);
            font-size: 0.65rem;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            padding: 8px 12px;
            border-bottom: 1px solid var(--line);
        }
        .info-table td {
            padding: 8px 12px;
            color: var(--text-hi);
            border-bottom: 1px solid var(--line);
        }
        .info-table tr:last-child td { border-bottom: none; }
        .info-table td:first-child { color: var(--text-mid); }
        .code-val {
            font-family: var(--mono);
            background: var(--bg-overlay);
            padding: 2px 7px;
            border-radius: 3px;
            color: var(--cyan);
            font-size: 0.76rem;
        }

        @keyframes blink {
            0%, 100% { opacity: 1; }
            50%       { opacity: 0.3; }
        }
        @keyframes pulse-border {
            0%, 100% { border-left-color: var(--red); }
            50%       { border-left-color: var(--red-dim); }
        }

        .sidebar-logo {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 4px;
        }
        .sidebar-logo-icon {
            width: 34px;
            height: 34px;
            background: linear-gradient(135deg, rgba(79,195,247,0.15), rgba(79,195,247,0.05));
            border: 1px solid rgba(79,195,247,0.3);
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--cyan);
            flex-shrink: 0;
        }
        .sidebar-logo-text {
            font-family: var(--mono);
            font-size: 0.95rem;
            font-weight: 600;
            color: var(--text-hi);
            letter-spacing: 0.04em;
        }
        .sidebar-logo-sub {
            font-family: var(--mono);
            font-size: 0.58rem;
            color: var(--text-lo);
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }

        .stDownloadButton > button {
            background: var(--bg-raised);
            border: 1px solid var(--line-bright);
            color: var(--cyan);
            border-radius: var(--radius);
            font-family: var(--mono);
            font-size: 0.78rem;
            letter-spacing: 0.04em;
            transition: all 0.15s ease;
        }
        .stDownloadButton > button:hover {
            background: var(--bg-overlay);
            border-color: var(--cyan);
        }

        .threshold-card {
            background: var(--bg-surface);
            border: 1px solid var(--line);
            border-radius: var(--radius-lg);
            padding: 16px 20px;
            margin-bottom: 12px;
        }
        .threshold-card-header {
            font-family: var(--mono);
            font-size: 0.70rem;
            color: var(--text-lo);
            letter-spacing: 0.14em;
            text-transform: uppercase;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

# ═══════════════════════════════════════════════════════════════════════════════
#  SESSION STATE INITIALISATION
# ═══════════════════════════════════════════════════════════════════════════════

def init_state() -> None:
    defaults = {
        "history":         deque(maxlen=MAX_HISTORY),
        "alert_log":       [],
        "last_alert_time": {},
        "high_cpu_streak": 0,
        "scaling_events":  [],
        "sim_tick":        0,
        "sim_net_walk":    50.0,
        # Persisted config values (populated after first sidebar render)
        "_mode":           "Simulated Cloud Server",
        "_interval":       2,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 1 – DATA COLLECTION
# ═══════════════════════════════════════════════════════════════════════════════

def get_metrics(mode: str) -> dict:
    now = datetime.datetime.now()

    if mode == "Live System":
        cpu  = psutil.cpu_percent(interval=None)
        mem  = psutil.virtual_memory().percent
        disk = psutil.disk_usage("/").percent
        net  = psutil.net_io_counters()
        sent = round(net.bytes_sent / 1_048_576, 2)
        recv = round(net.bytes_recv / 1_048_576, 2)

    else:
        tick = st.session_state.sim_tick
        st.session_state.sim_tick += 1

        cpu_base  = 47.5 + 27.5 * math.sin(tick * 0.08)
        cpu_noise = np.random.normal(0, 4)
        cpu_spike = 20 if (tick % 60 == 0) else 0
        cpu       = float(np.clip(cpu_base + cpu_noise + cpu_spike, 0, 99))

        mem  = float(np.clip(50 + 20 * math.sin(tick * 0.03) + np.random.normal(0, 2), 20, 95))
        disk = float(np.clip(40 + (tick * 0.01) + np.random.normal(0, 0.5), 30, 95))

        walk = st.session_state.sim_net_walk
        walk += np.random.normal(0, 3)
        walk  = float(np.clip(walk, 1, 150))
        st.session_state.sim_net_walk = walk
        sent = round(walk * 0.6, 2)
        recv = round(walk * 1.1, 2)

    return {
        "timestamp":   now,
        "cpu_pct":     round(cpu,  1),
        "mem_pct":     round(mem,  1),
        "disk_pct":    round(disk, 1),
        "net_sent_mb": sent,
        "net_recv_mb": recv,
        "mode":        mode,
    }

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 2 – ALERT ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

def check_alerts(
    metrics:   dict,
    cpu_warn:  float, cpu_crit:  float,
    mem_warn:  float, mem_crit:  float,
    disk_warn: float, disk_crit: float,
) -> list:
    now    = time.time()
    alerts = []

    def _should_fire(key: str) -> bool:
        last = st.session_state.last_alert_time.get(key, 0)
        if now - last >= ALERT_COOLDOWN_S:
            st.session_state.last_alert_time[key] = now
            return True
        return False

    if metrics["cpu_pct"] >= cpu_crit:
        if _should_fire("cpu_crit"):
            alerts.append({"metric": "CPU", "level": "CRITICAL",
                           "value": metrics["cpu_pct"], "threshold": cpu_crit,
                           "message": f"CPU CRITICAL  {metrics['cpu_pct']}% >= {cpu_crit}%"})
    elif metrics["cpu_pct"] >= cpu_warn:
        if _should_fire("cpu_warn"):
            alerts.append({"metric": "CPU", "level": "WARNING",
                           "value": metrics["cpu_pct"], "threshold": cpu_warn,
                           "message": f"CPU WARNING   {metrics['cpu_pct']}% >= {cpu_warn}%"})

    if metrics["cpu_pct"] >= cpu_crit:
        st.session_state.high_cpu_streak += 1
    else:
        st.session_state.high_cpu_streak = 0

    if st.session_state.high_cpu_streak >= AUTOSCALE_CYCLES:
        if st.session_state.high_cpu_streak == AUTOSCALE_CYCLES:
            st.session_state.scaling_events.append(
                f"{datetime.datetime.now().strftime('%H:%M:%S')}  "
                f"NEW INSTANCE PROVISIONED  "
                f"CPU {metrics['cpu_pct']}% for {AUTOSCALE_CYCLES} cycles"
            )

    if metrics["mem_pct"] >= mem_crit:
        if _should_fire("mem_crit"):
            alerts.append({"metric": "Memory", "level": "CRITICAL",
                           "value": metrics["mem_pct"], "threshold": mem_crit,
                           "message": f"MEM CRITICAL  {metrics['mem_pct']}% >= {mem_crit}%"})
    elif metrics["mem_pct"] >= mem_warn:
        if _should_fire("mem_warn"):
            alerts.append({"metric": "Memory", "level": "WARNING",
                           "value": metrics["mem_pct"], "threshold": mem_warn,
                           "message": f"MEM WARNING   {metrics['mem_pct']}% >= {mem_warn}%"})

    if metrics["disk_pct"] >= disk_crit:
        if _should_fire("disk_crit"):
            alerts.append({"metric": "Disk", "level": "CRITICAL",
                           "value": metrics["disk_pct"], "threshold": disk_crit,
                           "message": f"DISK CRITICAL  {metrics['disk_pct']}% >= {disk_crit}%"})
    elif metrics["disk_pct"] >= disk_warn:
        if _should_fire("disk_warn"):
            alerts.append({"metric": "Disk", "level": "WARNING",
                           "value": metrics["disk_pct"], "threshold": disk_warn,
                           "message": f"DISK WARNING   {metrics['disk_pct']}% >= {disk_warn}%"})

    for alert in alerts:
        st.session_state.alert_log.append(
            {**alert, "timestamp": datetime.datetime.now().isoformat()}
        )

    return alerts

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 3 – DATA PERSISTENCE
# ═══════════════════════════════════════════════════════════════════════════════

def save_logs(metrics: dict) -> None:
    row = pd.DataFrame([{
        "timestamp":   metrics["timestamp"].isoformat(),
        "cpu_pct":     metrics["cpu_pct"],
        "mem_pct":     metrics["mem_pct"],
        "disk_pct":    metrics["disk_pct"],
        "net_sent_mb": metrics["net_sent_mb"],
        "net_recv_mb": metrics["net_recv_mb"],
        "mode":        metrics["mode"],
    }])
    write_header = not os.path.exists(LOG_FILE)
    row.to_csv(LOG_FILE, mode="a", header=write_header, index=False)

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 4 – PLOTLY CHART BUILDERS
# ═══════════════════════════════════════════════════════════════════════════════

_BASE_LAYOUT = dict(
    paper_bgcolor = "rgba(0,0,0,0)",
    plot_bgcolor  = "rgba(11,17,32,0.7)",
    font          = dict(color="#8a9bbf", family="IBM Plex Mono"),
    margin        = dict(l=8, r=8, t=34, b=8),
    xaxis         = dict(
        gridcolor     = "rgba(99,145,255,0.07)",
        showgrid      = True,
        zeroline      = False,
        tickfont      = dict(size=10),
        linecolor     = "rgba(99,145,255,0.15)",
        showline      = True,
    ),
    yaxis         = dict(
        gridcolor     = "rgba(99,145,255,0.07)",
        showgrid      = True,
        zeroline      = False,
        tickfont      = dict(size=10),
        linecolor     = "rgba(99,145,255,0.15)",
        showline      = True,
    ),
    legend        = dict(
        bgcolor     = "rgba(0,0,0,0)",
        borderwidth = 0,
        font        = dict(size=10),
    ),
    title         = dict(font=dict(size=12, color="#8a9bbf"), x=0.01, xanchor="left"),
)

def _threshold_line(y_val: float, color: str) -> dict:
    return dict(
        type="line", x0=0, x1=1, xref="paper",
        y0=y_val, y1=y_val, yref="y",
        line=dict(color=color, width=1, dash="dot"),
    )

def _threshold_label(y_val: float, label: str, color: str) -> dict:
    return dict(
        xref="paper", yref="y",
        x=0.99, y=y_val + 2,
        text=label,
        showarrow=False,
        font=dict(size=9, color=color, family="IBM Plex Mono"),
        xanchor="right",
    )

def build_cpu_chart(df: pd.DataFrame, warn: float, crit: float) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["cpu_pct"],
        mode="lines", name="CPU %",
        line=dict(color="#4fc3f7", width=1.8),
        fill="tozeroy",
        fillcolor="rgba(79,195,247,0.05)",
    ))
    layout = {**_BASE_LAYOUT,
              "title": {"text": "CPU UTILISATION (%)", "font": dict(size=11, color="#8a9bbf"), "x": 0.01},
              "yaxis_range": [0, 105],
              "shapes": [_threshold_line(warn, "#ffca28"), _threshold_line(crit, "#ef5350")],
              "annotations": [
                  _threshold_label(warn, f"WARN {warn}%", "#ffca28"),
                  _threshold_label(crit, f"CRIT {crit}%", "#ef5350"),
              ]}
    fig.update_layout(**layout)
    return fig

def build_memory_chart(df: pd.DataFrame, warn: float, crit: float) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["mem_pct"],
        mode="lines", name="Memory %",
        line=dict(color="#69f0ae", width=1.8),
        fill="tozeroy",
        fillcolor="rgba(105,240,174,0.05)",
    ))
    layout = {**_BASE_LAYOUT,
              "title": {"text": "MEMORY UTILISATION (%)", "font": dict(size=11, color="#8a9bbf"), "x": 0.01},
              "yaxis_range": [0, 105],
              "shapes": [_threshold_line(warn, "#ffca28"), _threshold_line(crit, "#ef5350")],
              "annotations": [
                  _threshold_label(warn, f"WARN {warn}%", "#ffca28"),
                  _threshold_label(crit, f"CRIT {crit}%", "#ef5350"),
              ]}
    fig.update_layout(**layout)
    return fig

def build_network_chart(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["net_sent_mb"],
        mode="lines", name="Sent (MB)",
        line=dict(color="#b39ddb", width=1.8),
        fill="tozeroy",
        fillcolor="rgba(179,157,219,0.04)",
    ))
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["net_recv_mb"],
        mode="lines", name="Recv (MB)",
        line=dict(color="#f48fb1", width=1.8),
        fill="tozeroy",
        fillcolor="rgba(244,143,177,0.04)",
    ))
    layout = {**_BASE_LAYOUT,
              "title": {"text": "NETWORK THROUGHPUT (MB)", "font": dict(size=11, color="#8a9bbf"), "x": 0.01}}
    fig.update_layout(**layout)
    return fig

def build_disk_gauge(disk_pct: float) -> go.Figure:
    color = "#ef5350" if disk_pct > 85 else "#ffca28" if disk_pct > 70 else "#69f0ae"
    fig = go.Figure(go.Indicator(
        mode  = "gauge+number+delta",
        value = disk_pct,
        delta = {"reference": 70, "increasing": {"color": "#ef5350"}, "decreasing": {"color": "#69f0ae"}},
        gauge = {
            "axis":    {"range": [0, 100], "tickcolor": "#4a5a7a", "tickfont": {"size": 9, "family": "IBM Plex Mono"}},
            "bar":     {"color": color, "thickness": 0.22},
            "bgcolor": "rgba(11,17,32,0.5)",
            "borderwidth": 0,
            "steps": [
                {"range": [0,  70], "color": "rgba(105,240,174,0.04)"},
                {"range": [70, 85], "color": "rgba(255,202,40,0.07)"},
                {"range": [85,100], "color": "rgba(239,83,80,0.10)"},
            ],
            "threshold": {"line": {"color": "#ef5350", "width": 2}, "value": 85},
        },
        number = {
            "suffix": "%",
            "font":   {"color": color, "family": "IBM Plex Mono", "size": 32},
        },
        title  = {"text": "DISK USAGE", "font": {"color": "#4a5a7a", "size": 11, "family": "IBM Plex Mono"}},
    ))
    fig.update_layout(
        paper_bgcolor = "rgba(0,0,0,0)",
        margin        = dict(l=16, r=16, t=30, b=10),
        height        = 220,
    )
    return fig

def build_history_overview(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        subplot_titles=("CPU %", "MEMORY %", "DISK %", "NETWORK MB"),
        vertical_spacing=0.06,
    )
    series = [
        ("cpu_pct",     "#4fc3f7", 1),
        ("mem_pct",     "#69f0ae", 2),
        ("disk_pct",    "#ffca28", 3),
        ("net_recv_mb", "#b39ddb", 4),
    ]
    for col, color, row in series:
        fig.add_trace(
            go.Scatter(
                x=df["timestamp"], y=df[col],
                mode="lines",
                line=dict(color=color, width=1.5),
                name=col,
                fill="tozeroy",
                fillcolor=f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.04)",
            ),
            row=row, col=1,
        )
    fig.update_layout(
        paper_bgcolor = "rgba(0,0,0,0)",
        plot_bgcolor  = "rgba(11,17,32,0.7)",
        font          = dict(color="#8a9bbf", family="IBM Plex Mono", size=10),
        height        = 560,
        showlegend    = False,
        margin        = dict(l=8, r=8, t=40, b=8),
    )
    for i in range(1, 5):
        fig.update_xaxes(gridcolor="rgba(99,145,255,0.07)", linecolor="rgba(99,145,255,0.15)", showline=True, row=i, col=1)
        fig.update_yaxes(gridcolor="rgba(99,145,255,0.07)", linecolor="rgba(99,145,255,0.15)", showline=True, row=i, col=1)
    for ann in fig.layout.annotations:
        ann.font.size   = 10
        ann.font.color  = "#4a5a7a"
        ann.font.family = "IBM Plex Mono"
    return fig

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 5 – SIDEBAR BUILDER
# ═══════════════════════════════════════════════════════════════════════════════

def render_sidebar(active_alerts: list) -> dict:
    with st.sidebar:
        st.markdown(
            f'''
            <div class="sidebar-logo">
                <div class="sidebar-logo-icon">{ICONS["satellite"]}</div>
                <div>
                    <div class="sidebar-logo-text">CLOUD<span style="color:var(--cyan)">WATCH</span></div>
                    <div class="sidebar-logo-sub">Observability Platform v2.0</div>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )
        st.divider()

        st.markdown('<div class="section-label">Monitoring Mode</div>', unsafe_allow_html=True)
        mode = st.selectbox(
            label            = "mode",
            options          = ["Simulated Cloud Server", "Live System"],
            label_visibility = "collapsed",
            key              = "sb_mode",
            help             = "Simulated: sine-wave + random-walk engine. Live: real psutil hardware metrics.",
        )

        st.markdown('<div class="section-label">Refresh Interval</div>', unsafe_allow_html=True)
        interval = st.slider(
            label            = "Update interval (seconds)",
            min_value        = 1, max_value = 10, value = 2, step = 1,
            label_visibility = "collapsed",
            key              = "sb_interval",
        )
        st.markdown(
            f'<span style="font-family:var(--mono);font-size:0.70rem;color:var(--text-lo);">'
            f'Polling every <span style="color:var(--cyan)">{interval}s</span></span>',
            unsafe_allow_html=True,
        )
        st.divider()

        st.markdown('<div class="section-label">Alert Thresholds</div>', unsafe_allow_html=True)

        # ── FIX: plain text labels only — st.expander does not render HTML/SVG ──
        with st.expander("CPU", expanded=True):
            cpu_warn = st.slider("Warning (%)",  40, 90, 70, key="cpu_w")
            cpu_crit = st.slider("Critical (%)", 50, 99, 85, key="cpu_c")

        with st.expander("Memory"):
            mem_warn = st.slider("Warning (%)",  40, 90, 75, key="mem_w")
            mem_crit = st.slider("Critical (%)", 50, 99, 90, key="mem_c")

        with st.expander("Disk"):
            disk_warn = st.slider("Warning (%)",  40, 90, 70, key="disk_w")
            disk_crit = st.slider("Critical (%)", 50, 99, 85, key="disk_c")

        st.divider()

        st.markdown('<div class="section-label">Active Alerts</div>', unsafe_allow_html=True)
        if not active_alerts:
            st.markdown(
                f'<div class="alert-ok">'
                f'<span class="status-dot"></span>'
                f'All systems nominal</div>',
                unsafe_allow_html=True,
            )
        else:
            for a in active_alerts:
                cls     = "alert-critical" if a["level"] == "CRITICAL" else "alert-warning"
                dot_cls = "crit" if a["level"] == "CRITICAL" else "warn"
                st.markdown(
                    f'<div class="{cls}">'
                    f'<span class="status-dot {dot_cls}"></span>'
                    f'{a["message"]}</div>',
                    unsafe_allow_html=True,
                )

        st.divider()

        st.markdown('<div class="section-label">Auto-Scaling Log</div>', unsafe_allow_html=True)
        if not st.session_state.scaling_events:
            st.markdown(
                '<span style="font-family:var(--mono);font-size:0.70rem;color:var(--text-lo);">'
                'No scaling events yet</span>',
                unsafe_allow_html=True,
            )
        else:
            for ev in st.session_state.scaling_events[-5:]:
                st.markdown(
                    f'<div class="scale-badge">{ICONS["zap"]} {ev}</div>',
                    unsafe_allow_html=True,
                )

    return dict(
        mode=mode, interval=interval,
        cpu_warn=cpu_warn,   cpu_crit=cpu_crit,
        mem_warn=mem_warn,   mem_crit=mem_crit,
        disk_warn=disk_warn, disk_crit=disk_crit,
    )

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 6 – LIVE DASHBOARD RENDERER
# ═══════════════════════════════════════════════════════════════════════════════

def render_dashboard(
    metrics:      dict,
    df:           pd.DataFrame,
    cfg:          dict,
    placeholders: dict,
) -> None:
    prev = list(st.session_state.history)[-2] if len(st.session_state.history) > 1 else metrics

    with placeholders["kpis"].container():
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric(label="CPU",      value=f"{metrics['cpu_pct']} %",      delta=f"{metrics['cpu_pct'] - prev['cpu_pct']:+.1f}%")
        c2.metric(label="MEMORY",   value=f"{metrics['mem_pct']} %",      delta=f"{metrics['mem_pct'] - prev['mem_pct']:+.1f}%")
        c3.metric(label="DISK",     value=f"{metrics['disk_pct']} %",     delta=f"{metrics['disk_pct'] - prev['disk_pct']:+.1f}%")
        c4.metric(label="NET SENT", value=f"{metrics['net_sent_mb']} MB")
        c5.metric(label="NET RECV", value=f"{metrics['net_recv_mb']} MB")

    with placeholders["charts_top"].container():
        col_left, col_right = st.columns(2)
        col_left.plotly_chart(
            build_cpu_chart(df, cfg["cpu_warn"], cfg["cpu_crit"]),
            use_container_width=True, config={"displayModeBar": False},
        )
        col_right.plotly_chart(
            build_memory_chart(df, cfg["mem_warn"], cfg["mem_crit"]),
            use_container_width=True, config={"displayModeBar": False},
        )

    with placeholders["charts_bot"].container():
        col_net, col_disk = st.columns([2, 1])
        col_net.plotly_chart(
            build_network_chart(df),
            use_container_width=True, config={"displayModeBar": False},
        )
        col_disk.plotly_chart(
            build_disk_gauge(metrics["disk_pct"]),
            use_container_width=True, config={"displayModeBar": False},
        )

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 7 – HISTORICAL LOGS TAB
# ═══════════════════════════════════════════════════════════════════════════════

def render_logs_tab() -> None:
    st.markdown(
        f'<div class="section-label">{ICONS["logs"]} Historical Metrics Log</div>',
        unsafe_allow_html=True,
    )

    if not os.path.exists(LOG_FILE):
        st.info("No log file found. Start monitoring to generate data.", icon=None)
        return

    df_full = pd.read_csv(LOG_FILE, parse_dates=["timestamp"])
    df_full = df_full.sort_values("timestamp").reset_index(drop=True)

    col_stat1, col_stat2, col_stat3 = st.columns(3)
    col_stat1.metric("Total Rows",   f"{len(df_full):,}")
    col_stat2.metric("Avg CPU %",    f"{df_full['cpu_pct'].mean():.1f}%")
    col_stat3.metric("Avg Memory %", f"{df_full['mem_pct'].mean():.1f}%")

    st.markdown("<br>", unsafe_allow_html=True)
    st.plotly_chart(build_history_overview(df_full), use_container_width=True)

    with st.expander("Raw Data Table (last 200 rows)"):
        st.dataframe(
            df_full.tail(200).style.background_gradient(
                subset=["cpu_pct", "mem_pct", "disk_pct"],
                cmap="RdYlGn_r", vmin=0, vmax=100,
            ),
            use_container_width=True,
        )

    st.download_button(
        label     = "Download CSV",
        data      = df_full.to_csv(index=False).encode("utf-8"),
        file_name = LOG_FILE,
        mime      = "text/csv",
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="section-label">{ICONS["alert"]} Alert History — Current Session</div>',
        unsafe_allow_html=True,
    )
    if st.session_state.alert_log:
        df_alerts = pd.DataFrame(st.session_state.alert_log)
        st.dataframe(df_alerts, use_container_width=True)
    else:
        st.markdown(
            '<div class="alert-ok"><span class="status-dot"></span>No alerts fired this session.</div>',
            unsafe_allow_html=True,
        )

# ═══════════════════════════════════════════════════════════════════════════════
#  MODULE 8 – ALERT SETTINGS TAB
# ═══════════════════════════════════════════════════════════════════════════════

def render_alert_settings_tab(cfg: dict) -> None:
    st.markdown(
        f'<div class="section-label">{ICONS["settings"]} Current Threshold Configuration</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(
            f'''
            <div class="threshold-card">
                <div class="threshold-card-header">{ICONS["cpu"]} CPU</div>
                <div style="font-family:var(--mono);font-size:0.82rem;color:var(--text-mid);margin-bottom:6px;">
                    Warning <span class="code-val">{cfg["cpu_warn"]}%</span>
                </div>
                <div style="font-family:var(--mono);font-size:0.82rem;color:var(--text-mid);">
                    Critical <span class="code-val">{cfg["cpu_crit"]}%</span>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'''
            <div class="threshold-card">
                <div class="threshold-card-header">{ICONS["memory"]} MEMORY</div>
                <div style="font-family:var(--mono);font-size:0.82rem;color:var(--text-mid);margin-bottom:6px;">
                    Warning <span class="code-val">{cfg["mem_warn"]}%</span>
                </div>
                <div style="font-family:var(--mono);font-size:0.82rem;color:var(--text-mid);">
                    Critical <span class="code-val">{cfg["mem_crit"]}%</span>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'''
            <div class="threshold-card">
                <div class="threshold-card-header">{ICONS["disk"]} DISK</div>
                <div style="font-family:var(--mono);font-size:0.82rem;color:var(--text-mid);margin-bottom:6px;">
                    Warning <span class="code-val">{cfg["disk_warn"]}%</span>
                </div>
                <div style="font-family:var(--mono);font-size:0.82rem;color:var(--text-mid);">
                    Critical <span class="code-val">{cfg["disk_crit"]}%</span>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="section-label">{ICONS["settings"]} Alerting System — Mechanics</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'''
        <table class="info-table">
            <thead>
                <tr><th>Parameter</th><th>Value</th><th>Description</th></tr>
            </thead>
            <tbody>
                <tr>
                    <td>Cooldown Period</td>
                    <td><span class="code-val">{ALERT_COOLDOWN_S}s</span></td>
                    <td>Minimum gap before the same alert re-fires</td>
                </tr>
                <tr>
                    <td>Auto-Scale Trigger</td>
                    <td><span class="code-val">{AUTOSCALE_CYCLES} cycles</span></td>
                    <td>Consecutive CPU &ge; Critical ticks before provisioning</td>
                </tr>
                <tr>
                    <td>Rolling Window</td>
                    <td><span class="code-val">{MAX_HISTORY} pts</span></td>
                    <td>In-memory chart history via deque(maxlen=N)</td>
                </tr>
                <tr>
                    <td>Alert Log Retention</td>
                    <td><span class="code-val">Session</span></td>
                    <td>Stored in st.session_state; not written to CSV</td>
                </tr>
                <tr>
                    <td>Metric Log</td>
                    <td><span class="code-val">{LOG_FILE}</span></td>
                    <td>Append-mode CSV; survives app restarts</td>
                </tr>
            </tbody>
        </table>
        ''',
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f'<div class="section-label">{ICONS["zap"]} Scaling Events — Full Log</div>',
        unsafe_allow_html=True,
    )
    if st.session_state.scaling_events:
        for ev in st.session_state.scaling_events:
            st.markdown(
                f'<div class="scale-badge">{ICONS["server"]} {ev}</div>',
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            '<span style="font-family:var(--mono);font-size:0.76rem;color:var(--text-lo);">'
            'No scaling events triggered yet.</span>',
            unsafe_allow_html=True,
        )

# ═══════════════════════════════════════════════════════════════════════════════
#  ENTRYPOINT – MAIN CONTROL LOOP
# ═══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    inject_css()
    init_state()

    st.markdown(
        f'''
        <div class="page-title">
            {ICONS["satellite"]}
            CLOUD<span class="title-accent">WATCH</span> PRO
        </div>
        <div class="page-subtitle">Real-Time Infrastructure Observability Platform</div>
        ''',
        unsafe_allow_html=True,
    )

    tab_live, tab_logs, tab_alerts = st.tabs([
        "Live Dashboard",
        "Historical Logs",
        "Alert Settings",
    ])

    with tab_live:
        placeholders = {
            "kpis":       st.empty(),
            "charts_top": st.empty(),
            "charts_bot": st.empty(),
        }

    prev_mode = st.session_state["_mode"]

    metrics = get_metrics(prev_mode)
    st.session_state.history.append(metrics)
    save_logs(metrics)

    df = pd.DataFrame(list(st.session_state.history))

    active_alerts = check_alerts(
        metrics,
        st.session_state.get("cpu_w",  70),
        st.session_state.get("cpu_c",  85),
        st.session_state.get("mem_w",  75),
        st.session_state.get("mem_c",  90),
        st.session_state.get("disk_w", 70),
        st.session_state.get("disk_c", 85),
    )

    cfg = render_sidebar(active_alerts=active_alerts)

    st.session_state["_mode"]     = cfg["mode"]
    st.session_state["_interval"] = cfg["interval"]

    with tab_live:
        render_dashboard(metrics, df, cfg, placeholders)

    with tab_logs:
        render_logs_tab()

    with tab_alerts:
        render_alert_settings_tab(cfg)

    time.sleep(cfg["interval"])
    st.rerun()


if __name__ == "__main__":
    main()