"""
H2-RES Environment: Off-grid Renewable Energy Large-Scale Hydrogen Production System
Implements all unit models from the paper (Liang et al., Renewable Energy 224, 2024)
"""

import numpy as np


# ─────────────────────────────────────────────
# 1. WIND TURBINE MODEL  (Eq. 1-3)
# ─────────────────────────────────────────────

def _hc_power_for_el(P_el):
    """Quick estimate of compressor power for a given electrolyzer input."""
    if P_el < 600.0:          # below min → electrolyzer off
        return 0.0
    # Simplified: compressor ≈ 3 % of electrolyzer power (good enough for balance)
    return P_el * 0.03


def enforce_power_balance(P_WT, P_PV, Load, P_bat, P_el, P_fc,
                          Pbat_max, Pel_max, Pfc_max,
                          Pfc_min=30.0, Pel_min=600.0):
    """
    Adjust actions so that the ELECTRICAL LOAD is ALWAYS satisfied.

    Priority order:
      1. Meet the load (use FC + battery if needed)
      2. Absorb surplus in electrolyzer, then battery charging

    Minimum constraints respected:
      - P_el is either 0 or >= Pel_min
      - P_fc is either 0 or >= Pfc_min
    """

    # ── Step 1: apply minimums before balance ────────────────────────
    if 0.0 < P_el < Pel_min:
        P_el = 0.0
    if 0.0 < P_fc < Pfc_min:
        P_fc = Pfc_min        # snap up to min, not zero

    P_hc = _hc_power_for_el(P_el)

    bat_dis = max(P_bat, 0.0)
    bat_ch  = max(-P_bat, 0.0)

    supply = P_WT + P_PV + P_fc + bat_dis
    demand = Load + P_el + P_hc + bat_ch
    diff   = supply - demand   # positive → surplus

    # ── Step 2: cover deficit ────────────────────────────────────────
    if diff < 0.0:
        deficit = -diff

        # Try fuel cell first
        fc_available = Pfc_max - P_fc
        if fc_available > 0.0:
            add_fc = min(deficit, fc_available)
            # Snap to minimum if turning on from zero
            new_fc = P_fc + add_fc
            if 0.0 < new_fc < Pfc_min:
                new_fc = Pfc_min
            P_fc    = min(new_fc, Pfc_max)
            deficit = max(0.0, deficit - (P_fc - (P_fc - add_fc)))

        # Recompute after FC change
        supply  = P_WT + P_PV + P_fc + bat_dis
        demand  = Load + P_el + P_hc + bat_ch
        deficit = max(0.0, demand - supply)

        # Then discharge battery
        if deficit > 0.0:
            add_bat = min(deficit, Pbat_max - bat_dis)
            P_bat  += add_bat

    # ── Step 3: absorb surplus ───────────────────────────────────────
    else:
        surplus = diff

        # Push surplus to electrolyzer (respecting minimum)
        el_headroom = Pel_max - P_el
        if el_headroom > 0.0:
            new_el = P_el + min(surplus, el_headroom)
            # Don't turn on electrolyzer for tiny surpluses below its minimum
            if 0.0 < new_el < Pel_min:
                new_el = 0.0
            old_el  = P_el
            P_el    = new_el
            P_hc    = _hc_power_for_el(P_el)
            surplus = max(0.0, surplus - (P_el + P_hc - old_el))

        # Remaining surplus → charge battery
        if surplus > 0.0:
            P_bat -= min(surplus, Pbat_max)

    return P_bat, P_el, P_fc
def wind_turbine_power(wind_speed, rho=1.225, S=12566.0, lamda=7.0, beta=0.0):
    # S = 2 turbines × π×(45 m)² ≈ 12566 m² → rated 4 MW total at ~11 m/s
    """
    P_WT = 0.5 * rho * S * V^3 * Cp(lambda, beta)
    Cp computed from standard empirical formula (Eq 2-3).
    Returns power in kW.
    """
    def _lambda_i(lam, b):
        return 1.0 / (1.0 / (lam + 0.08 * b) - 0.035 / (b ** 3 + 1))

    li = _lambda_i(lamda, beta + 1e-6)
    Cp = 0.53 * (151 / li - 0.58 * beta - 0.002 * beta ** 2.14 - 10) * np.exp(-18.4 / li)
    Cp = float(np.clip(Cp, 0.0, 0.593))
    P = 0.5 * rho * S * wind_speed ** 3 * Cp / 1000.0  # W → kW
    return float(np.clip(P, 0.0, 4000.0))              # rated 4 MW total (2×2 MW)


