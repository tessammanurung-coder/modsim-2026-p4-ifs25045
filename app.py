import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.integrate import solve_ivp

st.set_page_config(layout="wide")

# =========================
# HEADER
# =========================

st.title("💧 Sistem Distribusi Air di Asrama")

st.write(
"Simulation of cylindrical water tank used in dormitory water distribution."
)

st.divider()

# =========================
# SIDEBAR PARAMETERS
# =========================

st.sidebar.header("Tank Parameters")

tank_radius = st.sidebar.slider("Tank Radius (m)", 0.5, 5.0, 1.0)
tank_height = st.sidebar.slider("Tank Height (m)", 1.0, 10.0, 5.5)

st.sidebar.header("Flow Parameters")

inlet_flow = st.sidebar.slider("Inlet Flow (m³/min)", 0.0, 2.0, 0.5)
outlet_area = st.sidebar.slider("Outlet Area (m²)", 0.0001, 0.01, 0.001)

gravity = st.sidebar.number_input("Gravity (m/s²)", value=9.81)

st.sidebar.header("Simulation")

initial_height = st.sidebar.slider("Initial Height (m)", 0.0, tank_height, 1.0)

simulation_time = st.sidebar.slider("Simulation Time (minutes)", 10, 300, 120)

mode = st.sidebar.selectbox(
    "Simulation Mode",
    ["Fill Tank", "Empty Tank", "Fill & Empty"]
)

st.sidebar.header("Water Demand (Optimization)")

daily_demand = st.sidebar.slider(
    "Daily Water Demand (m³/day)",
    5,
    100,
    30
)

# =========================
# CALCULATIONS
# =========================

tank_area = np.pi * tank_radius**2
tank_volume_capacity = tank_area * tank_height

time_seconds = simulation_time * 60

inlet_flow_s = inlet_flow / 60


def dhdt(t, h):

    if mode == "Fill Tank":
        inflow = inlet_flow_s
    elif mode == "Empty Tank":
        inflow = 0
    else:
        inflow = inlet_flow_s

    outflow = outlet_area * np.sqrt(2 * gravity * max(h, 0))

    return (inflow - outflow) / tank_area


t_eval = np.linspace(0, time_seconds, 500)

solution = solve_ivp(dhdt, (0, time_seconds), [initial_height], t_eval=t_eval)

height = solution.y[0]

volume = height * tank_area

df = pd.DataFrame({
    "time_min": solution.t / 60,
    "height": height,
    "volume": volume
})

# =========================
# METRICS CALCULATION
# =========================

max_height = np.max(height)
max_volume = np.max(volume)

final_height = height[-1]
final_volume = volume[-1]

# Time to full
time_to_full = None
for i, h in enumerate(height):
    if h >= tank_height:
        time_to_full = solution.t[i] / 60
        break

# Time to empty
time_to_empty = None
for i, h in enumerate(height):
    if h <= 0:
        time_to_empty = solution.t[i] / 60
        break

if time_to_full is None:
    time_to_full = "Not full"
else:
    time_to_full = f"{time_to_full:.1f} min"

if time_to_empty is None:
    time_to_empty = "Not empty"
else:
    time_to_empty = f"{time_to_empty:.1f} min"

# =========================
# OPTIMAL TANK SIZE
# =========================

optimal_volume = daily_demand * 0.5

optimal_height = optimal_volume / tank_area

# =========================
# DASHBOARD METRICS
# =========================

col1, col2, col3, col4 = st.columns(4)

col1.metric("Max Height", f"{max_height:.2f} m")
col2.metric("Max Volume", f"{max_volume:.2f} m³")
col3.metric("Time to Full", time_to_full)
col4.metric("Inlet Flow", f"{inlet_flow} m³/min")

col5, col6, col7, col8 = st.columns(4)

col5.metric("Final Height", f"{final_height:.2f} m")
col6.metric("Final Volume", f"{final_volume:.2f} m³")
col7.metric("Time to Empty", time_to_empty)
col8.metric("Tank Capacity", f"{tank_volume_capacity:.2f} m³")

st.divider()

# =========================
# GRAPH 1 HEIGHT
# =========================

st.subheader("Water Height vs Time")

fig1 = go.Figure()

fig1.add_trace(
    go.Scatter(
        x=df["time_min"],
        y=df["height"],
        mode="lines",
        name="Height"
    )
)

fig1.update_layout(
    xaxis_title="Time (minutes)",
    yaxis_title="Height (m)"
)

st.plotly_chart(fig1, use_container_width=True)

# =========================
# GRAPH 2 VOLUME
# =========================

st.subheader("Water Volume vs Time")

fig2 = go.Figure()

fig2.add_trace(
    go.Scatter(
        x=df["time_min"],
        y=df["volume"],
        mode="lines",
        name="Volume"
    )
)

fig2.update_layout(
    xaxis_title="Time (minutes)",
    yaxis_title="Volume (m³)"
)

st.plotly_chart(fig2, use_container_width=True)

# =========================
# GRAPH 3 FLOW
# =========================

st.subheader("Flow Comparison")

outflow_series = outlet_area * np.sqrt(2 * gravity * np.maximum(height,0)) * 60

fig3 = go.Figure()

fig3.add_trace(
    go.Scatter(
        x=df["time_min"],
        y=[inlet_flow]*len(df),
        name="Inlet Flow"
    )
)

fig3.add_trace(
    go.Scatter(
        x=df["time_min"],
        y=outflow_series,
        name="Outlet Flow"
    )
)

fig3.update_layout(
    xaxis_title="Time (minutes)",
    yaxis_title="Flow Rate (m³/min)"
)

st.plotly_chart(fig3, use_container_width=True)

# =========================
# OPTIMAL TANK SIZE
# =========================

st.subheader("Optimal Tank Size Recommendation")

st.write(
f"""
Estimated optimal tank volume based on daily demand:

Optimal Volume ≈ **{optimal_volume:.2f} m³**

Recommended Tank Height ≈ **{optimal_height:.2f} m**
"""
)

# =========================
# DATA TABLE
# =========================

st.subheader("Simulation Data")

st.dataframe(df)

# =========================
# DOWNLOAD
# =========================

csv = df.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download Simulation Data",
    csv,
    "water_tank_simulation.csv",
    "text/csv"
)