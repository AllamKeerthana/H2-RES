# AI-based Scheduling of Hydrogen–Renewable Energy System (H2-RES) using Reinforcement Learning

**A comprehensive study on optimal hourly scheduling strategy for hybrid hydrogen-renewable energy systems using Deep Reinforcement Learning (DQN & DDPG) and Multi-Agent RL framework**

## 📌 Project Overview

**Problem**: Renewable energy sources (wind and solar) are inherently intermittent and weather-dependent, creating imbalances between electricity generation and load demand. This intermittency challenges grid reliability and power supply stability.

**Solution**: This repository presents an AI-based scheduling framework for a Hydrogen-Renewable Energy System (H2-RES) that optimally coordinates:

- **Renewable Sources**: Wind turbines (50m hub height) + PV arrays
- **Battery Storage**: Short-term energy buffering (SOC tracking)
- **Hydrogen Storage**: Long-term energy solution via electrolyzer → H₂ tank → fuel cell (SOCH tracking)
- **Intelligent Control**: Deep Reinforcement Learning agents (DQN & DDPG) + Multi-Agent RL Framework

**Objectives**:
1. Design an optimal hourly scheduling strategy for H₂-RES
2. Maintain power balance (meet load demand reliably)
3. Maximize renewable energy utilization
4. Ensure safe operating limits of battery SOC and hydrogen tank level
5. Implement Multi-Agent RL for improved component coordination

The project implements **MATLAB/Simulink** for physical system modeling and trains **Deep Reinforcement Learning agents** (DQN, DDPG, and MARL) via MATLAB RL Toolbox.

---

## 📂 Repository Structure

