"""
Baseline scheduling strategies
1) Rule-based Control Strategy
2) PSO Energy Scheduling
"""

import numpy as np


# ============================================================
# GLOBAL LIMITS
# ============================================================

P_BAT_MAX = 500.0
P_EL_MAX  = 3000.0
P_FC_MAX  = 300.0


# ============================================================
# POWER BALANCE ENFORCER (CRITICAL)
# ============================================================

def _hc_power_for_el(P_el, Pel_min=600.0):
    return P_el * 0.03 if P_el >= Pel_min else 0.0


def enforce_power_balance(P_wt, P_pv, load, action):
    """
    Adjust actions so that load is ALWAYS satisfied.
    Also accounts for compressor demand and respects FC/EL minimums.
    """

    P_bat, P_el, P_fc = action

    # Apply minimums
    if 0.0 < P_el < 600.0:
        P_el = 0.0
    if 0.0 < P_fc < 30.0:
        P_fc = 30.0

    P_hc    = _hc_power_for_el(P_el)
    bat_dis = max(P_bat, 0)
    bat_ch  = max(-P_bat, 0)

    supply = P_wt + P_pv + P_fc + bat_dis
    demand = load + P_el + P_hc + bat_ch
    diff   = supply - demand

    # ── DEFICIT → increase supply ────────────────────────────────
    if diff < 0:
        deficit = -diff

        add_fc  = min(deficit, P_FC_MAX - P_fc)
        new_fc  = P_fc + add_fc
        if 0.0 < new_fc < 30.0:
            new_fc = 30.0
        actual_fc_add = min(new_fc, P_FC_MAX) - P_fc
        P_fc   += actual_fc_add
        deficit = max(0.0, deficit - actual_fc_add)

        # Recompute after FC
        supply  = P_wt + P_pv + P_fc + bat_dis
        demand  = load + P_el + P_hc + bat_ch
        deficit = max(0.0, demand - supply)

        if deficit > 0:
            add_bat = min(deficit, P_BAT_MAX - bat_dis)
            P_bat  += add_bat

    # ── SURPLUS → electrolyzer, then charge battery ──────────────
    else:
        surplus = diff

        add_el  = min(surplus, P_EL_MAX - P_el)
        new_el  = P_el + add_el
        if 0.0 < new_el < 600.0:
            new_el = 0.0
        old_el  = P_el
        P_el    = new_el
        P_hc    = _hc_power_for_el(P_el)
        surplus = max(0.0, surplus - (P_el + P_hc - old_el))

        if surplus > 0:
            P_bat -= min(surplus, P_BAT_MAX)

    return np.array([P_bat, P_el, P_fc], dtype=np.float32)

    return np.array([P_bat, P_el, P_fc], dtype=np.float32)


# ============================================================
# RULE BASED CONTROLLER
# ============================================================

class ControlStrategy:

    def __init__(self,
                 P_el_N=3000.0,
                 P_fc_N=300.0,
                 P_bat_N=500.0,
                 SOC_min=0.30,
                 SOC_max=0.95,
                 SOCH_min=0.20,
                 SOCH_max=0.90):

        self.P_el_N = P_el_N
        self.P_fc_N = P_fc_N
        self.P_bat_N = P_bat_N
        self.SOC_min = SOC_min
        self.SOC_max = SOC_max
        self.SOCH_min = SOCH_min
        self.SOCH_max = SOCH_max

    def get_action(self, P_net, SOC, SOCH):

        P_bat = 0.0
        P_el  = 0.0
        P_fc  = 0.0

        # ----------------------------------------------------
        # SURPLUS
        # ----------------------------------------------------
        if P_net > 0:

            surplus = P_net

            if SOCH < self.SOCH_max:
                P_el = min(surplus, self.P_el_N)
                surplus -= P_el

            if surplus > 0 and SOC < self.SOC_max:
                charge = min(surplus, self.P_bat_N)
                P_bat = -charge
                surplus -= charge

        # ----------------------------------------------------
        # DEFICIT
        # ----------------------------------------------------
        else:

            deficit = abs(P_net)

            if SOC > self.SOC_min:
                discharge = min(deficit, self.P_bat_N)
                P_bat = discharge
                deficit -= discharge

            if deficit > 0 and SOCH > self.SOCH_min:
                P_fc = min(deficit, self.P_fc_N)
                deficit -= P_fc

        return np.array([P_bat, P_el, P_fc], dtype=np.float32)


# ============================================================
# PSO OPTIMIZER
# ============================================================

class PSOScheduler:

    def __init__(self,
                 n_particles=30,
                 n_iter=40,
                 w=0.6,
                 c1=1.7,
                 c2=1.7):

        self.n_particles = n_particles
        self.n_iter = n_iter
        self.w = w
        self.c1 = c1
        self.c2 = c2

        self.lb = np.array([-500.0, 0.0, 0.0])
        self.ub = np.array([ 500.0, 3000.0, 300.0])

    def optimise(self, objective):

        dim = 3

        pos = np.random.uniform(self.lb, self.ub,
                                (self.n_particles, dim))

        vel = np.zeros_like(pos)

        pbest = pos.copy()
        pbest_val = np.array([objective(p) for p in pos])

        gbest = pbest[np.argmax(pbest_val)]
        gbest_val = np.max(pbest_val)

        for _ in range(self.n_iter):

            r1 = np.random.rand(self.n_particles, dim)
            r2 = np.random.rand(self.n_particles, dim)

            vel = (self.w * vel
                   + self.c1 * r1 * (pbest - pos)
                   + self.c2 * r2 * (gbest - pos))

            pos = np.clip(pos + vel, self.lb, self.ub)

            vals = np.array([objective(p) for p in pos])

            improved = vals > pbest_val

            pbest[improved] = pos[improved]
            pbest_val[improved] = vals[improved]

            idx = np.argmax(pbest_val)

            if pbest_val[idx] > gbest_val:
                gbest = pbest[idx].copy()
                gbest_val = pbest_val[idx]

        return gbest


# ============================================================
# PSO AGENT
# ============================================================

class PSOAgent:

    def __init__(self, env):

        self.env = env
        self.pso = PSOScheduler()

    def select_action(self, state, add_noise=False):

        P_WT = state[0] * 7000.0
        P_PV = state[1] * 7000.0
        Load = state[2] * 4000.0
        SOC  = state[3]
        SOCH = state[4]

        P_net = P_WT + P_PV - Load

        def objective(action):

            P_bat, P_el, P_fc = action

            # Correct physics balance
            balance = P_net + P_fc + P_bat - P_el

            # heavy penalty
            penalty = -abs(balance) * 10

            # hydrogen reward
            H2_reward = max(P_el - 600, 0) * 0.015

            # SOC constraint
            new_soc = SOC + (P_bat / 1000) * 0.01
            soc_penalty = 0
            if new_soc < 0.30 or new_soc > 0.95:
                soc_penalty = -5

            # SOCH constraint
            new_soch = SOCH + (P_el / 3000) * 0.01
            soch_penalty = 0
            if new_soch < 0.20 or new_soch > 0.90:
                soch_penalty = -5

            return penalty + H2_reward + soc_penalty + soch_penalty

        action = self.pso.optimise(objective)

        # enforce physics
        action = enforce_power_balance(P_WT, P_PV, Load, action)

        return action