# ─────────────────────────────────────────────
# 2. PHOTOVOLTAIC MODEL (Eq. 4-6, simplified)
# ─────────────────────────────────────────────
def pv_power(irradiance, T_amb=25.0, P_rated=3000.0, G_ref=1.0, T_ref=25.0, k=-0.0045):
    """
    Simplified single-diode PV model.
    irradiance : kW/m² (same units as the paper's light intensity axis)
    Returns power in kW.
    """
    if irradiance <= 0:
        return 0.0
    P = P_rated * irradiance / G_ref * (1 + k * (T_amb - T_ref))
    return float(np.clip(P, 0.0, P_rated))


# ─────────────────────────────────────────────
# 3. BATTERY MODEL (Eq. 7-8)
# ─────────────────────────────────────────────
class Battery:
    """
    Kinetic battery model with SOC tracking.
    Capacity: W_Bat = 1000 kWh, max charge/discharge: 500 kW
    SOC safe range: [0.30, 0.95]
    """
    def __init__(self, W_bat=1000.0, W_bat_min=300.0, W_bat_max=950.0,
                 eta_ch=0.95, eta_dis=0.95, P_bat_max=500.0):
        self.W_bat     = W_bat          # total capacity kWh
        self.W_bat_min = W_bat_min      # kWh (SOC_min = 0.30)
        self.W_bat_max = W_bat_max      # kWh (SOC_max = 0.95)
        self.eta_ch    = eta_ch
        self.eta_dis   = eta_dis
        self.P_bat_max = P_bat_max      # kW

        self.SOC       = 0.5            # initial SOC
        self.energy    = self.SOC * W_bat

    def step(self, P_bat, dt=1.0):
        """
        P_bat > 0 → discharge
        P_bat < 0 → charge
        """
        P_bat = float(np.clip(P_bat, -self.P_bat_max, self.P_bat_max))

        if P_bat >= 0:
            delta_E = -P_bat / self.eta_dis * dt
        else:
            delta_E = -P_bat * self.eta_ch * dt

        new_energy = self.energy + delta_E
        new_energy = float(np.clip(new_energy, self.W_bat_min, self.W_bat_max))

        self.energy = new_energy
        self.SOC = self.energy / self.W_bat

        return P_bat  

    def reset(self, soc=0.5):
        self.SOC    = soc
        self.energy = soc * self.W_bat


# ─────────────────────────────────────────────
# 4. ELECTROLYZER MODEL (Eq. 9-12)
# ─────────────────────────────────────────────
class Electrolyzer:
    """
    Alkaline water electrolyzer.
    Rated power P_el_N = 3000 kW, min 200 kW (eta_EL_min * P_el_N).
    Hydrogen production rate depends on Faraday efficiency.
    """
    def __init__(self, P_el_N=3000.0, eta_EL_min=0.2, eta_EL_max=0.9,
                 faraday_const=96485.0, n_el=100, A_el=0.25):
        self.P_el_N     = P_el_N
        self.P_el_min   = eta_EL_min * P_el_N   # 600 kW
        self.eta_max    = eta_EL_max
        self.F          = faraday_const
        self.n_el       = n_el                   # number of cells
        self.A_el       = A_el                   # electrode area m²
        # Faraday efficiency coefficients (typical alkaline values)
        self.f1, self.f2, self.f3 = 0.98, -9.5788, 0.0
        self.f4, self.f5          = -0.0555,  1.5e-4
        self.gamma = 2                           # electrons per H2

    def hydrogen_rate(self, P_el, T_el=60.0):
        """Returns hydrogen production rate in kg/h given input power P_el (kW)."""
        if P_el < self.P_el_min:
            return 0.0
        P_el = min(P_el, self.P_el_N)
        # Estimate electrolysis current from power (simplified)
        U_cell = 2.0  # V (nominal cell voltage)
        I_el   = (P_el * 1000) / (self.n_el * U_cell + 1e-9)
        j      = I_el / self.A_el                # current density A/m²

        # Faraday efficiency (Eq. 12) – clipped to [0,1]
        eta_F = self.f1 * np.exp(
            (self.f2 + self.f3 * T_el) / (j + 1e-9) +
            (self.f4 + self.f5 * T_el) / ((j + 1e-9) ** 2)
        )
        eta_F = float(np.clip(eta_F, 0.7, 1.0))

        # Hydrogen molar rate (mol/s), converted to kg/h
        v_H2 = eta_F * self.n_el / (self.gamma * self.F) * I_el  # mol/s
        mass_H2 = v_H2 * 2.016e-3 * 3600                          # kg/h
        return float(np.clip(mass_H2, 0.0, 290.0))                # cap at tank max