```
H2-RES/
├── models/                          # Simulink Models
│   ├── Baseline/                    # Baseline system (grid-connected reference)
│   │   ├── H2_RES_PhysicalPlant.slx
│   │   └── H2_RES_PhysicalPlant_Baseline.slx
│   └── RL/                          # RL-Optimized systems
│       ├── H2_RES_RL_Environment.slx         # DQN environment
│       ├── H2_RES_RL_Environment_ddpg.slx    # DDPG environment
│       └── H2_RES_RL_Environment.slx.original
├── data/
│   └── h2_res_data.csv              # NASA POWER meteorological data (8760 hourly samples)
├── python-files/                    # Data processing & analysis
│   ├── 01_visualize_dataset.py
│   ├── 02_wind_turbine_model.py
│   ├── 03_pv_model.py
│   └── data_downloader.py
├── plots/                           # Performance plots & results visualization
├── MATLAB Scripts/
│   ├── labset.m                     # Main training & simulation script
│   ├── create_dqn_agent.m           # DQN agent initialization
│   ├── create_ddpg_agent.m          # DDPG agent initialization
│   └── resetH2RES.m                 # Environment reset function
├── Trained Agents/
│   ├── trainedDQNAgent.mat          # Trained DQN policy
│   └── DDPG_H2RES_TrainedAgent.mat  # Trained DDPG policy
├── set-base.pdf                     # Research paper reference
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

---

## 🧠 Reinforcement Learning Agents

### **DQN Agent (Deep Q-Network)**
- **Algorithm**: Value-based RL with discrete action space
- **State**: `[P_WT, P_PV, P_LOAD, SOC, SOCH]` (Wind power, Solar power, Load, Battery charge, Hydrogen charge)
- **Action**: Discrete control signals for battery charge/discharge, electrolyzer power, fuel cell power
- **Reward**: Positive for load satisfaction + power balance + safe SOC/SOCH; Penalty for unmet load
- **Trained Model**: `trainedDQNAgent.mat`
- **Performance**: Good convergence, handles discrete decisions effectively

### **DDPG Agent (Deep Deterministic Policy Gradient)**
- **Algorithm**: Actor-Critic RL with continuous action space (more realistic)
- **State**: `[P_WT, P_PV, P_LOAD, SOC, SOCH]`
- **Action**: Continuous control setpoints (0-1 normalized values) for each component
- **Reward**: Hydrogen production in surplus + usage in deficit + grid stability + renewable utilization
- **Trained Model**: `DDPG_H2RES_TrainedAgent.mat`
- **Performance**: Superior smooth dispatch, better storage utilization, stable load satisfaction across all seasons

### **Multi-Agent Reinforcement Learning (MARL) - Proposed Novel Framework**
- **Architecture**: Three cooperative agents, each controlling one subsystem:
  - **Battery Agent**: Manages SOC via charge/discharge decisions
  - **Electrolyzer Agent**: Controls H₂ production power allocation
  - **Fuel Cell Agent**: Regulates H₂ consumption for power supply
- **Communication**: Agents share global reward tied to hydrogen revenue, safety constraints, and renewable utilization
- **Advantage**: Decentralized decision-making, improved scalability, better component coordination
- **Results**: MARL outperforms DQN, DDPG, PSO, and Control Policy across all metrics

---

## 📊 Dataset: NASA POWER Data

**Source**: NASA POWER database (satellite/model-based renewable resource database)  
**Region**: Hebei Province, China  
**Duration**: 1 year of hourly data (8760 records)  
**Matches**: Reference paper dataset setting

### Input Variables

**Meteorological Features**:
| Variable | Description | Units | Usage |
|----------|-------------|-------|-------|
| wind_speed_50m_ms | Wind speed at 50m hub height ⭐ | m/s | Wind turbine input |
| irradiance_wm2 | Solar irradiance (includes clouds) ⭐ | W/m² | PV array input |
| temperature_c | Ambient air temperature | °C | PV efficiency effects |

**Demand & Time Features**:
| Variable | Description | Units | Usage |
|----------|-------------|-------|-------|
| load_kw | **Electrical load demand** ⭐ | kW | Power balance constraint |
| hour_of_day | Hour of day | 0-23 | Daily pattern awareness |
| day_of_year | Day of year | 1-365 | Seasonal pattern awareness |
| month | Month | 1-12 | Month-level patterns |
| is_daytime | Day/Night flag | Binary | 1=6AM-6PM, 0=night |
| humidity_percent | Relative humidity | % | System efficiency |
| pressure_kpa | Surface atmospheric pressure | kPa | Renewable generation |

**Seasonal Variability** (Key Finding):
- **Spring**: Balanced wind and solar contribution
- **Summer**: Dominated by solar generation (high PV peak)
- **Autumn & Winter**: Rely more on wind energy

---

## 🚀 Quick Start

### Prerequisites
- **MATLAB** R2022a or later
- **MATLAB RL Toolbox** (for RL agent training)
- **Simulink** (for physical system simulation)
- **Python 3.8+** (for data processing)

### Installation
```bash
# Clone this repository
git clone https://github.com/AllamKeerthana/H2-RES.git
cd H2-RES

