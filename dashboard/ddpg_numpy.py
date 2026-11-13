"""
NumPy-only DDPG implementation
Corrected with power-balance enforcement
"""

import numpy as np
from collections import deque
import random


# ============================================================
# SYSTEM LIMITS
# ============================================================

P_BAT_MAX = 500.0
P_EL_MAX  = 3000.0
P_FC_MAX  = 300.0


# ============================================================
# POWER BALANCE ENFORCER
# ============================================================

def _hc_power_for_el(P_el, Pel_min=600.0):
    return P_el * 0.03 if P_el >= Pel_min else 0.0


def enforce_power_balance(P_wt, P_pv, load, action):
    """Adjust actions so load is ALWAYS satisfied, including compressor demand."""

    P_bat, P_el, P_fc = action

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

    if diff < 0:
        deficit = -diff

        add_fc  = min(deficit, P_FC_MAX - P_fc)
        new_fc  = P_fc + add_fc
        if 0.0 < new_fc < 30.0:
            new_fc = 30.0
        P_fc    = min(new_fc, P_FC_MAX)

        supply  = P_wt + P_pv + P_fc + bat_dis
        demand  = load + P_el + P_hc + bat_ch
        deficit = max(0.0, demand - supply)

        if deficit > 0:
            P_bat += min(deficit, P_BAT_MAX - bat_dis)

    else:
        surplus = diff

        add_el = min(surplus, P_EL_MAX - P_el)
        new_el = P_el + add_el
        if 0.0 < new_el < 600.0:
            new_el = 0.0
        old_el = P_el
        P_el   = new_el
        P_hc   = _hc_power_for_el(P_el)
        surplus = max(0.0, surplus - (P_el + P_hc - old_el))

        if surplus > 0:
            P_bat -= min(surplus, P_BAT_MAX)

    return np.array([P_bat, P_el, P_fc], dtype=np.float32)

    return np.array([P_bat, P_el, P_fc], dtype=np.float32)


# ============================================================
# SIMPLE MLP
# ============================================================

class NumpyMLP:

    def __init__(self, layer_dims, activations):

        self.weights = []
        self.biases = []
        self.activations = activations

        for i in range(len(layer_dims) - 1):

            fan_in = layer_dims[i]
            fan_out = layer_dims[i + 1]

            scale = np.sqrt(2.0 / fan_in)

            self.weights.append(np.random.randn(fan_in, fan_out) * scale)
            self.biases.append(np.zeros(fan_out))

    def forward(self, x):

        for W, b, act in zip(self.weights, self.biases, self.activations):

            x = x @ W + b

            if act == 'relu':
                x = np.maximum(0, x)

            elif act == 'tanh':
                x = np.tanh(x)

        return x

    def copy(self):

        m = NumpyMLP.__new__(NumpyMLP)
        m.activations = list(self.activations)
        m.weights = [w.copy() for w in self.weights]
        m.biases = [b.copy() for b in self.biases]
        return m


def soft_update(src, tgt, tau):

    for i in range(len(src.weights)):

        tgt.weights[i] = tau * src.weights[i] + (1 - tau) * tgt.weights[i]
        tgt.biases[i]  = tau * src.biases[i]  + (1 - tau) * tgt.biases[i]


# ============================================================
# ACTION SCALING
# ============================================================

ACTION_SCALE  = np.array([500.0, 1500.0, 150.0], dtype=np.float32)
ACTION_OFFSET = np.array([0.0, 1500.0, 150.0], dtype=np.float32)

def scale_action(raw):
    return raw * ACTION_SCALE + ACTION_OFFSET

def unscale_action(phys):
    return (phys - ACTION_OFFSET) / (ACTION_SCALE + 1e-9)


# ============================================================
# REPLAY BUFFER
# ============================================================

class ReplayBuffer:

    def __init__(self, capacity=100000):
        self.buf = deque(maxlen=capacity)

    def push(self, s, a, r, ns, d):
        self.buf.append((s.copy(), a.copy(), float(r), ns.copy(), float(d)))

    def sample(self, n):

        batch = random.sample(self.buf, n)

        s, a, r, ns, d = zip(*batch)

        return (
            np.stack(s),
            np.stack(a),
            np.array(r).reshape(-1,1),
            np.stack(ns),
            np.array(d).reshape(-1,1)
        )

    def __len__(self):
        return len(self.buf)


# ============================================================
# NUMPY DDPG AGENT
# ============================================================