# ─────────────────────────────────────────────
# 5. HYDROGEN COMPRESSOR (Eq. 13)
# ─────────────────────────────────────────────
def compressor_power(m_H2, T_in=25.0, eta_HC=0.8, kappa=1.4,
                     P_out=350.0, P_in=1.0, R_H2=4157.0):
    """Compressor power in kW for m_H2 kg/h."""
    if m_H2 <= 0:
        return 0.0
    P_ratio = P_out / P_in
    P_hc = R_H2 * m_H2 / 3600 * (T_in + 273.15) * kappa / (
        3600 * eta_HC * (kappa - 1)
    ) * (P_ratio ** ((kappa - 1) / kappa) - 1)
    return float(np.clip(P_hc / 1000.0, 0.0, 500.0))  # kW


# ─────────────────────────────────────────────
# 6. HYDROGEN FUEL CELL (Eq. 14-19)
# ─────────────────────────────────────────────
class FuelCell:
    """
    Proton Exchange Membrane Fuel Cell (PEMFC).
    Rated power W_FC = 300 kW, efficiency ~0.55.
    """
    def __init__(self, P_fc_N=300.0, P_fc_min=30.0, eta_fc=0.55):
        self.P_fc_N   = P_fc_N
        self.P_fc_min = P_fc_min
        self.eta_fc   = eta_fc
        self.LHV_H2   = 33.33   # kWh/kg

    def hydrogen_consumed(self, P_fc):
        """Returns kg/h of H2 consumed for P_fc kW output."""
        if P_fc < self.P_fc_min:
            return 0.0
        P_fc = min(P_fc, self.P_fc_N)
        return float(P_fc / (self.eta_fc * self.LHV_H2))


# ─────────────────────────────────────────────
# 7. HYDROGEN STORAGE TANK (Eq. 20-23)
# ─────────────────────────────────────────────
class HydrogenTank:
    """
    SOCH = n_H2(t) / M_HS_max
    Safe range: [0.20, 0.90]; sell trigger: SOCH >= 0.80
    Capacity M_HS_max = 290 kg
    """
    def __init__(self, M_max=290.0, M_min=60.0, SOCH_init=0.5):
        self.M_max    = M_max
        self.M_min    = M_min
        self.n_H2     = SOCH_init * M_max
        self.SOCH     = SOCH_init

    def step(self, v_in, v_out):
        """
        v_in  : kg/h produced
        v_out : kg/h consumed by fuel cell
        Returns actual SOCH after update.
        """
        delta = v_in - v_out
        new_n = float(np.clip(self.n_H2 + delta, self.M_min, self.M_max))
        self.n_H2 = new_n
        self.SOCH = self.n_H2 / self.M_max
        return self.SOCH

    def sell(self, sell_qty=120.0):
        """Sell hydrogen when SOCH >= 0.80; returns amount sold in kg."""
        if self.SOCH >= 0.80:
            actual_sell = min(sell_qty, self.n_H2 - self.M_min)
            actual_sell = max(actual_sell, 0.0)
            self.n_H2  -= actual_sell
            self.SOCH   = self.n_H2 / self.M_max
            return actual_sell
        return 0.0

    def reset(self, soch=0.5):
        self.n_H2 = soch * self.M_max
        self.SOCH = soch


