"""
Synthetic seasonal data that replicates the NASA Natural Resource Library patterns
used in the paper (Figs. 8 & 9: wind speed and light intensity for 4 seasons).
Each scenario = 24-hour dispatch horizon (dt = 1 h).

Scenario 1: Spring   Scenario 2: Summer
Scenario 3: Autumn   Scenario 4: Winter
"""

import numpy as np


def _base_load(T=24):
    """Typical daily residential + industrial load profile in kW."""
    t = np.arange(T)
    load = (1800
            + 400 * np.sin(2 * np.pi * t / 24 - np.pi / 2)
            + 300 * np.sin(4 * np.pi * t / 24)
            + 200 * np.random.randn(T))
    return np.clip(load, 1000, 3200)


def generate_scenario(scenario=1, T=24, seed=42):
    """
    Returns (wind_speed, irradiance, load) arrays of length T.

    Wind speed (m/s): seasonal mean ± fluctuation  (matches Fig. 8)
    Irradiance (kW/m²): solar profile, 0 at night   (matches Fig. 9)
    """
    rng = np.random.RandomState(seed)

    if scenario == 1:     # Spring
        v_mean, v_amp = 7.5, 3.0
        I_peak        = 0.8
    elif scenario == 2:   # Summer
        v_mean, v_amp = 6.0, 2.5
        I_peak        = 0.95
    elif scenario == 3:   # Autumn
        v_mean, v_amp = 8.0, 3.5
        I_peak        = 0.65
    else:                 # Winter
        v_mean, v_amp = 9.5, 4.0
        I_peak        = 0.50

    t = np.arange(T)

    # Wind speed: mean + sinusoidal + noise
    wind = (v_mean
            + v_amp * np.sin(2 * np.pi * t / 24 + np.pi / 4)
            + 1.0 * rng.randn(T))
    wind = np.clip(wind, 0, 14)

    # Irradiance: Gaussian bell centred at noon, 0 outside daylight
    irr  = I_peak * np.exp(-0.5 * ((t - 12) / 4) ** 2)
    irr  = np.where((t >= 6) & (t <= 19), irr, 0.0)
    irr += 0.02 * rng.randn(T) * (irr > 0)
    irr  = np.clip(irr, 0, 1.0)

    load = _base_load(T)
    # Add noise with a fixed seed component
    load += 100 * rng.randn(T)
    load  = np.clip(load, 1000, 3200)

    return wind.astype(np.float32), irr.astype(np.float32), load.astype(np.float32)


def generate_annual_data(T_year=8760, seed=0):
    """
    One year of hourly data for training (Section 5.1 of paper).
    Cycles through the 4 seasonal profiles.
    """
    rng   = np.random.RandomState(seed)
    winds, pvs, loads = [], [], []
    for h in range(T_year):
        month  = (h // 730) % 12          # 0-11
        season = [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4][month]
        tod    = h % 24                    # hour of day

        # Wind
        v_base = {1: 7.5, 2: 6.0, 3: 8.0, 4: 9.5}[season]
        v_amp  = {1: 3.0, 2: 2.5, 3: 3.5, 4: 4.0}[season]
        wind   = (v_base
                  + v_amp * np.sin(2 * np.pi * tod / 24 + np.pi / 4)
                  + rng.randn())
        wind   = float(np.clip(wind, 0, 14))

        # PV
        I_peak = {1: 0.8, 2: 0.95, 3: 0.65, 4: 0.50}[season]
        irr    = I_peak * np.exp(-0.5 * ((tod - 12) / 4) ** 2)
        if tod < 6 or tod > 19:
            irr = 0.0
        irr   += 0.02 * rng.randn() * (irr > 0)
        irr    = float(np.clip(irr, 0, 1.0))

        # Load
        load = float(np.clip(
            1800 + 400 * np.sin(2 * np.pi * tod / 24 - np.pi / 2)
                 + 300 * np.sin(4 * np.pi * tod / 24)
                 + 200 * rng.randn(), 1000, 3200))

        winds.append(wind)
        pvs.append(irr)
        loads.append(load)

    return (np.array(winds,  dtype=np.float32),
            np.array(pvs,    dtype=np.float32),
            np.array(loads,  dtype=np.float32))