class DDPGAgentNumpy:

    def __init__(self,
                 state_dim,
                 action_dim,
                 buffer_size=100000,
                 batch_size=64,
                 gamma=0.99,
                 tau=0.005,
                 lr_actor=1e-4,
                 lr_critic=1e-3,
                 noise_std=0.2):

        self.gamma = gamma
        self.tau = tau
        self.batch_size = batch_size
        self.noise_std = noise_std
        self.lr_actor = lr_actor
        self.lr_critic = lr_critic

        H = 128

        self.actor = NumpyMLP([state_dim, H, H, action_dim],
                              ['relu','relu','tanh'])

        self.actor_target = self.actor.copy()

        self.critic = NumpyMLP([state_dim + action_dim, H, H, 1],
                               ['relu','relu','linear'])

        self.critic_target = self.critic.copy()

        self.replay = ReplayBuffer(buffer_size)
    def save(self, path):
        import pickle

        data = {
        "actor_w": self.actor.weights,
        "actor_b": self.actor.biases,
        "critic_w": self.critic.weights,
        "critic_b": self.critic.biases,
        }

        with open(path, "wb") as f:
            pickle.dump(data, f)


    def load(self, path):
        import pickle

        with open(path, "rb") as f:
            data = pickle.load(f)

        self.actor.weights = data["actor_w"]
        self.actor.biases  = data["actor_b"]
        self.critic.weights = data["critic_w"]
        self.critic.biases  = data["critic_b"]

        # sync targets
        self.actor_target = self.actor.copy()
        self.critic_target = self.critic.copy()


    # ============================================================
    # ACTION SELECTION
    # ============================================================

    def select_action(self, state, add_noise=True):

        raw = self.actor.forward(state.reshape(1,-1))[0]

        if add_noise:
            raw += np.random.normal(0, self.noise_std, size=raw.shape)

        raw = np.clip(raw, -1, 1)

        action = scale_action(raw.astype(np.float32))

        # --------------------------------------------------------
        # CRITICAL: enforce power balance
        # --------------------------------------------------------

        P_WT = state[0] * 7000
        P_PV = state[1] * 7000
        Load = state[2] * 4000

        action = enforce_power_balance(P_WT, P_PV, Load, action)

        return action


    def store(self, s, a, r, ns, d):

        self.replay.push(
            s,
            unscale_action(np.array(a, dtype=np.float32)),
            r,
            ns,
            d
        )


    # ============================================================
    # UPDATE
    # ============================================================

    def update(self):

        if len(self.replay) < self.batch_size:
            return None, None

        s, a, r, ns, d = self.replay.sample(self.batch_size)

        B = self.batch_size

        # Critic update
        a_next = np.array([
            self.actor_target.forward(ns[i:i+1])[0]
            for i in range(B)
        ])

        q_next = self.critic_target.forward(
            np.concatenate([ns, a_next], axis=1)
        )

        g_t = r + self.gamma * q_next * (1 - d)

        sa = np.concatenate([s, a], axis=1)

        # forward pass manually to get hidden layer
        h1 = np.maximum(0, sa @ self.critic.weights[0] + self.critic.biases[0])
        h2 = np.maximum(0, h1 @ self.critic.weights[1] + self.critic.biases[1])

        q   = h2 @ self.critic.weights[2] + self.critic.biases[2]

        td = g_t - q

        # correct gradient for final layer
        grad_W = (h2.T @ td) / B
        grad_b = td.mean(axis=0)

        self.critic.weights[2] += self.lr_critic * grad_W
        self.critic.biases[2]  += self.lr_critic * grad_b

        critic_loss = float(np.mean(td**2))


        # Actor update (simple policy improvement)

        base_actions = np.array([
            self.actor.forward(s[i:i+1])[0]
            for i in range(B)
        ])

        q_base = self.critic.forward(
            np.concatenate([s, base_actions], axis=1)
        ).mean()

        perturb = np.random.randn(*self.actor.weights[-1].shape)*0.02

        self.actor.weights[-1] += perturb

        new_actions = np.array([
            self.actor.forward(s[i:i+1])[0]
            for i in range(B)
        ])

        q_new = self.critic.forward(
            np.concatenate([s, new_actions], axis=1)
        ).mean()

        if q_new > q_base:
            self.actor.weights[-1] += self.lr_actor * perturb
        else:
            self.actor.weights[-1] -= perturb

        actor_loss = float(-q_base)

        soft_update(self.actor, self.actor_target, self.tau)
        soft_update(self.critic, self.critic_target, self.tau)

        return critic_loss, actor_loss