# ─────────────────────────────────────────────
# 8. H2-RES ENVIRONMENT (RL interface)
# ─────────────────────────────────────────────
class H2RESEnv:
    """
    Full H2-RES environment compatible with DDPG / DQN / PSO.

    State  : [P_WT(t), P_PV(t), L_e(t), SOC(t), SOCH(t)]  – 5-dim, normalised [0,1]
    Action : [P_bat(t), P_el(t), P_fc(t)]                   – 3-dim, continuous

    Reward : r(t) - D(t) - phi(t)   (Eq. 45-58)
    """

    # ── cost coefficients (from paper / typical values) ─────────────────
    FH2         = 15.0      # $/kg hydrogen price
    r_PV_OP     = 0.01      # $/kWh
    r_WT_OP     = 0.01
    r_EL_OP     = 0.02
    r_FC_OP     = 0.02
    r_HS_OP     = 0.005
    r_Bat_OP    = 0.005

    lambda1     = 0.5       # hydrogen production reward factor
    lambda2     = 2.0       # hydrogen selling reward factor
    lambda3     = 0.3       # excess power consumption reward
    alpha1      = 5.0       # perfect power balance reward
    alpha2      = 2.0       # small imbalance reward
    alpha3      = 0.5       # larger imbalance reward
    n1, n2      = 10.0, 50.0
    eta3        = -0.5      # penalty coeff for deep overcharge action
    eta4        = -0.5      # penalty coeff for deep over-discharge action
    beta1       = 1.0       # battery upper limit penalty
    beta2       = 1.0       # battery lower limit penalty
    h1 = h2     = 2.0       # H2 tank limit penalties
    lambda4     = 0.1       # SOC end-state penalty
    lambda5     = 0.3       # insufficient power H2 production penalty

    # ── operating cost weights ───────────────────────────────────────────
    SELL_QTY    = 120.0     # kg sold per sell event

    def __init__(self, wind_data, pv_data, load_data, T=24, dt=1.0,
                 init_soc=0.5, init_soch=0.5):
        """
        wind_data : array of wind speeds (m/s),  length >= T
        pv_data   : array of irradiances (kW/m²), length >= T
        load_data : array of electrical loads (kW), length >= T
        T         : scheduling horizon (hours)
        """
        self.wind  = np.array(wind_data)
        self.pv    = np.array(pv_data)
        self.load  = np.array(load_data)
        self.T     = T
        self.dt    = dt
        self.init_soc  = init_soc
        self.init_soch = init_soch

        self.battery    = Battery()
        self.electrolyzer = Electrolyzer()
        self.fuel_cell  = FuelCell()
        self.h2_tank    = HydrogenTank()
        self.t          = 0

        # deep overcharge/discharge counters
        self._deep_oc_count = 0
        self._deep_od_count = 0

        # cumulative stats
        self.total_H2_produced  = 0.0
        self.total_H2_sold_kg   = 0.0
        self.total_H2_revenue   = 0.0
        self.total_op_cost      = 0.0
        self.total_discard      = 0.0
        self.deep_oc_hours      = 0
        self.deep_od_hours      = 0

        # state normalisation bounds
        self._P_max   = 7000.0   # kW
        self._L_max   = 4000.0   # kW

    # ── private helpers ─────────────────────────────────────────────────

    def _get_renewable(self, t):
        idx = int(t) % len(self.wind)
        P_WT = wind_turbine_power(self.wind[idx])
        P_PV = pv_power(self.pv[idx])
        L_e  = float(self.load[idx])
        return P_WT, P_PV, L_e

    def _normalise_state(self, P_WT, P_PV, L_e, SOC, SOCH):
        return np.array([
            P_WT / self._P_max,
            P_PV / self._P_max,
            L_e  / self._L_max,
            SOC,
            SOCH
        ], dtype=np.float32)

    def _clip_action(self, action):
        """Clip action to physical limits."""
        P_bat = float(np.clip(action[0],
                              -self.battery.P_bat_max,
                               self.battery.P_bat_max))
        P_el  = float(np.clip(action[1], 0.0, self.electrolyzer.P_el_N))
        P_fc  = float(np.clip(action[2], 0.0, self.fuel_cell.P_fc_N))
        return P_bat, P_el, P_fc

    # ── reward components (Eq. 45-58) ───────────────────────────────────

    def _compute_reward(self, P_bat, P_el, P_fc,
                        m_H2, sold_kg, P_net,
                        P_WT, P_PV, P_hc):
        # ── r1: hydrogen production ──────────────────────────────
        r1 = m_H2 * self.lambda1

        # ── r2: hydrogen sales ───────────────────────────────────
        r2 = sold_kg * self.FH2 * self.lambda2 if self.h2_tank.SOCH >= 0.80 else 0.0

        # ── r3: excess power absorbed ────────────────────────────
        P_avail = P_WT + P_PV
        P_used  = self.load[self.t % len(self.load)] + max(P_bat, 0) + P_el + P_hc
        P_ex    = max(0.0, P_avail - P_used)
        r3      = P_ex * self.lambda3

        # ── r4: power balance ────────────────────────────────────
        imbalance = abs((P_WT + P_PV + P_fc + P_bat) - (self.load[self.t % len(self.load)] + P_el + P_hc))
        if imbalance == 0:
            r4 = self.alpha1
        elif imbalance <= self.n1:
            r4 = self.alpha2
        else:
            r4 = self.alpha3

        # ── r5/r6: deep charge/discharge avoidance ───────────────
        r5 = P_bat * self.eta3 if (0.9 < self.battery.SOC <= 0.95 and P_bat >= 50) else 0.0
        r6 = P_bat * self.eta4 if (0.3 < self.battery.SOC <= 0.35 and P_bat <= 50) else 0.0

        # ── Penalty: battery SOC overrun ─────────────────────────
        Db = 0.0
        if self.battery.energy + P_bat * self.dt * self.battery.eta_ch > self.battery.W_bat_max:
            Db = abs(P_bat) * self.beta1
        elif self.battery.energy - abs(min(P_bat, 0)) * self.dt > self.battery.W_bat_min:
            Db = 0.0  # fine
        elif self.battery.energy + P_bat * self.dt / self.battery.eta_dis < self.battery.W_bat_min:
            Db = abs(P_bat) * self.beta2

        # ── Penalty: deep over-charge / over-discharge ───────────
        Do = 0.0
        if self.battery.SOC >= 0.90:
            self._deep_oc_count += 1
        else:
            self._deep_oc_count = 0
        if self.battery.SOC <= 0.35:
            self._deep_od_count += 1
        else:
            self._deep_od_count = 0
        if self._deep_oc_count > 4:
            Do = 10.0
        if self._deep_od_count > 4:
            Do += 10.0

        # ── Penalty: H2 tank overrun ─────────────────────────────
        Dh = 0.0
        new_n = self.h2_tank.n_H2 + m_H2 - self.fuel_cell.hydrogen_consumed(P_fc)
        if new_n > self.h2_tank.M_max:
            Dh = self.h1
        elif new_n < self.h2_tank.M_min:
            Dh = self.h2

        # ── Penalty: cannot meet load ────────────────────────────
        De = 0.0  # handled by power balance reward

        # ── Penalty: SOC not back to init at end ─────────────────
        Dsoc = 0.0
        if self.t == self.T - 1:
            Dsoc = abs(self.battery.SOC - self.init_soc) * self.lambda4 * 1000

        # ── Penalty: H2 production when power insufficient ───────
        P_insufficient = max(0.0, P_el - max(P_net, 0))
        Del = P_insufficient * self.lambda5

        # ── Operating cost phi (Eq. 57) ──────────────────────────
        phi = (self.r_PV_OP  * P_PV +
               self.r_WT_OP  * P_WT +
               self.r_EL_OP  * (P_el + P_hc) +
               self.r_FC_OP  * P_fc +
               self.r_HS_OP  * self.h2_tank.n_H2 +
               self.r_Bat_OP * (abs(P_bat)))

        r  = r1 + r2 + r3 + r4 + r5 + r6
        D  = Db + Do + Dh + De + Dsoc + Del
        R  = r - D - phi
        return float(R), float(phi)

    # ── PUBLIC API ───────────────────────────────────────────────────────

    def reset(self):
        self.t = 0
        self.battery.reset(self.init_soc)
        self.h2_tank.reset(self.init_soch)
        self._deep_oc_count = 0
        self._deep_od_count = 0
        self.total_H2_produced = 0.0
        self.total_H2_sold_kg  = 0.0
        self.total_H2_revenue  = 0.0
        self.total_op_cost     = 0.0
        self.total_discard     = 0.0
        self.deep_oc_hours     = 0
        self.deep_od_hours     = 0

        P_WT, P_PV, L_e = self._get_renewable(0)
        return self._normalise_state(P_WT, P_PV, L_e,
                                     self.battery.SOC, self.h2_tank.SOCH)

    @property
    def state_dim(self):
        return 5

    @property
    def action_dim(self):
        return 3

    def step(self, action):
        """
        action: [P_bat (kW), P_el (kW), P_fc (kW)]
        Returns: next_state, reward, done, info
        """
        P_WT, P_PV, L_e = self._get_renewable(self.t)
        P_net = P_WT + P_PV - L_e            # net power (Eq. 30)

        P_bat, P_el, P_fc = self._clip_action(action)

        # Single call handles minimums + load guarantee + P_hc
        P_bat, P_el, P_fc = enforce_power_balance(
            P_WT, P_PV, L_e,
            P_bat, P_el, P_fc,
            self.battery.P_bat_max,
            self.electrolyzer.P_el_N,
            self.fuel_cell.P_fc_N,
            Pfc_min=self.fuel_cell.P_fc_min,
            Pel_min=self.electrolyzer.P_el_min,
        )

        # ── compressor power ─────────────────────────────────────
        m_H2  = self.electrolyzer.hydrogen_rate(P_el)
        P_hc  = compressor_power(m_H2)

        # ── fuel cell hydrogen consumed ──────────────────────────
        m_fc  = self.fuel_cell.hydrogen_consumed(P_fc)

        # ── discard power calculation ────────────────────────────
        P_supply = P_WT + P_PV + max(P_bat, 0) + P_fc
        P_demand = L_e + max(-P_bat, 0) + P_el + P_hc
        P_dis    = max(0.0, P_supply - P_demand)
        self.total_discard += P_dis

        # ── deep OC/OD tracking ──────────────────────────────────
        if 0.90 < self.battery.SOC <= 0.95:
            self.deep_oc_hours += 1
        if 0.30 < self.battery.SOC <= 0.35:
            self.deep_od_hours += 1

        # ── update subsystems ────────────────────────────────────
        self.battery.step(P_bat, self.dt)
        self.h2_tank.step(m_H2, m_fc)

        # ── sell hydrogen if SOCH >= 0.80 ────────────────────────
        sold_kg  = self.h2_tank.sell(self.SELL_QTY)
        H2_rev   = sold_kg * self.FH2

        self.total_H2_produced += m_H2
        self.total_H2_sold_kg  += sold_kg
        self.total_H2_revenue  += H2_rev

        # ── compute reward ───────────────────────────────────────
        R, phi = self._compute_reward(P_bat, P_el, P_fc,
                                       m_H2, sold_kg, P_net,
                                       P_WT, P_PV, P_hc)
        self.total_op_cost += phi

        # ── advance time ─────────────────────────────────────────
        self.t += 1
        done = (self.t >= self.T)

        # ── next state ───────────────────────────────────────────
        if not done:
            nP_WT, nP_PV, nL_e = self._get_renewable(self.t)
        else:
            nP_WT, nP_PV, nL_e = P_WT, P_PV, L_e
        next_state = self._normalise_state(nP_WT, nP_PV, nL_e,
                                           self.battery.SOC, self.h2_tank.SOCH)

        info = dict(
            P_WT=P_WT, P_PV=P_PV, L_e=L_e,
            P_bat=P_bat, P_el=P_el, P_fc=P_fc,
            P_hc=P_hc, P_dis=P_dis,
            m_H2=m_H2, m_fc=m_fc, sold_kg=sold_kg,
            H2_revenue=H2_rev, op_cost=phi,
            SOC=self.battery.SOC, SOCH=self.h2_tank.SOCH,
            reward=R
        )
        return next_state, R, done, info

    def final_stats(self):
        net_H2 = self.total_H2_produced - (
            self.h2_tank.n_H2 - self.init_soch * self.h2_tank.M_max
        )
        total_profit = self.total_H2_revenue - self.total_op_cost
        return dict(
            running_cost      = self.total_op_cost,
            H2_sales_revenue  = self.total_H2_revenue,
            total_profit      = total_profit,
            net_H2_produced   = self.total_H2_produced,
            discard_power     = self.total_discard,
            deep_oc_hours     = self.deep_oc_hours,
            deep_od_hours     = self.deep_od_hours,
        )
