import pandas as pd
import matplotlib.pyplot as plt

# Load dataset
df = pd.read_csv("data/complete_dataset.csv", parse_dates=["timestamp"])

# Use a short window for clarity (first 7 days)
df_week = df.iloc[:24*7]

plt.figure(figsize=(12, 8))

# 1. Wind speed
plt.subplot(3, 1, 1)
plt.plot(df_week["timestamp"], df_week["wind_speed_50m_ms"])
plt.ylabel("Wind speed (m/s)")
plt.title("Wind Speed at 50 m")

# 2. Solar irradiance
plt.subplot(3, 1, 2)
plt.plot(df_week["timestamp"], df_week["irradiance_wm2"])
plt.ylabel("Irradiance (W/m²)")
plt.title("Solar Irradiance")

# 3. Electrical load
plt.subplot(3, 1, 3)
plt.plot(df_week["timestamp"], df_week["load_kw"])
plt.ylabel("Load (kW)")
plt.title("Electrical Load")
plt.xlabel("Time")

plt.tight_layout()
plt.show()
