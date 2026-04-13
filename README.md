# CloudWatch Pro

**Smart Cloud Monitoring & Alert System**  
A production-grade observability dashboard built with Streamlit, psutil, pandas, numpy, and Plotly.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

The dashboard opens automatically at `http://localhost:8501`.

---

## Architecture

| Module | Function | Responsibility |
|--------|----------|----------------|
| 1 | `get_metrics()` | Collects real (psutil) or simulated metrics |
| 2 | `check_alerts()` | Threshold evaluation + cooldown + auto-scale |
| 3 | `save_logs()` | Append-mode CSV persistence |
| 4 | Chart builders | Plotly figure factories (CPU, memory, network, disk gauge) |
| 5 | `render_sidebar()` | Configuration UI + alert summary |
| 6 | `render_dashboard()` | Live KPI tiles and chart layout |
| 7 | `render_logs_tab()` | Historical data viewer + CSV download |
| 8 | `render_alert_settings_tab()` | Threshold overview + mechanics reference |

---

## Simulation Engine

In **Simulated Cloud Server** mode the app generates realistic-looking
traffic patterns using:

- **Sine wave baseline** — periodic CPU load cycles (period ~ 78 ticks)
- **Bounded random walk** — jittery but smooth network throughput
- **Scheduled spikes** — CPU burst every 60 ticks
- **Slow disk creep** — disk fills gradually over time

---

## Alert System

- Three severity levels per metric: Normal / Warning / Critical
- **Cooldown period** (default 30 s) prevents alert spam
- **Auto-scaling trigger**: CPU >= Critical for 3 consecutive ticks logs a scaling event
- All fired alerts are recorded to session state (visible in Historical Logs tab)

---

## Data Persistence

Metrics are appended to `cloud_metrics.csv` on every poll cycle.  
The file survives app restarts and can be downloaded from the Historical Logs tab.

---

## Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| `deque(maxlen=120)` | O(1) rolling window without manual trimming |
| `st.empty()` placeholders | Prevents DOM growth on each `st.rerun()` cycle |
| Append-mode CSV writes | Avoids rewriting the full file on every tick |
| `time.sleep()` + `st.rerun()` | Streamlit-idiomatic polling; avoids blocking `while True` |
