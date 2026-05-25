import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load dataset
df = pd.read_csv("/Users/navya/Desktop/set-project/data/complete_dataset.csv", parse_dates=["timestamp"])

# -----------------------------
# Wind turbine parameters
# -----------------------------
V_ci = 3.0      # cut-in speed (m/s)
V_r  = 12.0     # rated speed (m/s)
V_co = 25.0     # cut-out speed (m/s)
P_r  = 2000.0   # rated power per turbine (kW)

NUM_TURBINES = 2   # paper uses 2 × 2 MW turbines

# -----------------------------
# Wind power function
# -----------------------------
def wind_turbine_power(v):
    if v < V_ci or v >= V_co:
        return 0.0
    elif V_ci <= v < V_r:
        return P_r * (v**3 - V_ci**3) / (V_r**3 - V_ci**3)
    else:
        return P_r

# Vectorized computation
df["P_WT_single_kw"] = df["wind_speed_50m_ms"].apply(wind_turbine_power)
df["P_WT_total_kw"] = NUM_TURBINES * df["P_WT_single_kw"]

# -----------------------------
# Quick sanity stats
# -----------------------------
print("\n🌬️ WIND POWER STATISTICS")
print("-" * 40)
print(f"Min power: {df['P_WT_total_kw'].min():.1f} kW")
print(f"Mean power: {df['P_WT_total_kw'].mean():.1f} kW")
print(f"Max power: {df['P_WT_total_kw'].max():.1f} kW")

# -----------------------------
# Plot first 7 days
# -----------------------------
df_week = df.iloc[:24*7]

plt.figure(figsize=(12,5))
plt.plot(df_week["timestamp"], df_week["P_WT_total_kw"])
plt.ylabel("Wind Power (kW)")
plt.title("Wind Turbine Power Output (First 7 Days)")
plt.xlabel("Time")
plt.tight_layout()
plt.show()
