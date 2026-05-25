import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load dataset
df = pd.read_csv("/Users/navya/Desktop/set-project/data/complete_dataset.csv", parse_dates=["timestamp"])

# -----------------------------
# PV system parameters
# -----------------------------
P_PV_RATED = 3000.0     # kW (3 MW from paper)
G_REF = 1000.0          # W/m^2 (standard test condition)

# -----------------------------
# PV power calculation
# -----------------------------
df["P_PV_kw"] = P_PV_RATED * (df["irradiance_wm2"] / G_REF)

# Ensure physical limits
df["P_PV_kw"] = df["P_PV_kw"].clip(lower=0, upper=P_PV_RATED)

# -----------------------------
# Sanity statistics
# -----------------------------
print("\n☀️ PV POWER STATISTICS")
print("-" * 40)
print(f"Min power: {df['P_PV_kw'].min():.1f} kW")
print(f"Mean power: {df['P_PV_kw'].mean():.1f} kW")
print(f"Max power: {df['P_PV_kw'].max():.1f} kW")

# -----------------------------
# Plot first 7 days
# -----------------------------
df_week = df.iloc[:24*7]

plt.figure(figsize=(12,5))
plt.plot(df_week["timestamp"], df_week["P_PV_kw"])
plt.ylabel("PV Power (kW)")
plt.title("PV Power Output (First 7 Days)")
plt.xlabel("Time")
plt.tight_layout()
plt.show()
