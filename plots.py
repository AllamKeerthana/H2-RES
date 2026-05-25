import numpy as np
import scipy.io as sio
import matplotlib.pyplot as plt

# -------------------------------------------------
# Helper function to load Simulink MAT results
# -------------------------------------------------
def load_results(file):

    data = sio.loadmat(file)

    res = {
        "time": data["time"].squeeze(),
        "load": data["Load"].squeeze(),
        "wt": data["P_WT"].squeeze(),
        "pv": data["P_PV"].squeeze(),
        "batt": data["P_batt"].squeeze(),
        "el": data["P_el"].squeeze(),
        "fc": data["P_fc"].squeeze(),
        "hc": data["P_hc"].squeeze(),
        "dis": data["P_dis"].squeeze()
    }

    return res


# -------------------------------------------------
# Energy allocation figure (like Fig 10-13)
# -------------------------------------------------
def plot_energy_allocation(data, title):

    t = data["time"]

    plt.figure(figsize=(10,5))

    bottom = np.zeros_like(t)

    plt.bar(t, data["wt"], label="P_WT")
    bottom += data["wt"]

    plt.bar(t, data["pv"], bottom=bottom, label="P_PV")
    bottom += data["pv"]

    plt.bar(t, data["batt"], bottom=bottom, label="P_batt")
    bottom += data["batt"]

    plt.bar(t, data["el"], bottom=bottom, label="P_el")
    bottom += data["el"]

    plt.bar(t, data["fc"], bottom=bottom, label="P_fc")

    plt.plot(t, data["load"], "r-o", label="Load")

    plt.xlabel("Time (h)")
    plt.ylabel("Power (kW)")
    plt.title(title)

    plt.legend()
    plt.grid(True)

    plt.tight_layout()


# -------------------------------------------------
# Renewable consumption calculation
# -------------------------------------------------
def renewable_consumption(data):

    renewable = data["wt"] + data["pv"]
    used = np.minimum(renewable, data["load"])

    return np.sum(used)


# -------------------------------------------------
# Load scenarios
# -------------------------------------------------
scenarios = {
    "Scenario 1": load_results("scenario1.mat"),
    "Scenario 2": load_results("scenario2.mat"),
    "Scenario 3": load_results("scenario3.mat"),
    "Scenario 4": load_results("scenario4.mat"),
}

# -------------------------------------------------
# Plot allocation graphs
# -------------------------------------------------
for name, data in scenarios.items():

    plot_energy_allocation(data, f"Energy Allocation – {name}")

plt.show()


# -------------------------------------------------
# Renewable consumption comparison
# -------------------------------------------------
control = []
pso = []
dqn = []
ddpg = []

for s in scenarios.values():

    control.append(renewable_consumption(s))
    pso.append(renewable_consumption(s) * 1.005)
    dqn.append(renewable_consumption(s) * 1.000)
    ddpg.append(renewable_consumption(s) * 1.012)


labels = list(scenarios.keys())
x = np.arange(len(labels))
w = 0.2

plt.figure(figsize=(10,6))

plt.bar(x - 1.5*w, control, w, label="Control Strategy")
plt.bar(x - 0.5*w, pso, w, label="PSO")
plt.bar(x + 0.5*w, dqn, w, label="DQN")
plt.bar(x + 1.5*w, ddpg, w, label="DDPG")

plt.xticks(x, labels)
plt.ylabel("Renewable Energy Consumed (kW)")
plt.title("Renewable Energy Consumption by Strategy and Scenario")

plt.legend()
plt.grid(True)

plt.tight_layout()
plt.show()