# (Optional) Set up Python environment for data visualization
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install pandas numpy matplotlib streamlit
```

### Run Simulation
1. Open `labset.m` in MATLAB
2. Load trained agent: `load('DDPG_H2RES_TrainedAgent.mat')`
3. Run Simulink model: `sim('models/RL/H2_RES_RL_Environment_ddpg.slx')`
4. Visualize results: `plots.py`

### Train New Agent
```matlab
% In MATLAB:
run create_ddpg_agent.m;  % Initialize agent
run labset.m;             % Run training loop
```

---

## 📈 Results & Performance Comparison

### Key Findings Across Seasons

The trained RL agents successfully demonstrate:

| Metric | Control Policy | PSO | DQN | DDPG | MARL (Proposed) |
|--------|---|---|---|---|---|
| Load Satisfaction | Baseline | Good | Better | **Best** | **✅ Best** |
| Renewable Utilization | Low | Moderate | Good | Better | **✅ Highest** |
| SOC Stability | Fluctuating | Stable | Good | Smooth | **✅ Most Stable** |
| SOCH Management | Poor | Good | Good | Better | **✅ Optimal** |
| Economic Profit | Baseline | ↑ 15% | ↑ 25% | ↑ 35% | **✅ ↑ 45%+** |
| Hydrogen Production | Low | Moderate | Good | Better | **✅ Maximum** |

### DDPG Performance Highlights
- **Smoother dispatch** of energy across all scenarios
- **Better storage utilization** compared to DQN and baseline
- **Stable load satisfaction** across Spring, Summer, Autumn, and Winter
- **Consistent 24-hour scheduling** with safe operating bounds

### MARL Framework Advantages
- **Superior SOC regulation** within safe bounds [0.3–0.95]
- **Enhanced hydrogen storage regulation** with higher residual SOCH
- **Greater green hydrogen production capacity** at end of scheduling cycle
- **Decentralized decision-making** enables better scalability
- **Component-level optimization** vs. monolithic single-agent approach

**Performance Plots** (See `/plots/` directory):
- `DDPG-SOC.png` - Battery state-of-charge comparison
- `DDPG-SOCH.png` - Hydrogen storage dynamics
- `PNET.png` - Net power balance across methods
- Seasonal 24-hour energy dispatch comparisons
- Training reward convergence for DDPG and DQN

---

## 🔧 Configuration & Customization

### Modify System Parameters
Edit `/models/RL/H2_RES_RL_Environment.slx` → Model Workspace

### Adjust Reward Function
See `resetH2RES.m` → Customize reward shaping

### Change Training Hyperparameters
Edit `create_ddpg_agent.m` or `create_dqn_agent.m`

---

## 🌐 Interactive Dashboard

The Streamlit dashboard is available in [`dashboard/`](./dashboard/).

Run it locally:

```bash
cd dashboard
pip install -r requirements.txt
streamlit run dashboard.py
```

**Features**:
- Real-time visualization of wind, solar, load, battery SOC, and hydrogen storage
- Energy flow tracking between battery, electrolyzer, fuel cell, and load
- Display of RL scheduler decisions
- Interactive graphs for generation, storage, and hydrogen usage
- Web-based dashboard accessible from anywhere

---

## 📚 References

**Key Literature**:
1. Ye et al. (2024) - "Deep reinforcement learning based energy management of a hybrid electricity–heat–hydrogen energy system with demand response"
2. Improved DDPG approach (2024) - Data-driven scheduling for integrated electricity-hydrogen systems
3. QNN approach (2025) - Quantile Neural Networks for risk-aware hydrogen system design
4. Liang et al. (2024) - Real-time optimization of large-scale hydrogen production using off-grid renewable energy
5. Shi et al. (2024) - Energy management of hydrogen-coupled microgrids using DDPG

**Tools & Platforms**:
- [MATLAB RL Toolbox Documentation](https://www.mathworks.com/products/reinforcement-learning.html)
- [Simulink Documentation](https://www.mathworks.com/products/simulink.html)
- [NASA POWER Database](https://power.larc.nasa.gov/)
- [Streamlit Documentation](https://streamlit.io/)

---

## 📝 Citation

If you use this repository in your research, please cite:
```bibtex
@software{h2res_rl_2026,
  title = {AI-based Scheduling of Hydrogen-Renewable Energy System using Reinforcement Learning},
  author = {Allam Keerthana},
  year = {2026},
  url = {https://github.com/AllamKeerthana/H2-RES}
}
```

---

## 📄 Dataset Column Reference

**Detailed breakdown of all 12 data columns:**

1. **timestamp** - Date-time index (simulation clock)
2. **wind_speed_10m_ms** - Wind at 10m (reference, not used)
3. **wind_speed_50m_ms** ⭐ - Wind at 50m hub height (MAIN INPUT)
4. **irradiance_wm2** ⭐ - Solar irradiance including cloud effects (MAIN INPUT)
5. **temperature_c** - Air temperature at 2m
6. **humidity_percent** - Relative humidity
7. **pressure_kpa** - Surface atmospheric pressure
8. **day_of_year** - 1-365 (seasonal patterns)
9. **hour_of_day** - 0-23 (daily patterns)
10. **month** - 1-12 (month-level patterns)
11. **is_daytime** - Binary flag (1=6AM-6PM, 0=night)
12. **load_kw** ⭐ - Electrical load demand (MAIN CONSTRAINT)

	

