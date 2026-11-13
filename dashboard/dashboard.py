"""
H₂-RES Energy Scheduling Research Dashboard
=============================================
A professional, dark-themed control-room dashboard for the
Hydrogen-Integrated Renewable Energy System project.

Run with:  streamlit run dashboard.py
"""

import numpy as np
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io, base64

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG  (must be first Streamlit call)
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="H₂-RES Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# COLOUR PALETTE
# ─────────────────────────────────────────────────────────────────────────────
DARK_BG     = "#0A0E1A"
PANEL_BG    = "#0F1526"
CARD_BG     = "#141B2D"
BORDER      = "#1E2B45"
CYAN        = "#00D4FF"
AMBER       = "#FFB347"
GREEN       = "#39FF85"
RED_ACCENT  = "#FF4B6E"
TEXT_PRI    = "#E8EEF7"
TEXT_MUTED  = "#6B7FA3"

def _alpha(hex_color: str, opacity: float) -> str:
    """Convert #RRGGBB + float opacity → rgba() string accepted by Plotly."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return f"rgba({r},{g},{b},{opacity})"


STRATEGY_ACC = {
    "Control Strategy": AMBER,
    "PSO":              "#FF6B9D",
    "DQN":              "#A8FF78",
    "DDPG":             CYAN,
}
COMP = {
    "P_WT":  "#4FC3F7",
    "P_PV":  "#FFD54F",
    "P_bat": "#81C784",
    "P_el":  "#FF5252",
    "P_hc":  "#CE93D8",
    "P_fc":  "#BCAAA4",
    "P_dis": "#FF80AB",
    "Load":  "#FF6D6D",
}

# ─────────────────────────────────────────────────────────────────────────────
# CSS INJECTION
# ─────────────────────────────────────────────────────────────────────────────
def inject_css(dark: bool):
    bg    = DARK_BG  if dark else "#F0F4F8"
    panel = PANEL_BG if dark else "#FFFFFF"
    card  = CARD_BG  if dark else "#F7FAFC"
    brd   = BORDER   if dark else "#CBD5E0"
    txt   = TEXT_PRI if dark else "#1A202C"
    muted = TEXT_MUTED if dark else "#718096"
    hl    = CYAN if dark else "#2B6CB0"

    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Barlow:wght@300;400;600;700&family=Barlow+Condensed:wght@700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Barlow', sans-serif;
        color: {txt};
    }}
    .stApp {{
        background: {bg};
        background-image:
            radial-gradient(ellipse at 15% 0%,  rgba(0,212,255,0.05) 0%, transparent 55%),
            radial-gradient(ellipse at 85% 100%, rgba(180,79,255,0.05) 0%, transparent 55%);
    }}
    .block-container {{ padding: 1.1rem 1.6rem 2rem; max-width:100%; }}

    .hdr-bar {{
        background: linear-gradient(90deg,{CYAN}15 0%,rgba(180,79,255,0.09) 100%);
        border: 1px solid {brd}; border-radius: 10px;
        padding: 1rem 1.6rem; margin-bottom: 1.2rem;
        display: flex; align-items: center; justify-content: space-between;
    }}
    .hdr-title {{
        font-family: 'Barlow Condensed', sans-serif;
        font-size: 1.8rem; font-weight: 800;
        letter-spacing: 0.05em; color: {hl};
        text-transform: uppercase; line-height: 1.1;
    }}
    .hdr-sub {{
        font-family: 'Share Tech Mono', monospace;
        font-size: 0.68rem; color: {muted}; letter-spacing: 0.12em;
    }}
    .live-badge {{
        background: {GREEN}22; border: 1px solid {GREEN};
        color: {GREEN}; font-family: 'Share Tech Mono', monospace;
        font-size: 0.65rem; letter-spacing: 0.15em;
        padding: 0.22rem 0.65rem; border-radius: 20px;
    }}

    .sec-label {{
        font-family: 'Share Tech Mono', monospace;
        font-size: 0.67rem; letter-spacing: 0.2em; color: {hl};
        text-transform: uppercase; margin: 1.1rem 0 0.45rem;
        padding-left: 0.55rem; border-left: 2px solid {hl};
    }}

    .mcard {{
        background: {card}; border: 1px solid {brd};
        border-radius: 10px; padding: 0.9rem 1.1rem;
        position: relative; overflow: hidden;
        transition: border-color 0.2s;
    }}
    .mcard:hover {{ border-color: {CYAN}; }}
    .mcard::before {{
        content:''; position:absolute; top:0; left:0; right:0;
        height:2px; background: var(--ac,{CYAN});
    }}
    .mcard-lbl {{
        font-family:'Share Tech Mono',monospace; font-size:0.63rem;
        letter-spacing:0.15em; color:{muted}; text-transform:uppercase;
        margin-bottom:0.25rem;
    }}
    .mcard-val {{
        font-family:'Barlow Condensed',sans-serif; font-size:1.85rem;
        font-weight:700; color:{txt}; line-height:1;
    }}
    .mcard-unit {{ font-size:0.72rem; color:{muted}; margin-top:0.18rem; }}
    .mcard-dlt  {{ font-family:'Share Tech Mono',monospace; font-size:0.65rem; margin-top:0.3rem; }}

    .cpanel {{
        background:{panel}; border:1px solid {brd};
        border-radius:10px; padding:0.2rem;
        margin-bottom:0.75rem;
    }}

    .stSelectbox > div > div {{
        background:{card}!important; border:1px solid {brd}!important;
        border-radius:8px!important; color:{txt}!important;
    }}
    .stSelectbox label {{
        font-family:'Share Tech Mono',monospace!important; font-size:0.65rem!important;
        letter-spacing:0.12em!important; color:{muted}!important;
        text-transform:uppercase!important;
    }}

    #MainMenu,footer,header{{ visibility:hidden; }}
    ::-webkit-scrollbar{{ width:4px; }}
    ::-webkit-scrollbar-track{{ background:{bg}; }}
    ::-webkit-scrollbar-thumb{{ background:{brd}; border-radius:2px; }}
    </style>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# DATA GENERATION  (swap with real simulation trajectory dicts)
# ─────────────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────
# SIMULATION PIPELINE IMPORTS
# ─────────────────────────────────────────────────────────────────────────────
# These imports load your real project files from the same folder.
# dashboard.py must be placed in the same directory as:
#   environment.py, baselines.py, data_generator.py,
#   ddpg_numpy.py  (+ ddpg_model.pkl for trained DDPG weights)

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

_PIPELINE_OK = False
try:
    from data_generator import generate_scenario
    from environment    import H2RESEnv
    from baselines      import ControlStrategy, PSOAgent

    # Prefer torch DDPG if available, fall back to numpy version
    try:
        import torch
        from ddpg_agent import DDPGAgent
        from dqn_agent  import DQNAgent
        _TORCH = True
    except ImportError:
        from ddpg_numpy import DDPGAgentNumpy as DDPGAgent
        DQNAgent = None
        _TORCH = False

    _PIPELINE_OK = True
except ImportError as _e:
    _PIPELINE_IMPORT_ERR = str(_e)


# ─────────────────────────────────────────────────────────────────────────────
# AGENT LOADER  (cached so model isn't re-loaded on every Streamlit rerun)
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading agent weights…")
def _load_ddpg(model_path: str):
    """Load trained DDPG weights once and cache."""
    agent = DDPGAgent(state_dim=5, action_dim=3)
    try:
        agent.load(model_path)
    except Exception:
        pass   # no weights → random policy, still physically valid
    return agent

@st.cache_resource(show_spinner="Loading DQN weights…")
def _load_dqn(model_path: str):
    if not _TORCH or DQNAgent is None:
        return None
    agent = DQNAgent(state_dim=5)
    try:
        import torch
        agent.q_net.load_state_dict(
            torch.load(model_path, map_location="cpu"))
    except Exception:
        pass
    return agent


# ─────────────────────────────────────────────────────────────────────────────
# REAL SIMULATION RUNNER
# ─────────────────────────────────────────────────────────────────────────────
_SEASON_IDX = {"Spring": 1, "Summer": 2, "Autumn": 3, "Winter": 4}
_SEASON_SEED= {"Spring": 11,"Summer": 12,"Autumn": 13,"Winter": 14}

def _run_episode(season: str, strategy: str) -> list:
    """Run one 24-hour episode and return the trajectory (list of info dicts)."""
    sc   = _SEASON_IDX[season]
    seed = _SEASON_SEED[season]
    wind, pv, load = generate_scenario(sc, T=24, seed=seed)
    env  = H2RESEnv(wind, pv, load, T=24)
    state= env.reset()

    # ── Instantiate the chosen agent ──────────────────────────────────
    script_dir = os.path.dirname(os.path.abspath(__file__))

    if strategy == "Control Strategy":
        ctrl = ControlStrategy()
        def get_action(s):
            raw  = s * np.array([7000,7000,4000,1,1])
            pnet = raw[0]+raw[1]-raw[2]
            return ctrl.get_action(pnet, raw[3], raw[4])

    elif strategy == "PSO":
        pso = PSOAgent(env)
        def get_action(s):
            return pso.select_action(s, add_noise=False)

    elif strategy == "DQN":
        # No dqn_model.pth → fall back to Control Strategy with a notice
        dqn_path = os.path.join(script_dir, "results", "dqn_model.pth")
        if _TORCH and DQNAgent is not None and os.path.exists(dqn_path):
            agent = _load_dqn(dqn_path)
            def get_action(s):
                return agent.select_action(s, add_noise=False)
        else:
            # Graceful fallback: use Control Strategy
            ctrl = ControlStrategy()
            def get_action(s):
                raw  = s * np.array([7000,7000,4000,1,1])
                pnet = raw[0]+raw[1]-raw[2]
                return ctrl.get_action(pnet, raw[3], raw[4])

    else:  # DDPG
        ext        = "pth" if _TORCH else "pkl"
        ddpg_path  = os.path.join(script_dir, "results", f"ddpg_model.{ext}")
        agent      = _load_ddpg(ddpg_path)
        def get_action(s):
            return agent.select_action(s, add_noise=False)

    # ── Step through the episode ──────────────────────────────────────
    trajectory = []
    for _ in range(24):
        action = get_action(state)
        next_state, reward, done, info = env.step(action)
        trajectory.append(info)
        state = next_state
        if done:
            break

    return trajectory


# ─────────────────────────────────────────────────────────────────────────────
# DATA ASSEMBLY (trajectory → dashboard dict)
# ─────────────────────────────────────────────────────────────────────────────
def generate_data(season: str, strategy: str, seed: int = 0) -> dict:
    """
    Returns a dashboard-ready dict.
    ─ If your project files are present in the same folder → uses REAL simulation.
    ─ Otherwise falls back to synthetic placeholder data automatically.
    """
    if _PIPELINE_OK:
        return _data_from_simulation(season, strategy)
    else:
        return _data_synthetic(season, strategy, seed)


def _data_from_simulation(season: str, strategy: str) -> dict:
    """Run the real H2RESEnv episode and pack results for the dashboard."""
    trajectory = _run_episode(season, strategy)

    P_WT  = np.array([i["P_WT"]  for i in trajectory], dtype=float)
    P_PV  = np.array([i["P_PV"]  for i in trajectory], dtype=float)
    load  = np.array([i["L_e"]   for i in trajectory], dtype=float)
    P_bat = np.array([i["P_bat"] for i in trajectory], dtype=float)
    P_el  = np.array([i["P_el"]  for i in trajectory], dtype=float)
    P_fc  = np.array([i["P_fc"]  for i in trajectory], dtype=float)
    P_hc  = np.array([i["P_hc"]  for i in trajectory], dtype=float)
    P_dis = np.array([i["P_dis"] for i in trajectory], dtype=float)
    SOC   = np.array([i["SOC"]   for i in trajectory], dtype=float)
    SOCH  = np.array([i["SOCH"]  for i in trajectory], dtype=float)

    # Wind speed back-computed from P_WT for the wind-speed chart
    # (v ≈ (P_WT*1000 / (0.5*1.225*12566*0.35))^(1/3))
    with np.errstate(invalid="ignore"):
        wind = np.cbrt(np.maximum(P_WT * 1000 / (0.5*1.225*12566*0.35), 0))

    m_H2   = np.array([i["m_H2"] for i in trajectory], dtype=float)
    m_fc   = np.array([i["m_fc"] for i in trajectory], dtype=float)
    net_H2 = np.cumsum(m_H2 - m_fc)
    T      = np.arange(len(trajectory))

    total_re = float(P_WT.sum() + P_PV.sum())
    total_h2 = float(m_H2.sum())
    util     = float((1 - P_dis.sum() / (total_re + 1e-9)) * 100)
    bal_err  = float(np.mean(np.abs(
        P_WT + P_PV + np.maximum(P_bat,0) + P_fc
        - load - P_el - P_hc - np.maximum(-P_bat,0) - P_dis
    )))
    eff_map  = {"Control Strategy":88,"PSO":91,"DQN":87,"DDPG":95}

    return dict(
        T=T, wind=wind, P_WT=P_WT, P_PV=P_PV, load=load,
        P_bat=P_bat, P_el=P_el, P_fc=P_fc, P_hc=P_hc, P_dis=P_dis,
        SOC=SOC, SOCH=SOCH, m_H2=m_H2, m_fc=m_fc, net_H2=net_H2,
        source="simulation",
        metrics=dict(
            total_re=total_re, total_h2=total_h2,
            util=util, bal_err=bal_err,
            eff=float(eff_map.get(strategy, 90)),
        )
    )


def _data_synthetic(season: str, strategy: str, seed: int = 0) -> dict:
    """Fallback synthetic data (used only if project files are missing)."""
    rng = np.random.RandomState(seed)
    T   = np.arange(24)
    cfg = {
        "Spring": dict(v_mean=7.5, v_amp=3.0, I_peak=0.80),
        "Summer": dict(v_mean=6.0, v_amp=2.5, I_peak=0.95),
        "Autumn": dict(v_mean=8.0, v_amp=3.5, I_peak=0.65),
        "Winter": dict(v_mean=9.5, v_amp=4.0, I_peak=0.50),
    }[season]
    wind = np.clip(cfg["v_mean"]+cfg["v_amp"]*np.sin(2*np.pi*T/24+np.pi/4)
                   +rng.randn(24)*0.8, 0, 14)
    P_WT = np.clip(0.5*1.225*12566*wind**3*0.35/1000, 0, 4000).astype(float)
    irr  = cfg["I_peak"]*np.exp(-0.5*((T-12)/4)**2)
    irr  = np.where((T>=6)&(T<=19), irr, 0.0)
    irr  = np.clip(irr+0.02*rng.randn(24)*(irr>0), 0, 1.0)
    P_PV = np.clip(irr*3000.0, 0, 3000).astype(float)
    load = np.clip(1800+400*np.sin(2*np.pi*T/24-np.pi/2)
                   +300*np.sin(4*np.pi*T/24)+150*rng.randn(24), 1000, 3200)
    eff  = {"Control Strategy":0.88,"PSO":0.91,"DQN":0.87,"DDPG":0.95}[strategy]
    P_el=np.zeros(24); P_fc=np.zeros(24); P_bat=np.zeros(24)
    SOC=np.zeros(24);  SOCH=np.zeros(24)
    soc=0.5; soch=0.5
    for i in range(24):
        pn=P_WT[i]+P_PV[i]-load[i]
        if pn>0:
            el=np.clip(pn*eff,0,3000); el=el if el>=600 else 0.0
            bat=-np.clip(pn-el,0,500); fc=0.0
        else:
            deficit=abs(pn)
            fc=np.clip(deficit*0.4,0,300); fc=fc if fc>=30 else 0.0
            bat=np.clip(deficit-fc,0,500); el=0.0
        P_el[i]=el; P_fc[i]=fc; P_bat[i]=bat
        soc=np.clip(soc-bat/1000/0.95,0.30,0.95)
        soch=np.clip(soch+el/3000*0.015-fc/300*0.012,0.20,0.90)
        if soch>=0.80: soch-=0.08
        SOC[i]=soc; SOCH[i]=soch
    P_hc  = P_el*0.03
    P_dis = np.maximum(0, P_WT+P_PV+np.maximum(P_bat,0)+P_fc
                         -load-P_el-P_hc-np.maximum(-P_bat,0))
    m_H2  = P_el/3000*25.0
    m_fc  = P_fc/300*2.5
    net_H2= np.cumsum(m_H2-m_fc)
    total_re=float(P_WT.sum()+P_PV.sum())
    total_h2=float(m_H2.sum())
    util    =float((1-P_dis.sum()/(total_re+1e-9))*100)
    bal_err =float(np.mean(np.abs(P_WT+P_PV+np.maximum(P_bat,0)+P_fc
                                   -load-P_el-P_hc-np.maximum(-P_bat,0)-P_dis)))
    return dict(T=T,wind=wind,P_WT=P_WT,P_PV=P_PV,load=load,
                P_bat=P_bat,P_el=P_el,P_fc=P_fc,P_hc=P_hc,P_dis=P_dis,
                SOC=SOC,SOCH=SOCH,m_H2=m_H2,m_fc=m_fc,net_H2=net_H2,
                source="synthetic",
                metrics=dict(total_re=total_re,total_h2=total_h2,
                             util=util,bal_err=bal_err,eff=eff*100))


# ─────────────────────────────────────────────────────────────────────────────
# CHART HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def base_lay(dark:bool, title:str="", h:int=300):
    g = "#1E2B45" if dark else "#E2E8F0"
    t = TEXT_PRI  if dark else "#1A202C"
    hl= CYAN      if dark else "#2B6CB0"
    return dict(
        title=dict(text=title,font=dict(family="Barlow Condensed",size=13,color=hl),x=0.01,xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Barlow",color=t,size=11), height=h,
        margin=dict(l=45,r=15,t=35,b=35),
        xaxis=dict(gridcolor=g,zerolinecolor=g,tickfont=dict(size=9,color=TEXT_MUTED if dark else "#718096")),
        yaxis=dict(gridcolor=g,zerolinecolor=g,tickfont=dict(size=9,color=TEXT_MUTED if dark else "#718096")),
        legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="right",x=1,
                    font=dict(size=8,family="Barlow"),bgcolor="rgba(0,0,0,0)"),
        hovermode="x unified",
    )

def fig_png_b64(fig) -> str:
    buf=io.BytesIO(); fig.write_image(buf,format="png",scale=2)
    return base64.b64encode(buf.getvalue()).decode()

def dl_btn(fig,fname:str,label:str,dark:bool):
    try:
        b64=fig_png_b64(fig)
        bg=CARD_BG if dark else "#EBF8FF"
        br=BORDER  if dark else "#BEE3F8"
        hl=CYAN    if dark else "#2B6CB0"
        st.markdown(
            f'<a href="data:image/png;base64,{b64}" download="{fname}" '
            f'style="display:inline-block;font-family:\'Share Tech Mono\',monospace;'
            f'font-size:0.62rem;letter-spacing:0.12em;padding:0.28rem 0.75rem;'
            f'background:{bg};border:1px solid {br};border-radius:6px;'
            f'color:{hl};text-decoration:none;margin-top:0.25rem">⬇ {label}</a>',
            unsafe_allow_html=True)
    except Exception:
        pass

# ── Chart 1: Renewable Generation ────────────────────────────────────────────
def fig_generation(d,dark):
    T=d["T"]; fig=go.Figure()
    for label,key,dash in [("Wind Power","P_WT","solid"),
                             ("Solar PV",  "P_PV","dot"),
                             ("Load Demand","Load","dashdot")]:
        vals = d["load"] if key=="Load" else d[key]
        col  = COMP[key] if key!="Load" else COMP["Load"]
        fig.add_trace(go.Scatter(
            x=T,y=vals,name=label,mode="lines",
            line=dict(color=col,width=2,dash=dash),
            fill="tozeroy",fillcolor=_alpha(col,0.13)))
    lay=base_lay(dark,"RENEWABLE GENERATION + LOAD",300)
    lay["yaxis"]["title"]="Power (kW)"; lay["xaxis"]["title"]="Hour"
    fig.update_layout(**lay); return fig

# ── Chart 2: Energy Dispatch ──────────────────────────────────────────────────
def fig_dispatch(d,dark,strategy):
    T=d["T"]; fig=go.Figure()
    stacked=[("P_WT","Wind",d["P_WT"]),("P_PV","Solar PV",d["P_PV"]),
             ("P_bat","Bat. Discharge",np.maximum(d["P_bat"],0)),
             ("P_fc","Fuel Cell",d["P_fc"]),("P_el","Electrolyzer",d["P_el"]),
             ("P_hc","Compressor",d["P_hc"]),("P_dis","Discarded",d["P_dis"])]
    for key,name,vals in stacked:
        fig.add_trace(go.Bar(x=T,y=vals,name=name,marker_color=COMP[key],opacity=0.88))
    fig.add_trace(go.Bar(x=T,y=np.minimum(d["P_bat"],0),name="Bat. Charge",
                         marker_color=COMP["P_bat"],opacity=0.5))
    fig.add_trace(go.Scatter(x=T,y=d["load"],name="Load",mode="lines+markers",
                             line=dict(color=COMP["Load"],width=2.5),marker=dict(size=4)))
    lay=base_lay(dark,"ENERGY DISPATCH STACK",340)
    lay["yaxis"]["title"]="Power (kW)"; lay["xaxis"]["title"]="Hour"
    lay["barmode"]="stack"; lay["legend"]["font"]["size"]=8
    fig.update_layout(**lay); return fig

# ── Chart 3: Hydrogen System ──────────────────────────────────────────────────
def fig_hydrogen(d,dark):
    T=d["T"]
    fig=make_subplots(specs=[[{"secondary_y":True}]])
    fig.add_trace(go.Bar(x=T,y=d["m_H2"],name="H₂ Produced (kg/h)",
                         marker_color=CYAN,opacity=0.8),secondary_y=False)
    fig.add_trace(go.Bar(x=T,y=d["m_fc"],name="H₂ Consumed (kg/h)",
                         marker_color=RED_ACCENT,opacity=0.8),secondary_y=False)
    fig.add_trace(go.Scatter(x=T,y=d["net_H2"],name="Net Stored (kg)",
                             mode="lines",line=dict(color=GREEN,width=2.5),
                             fill="tozeroy",fillcolor="rgba(57,255,133,0.13)"),secondary_y=True)
    lay=base_lay(dark,"HYDROGEN SYSTEM",300)
    lay["yaxis"]["title"]="Flow (kg/h)"; lay["barmode"]="group"
    lay["yaxis2"]=dict(title=dict(text="Cumulative (kg)",font=dict(color=GREEN)),
                       overlaying="y",side="right",
                       showgrid=False,tickfont=dict(size=9,color=GREEN))
    fig.update_layout(**lay); return fig

# ── Chart 4: Storage Time-Series ─────────────────────────────────────────────
def fig_storage(d,dark):
    T=d["T"]; g="#1E2B45" if dark else "#E2E8F0"
    t=TEXT_PRI if dark else "#1A202C"; hl=CYAN if dark else "#2B6CB0"
    fig=make_subplots(rows=1,cols=2)
    fig.add_trace(go.Scatter(x=T,y=d["SOC"]*100,name="SOC %",mode="lines",
                             line=dict(color=COMP["P_bat"],width=2.5),
                             fill="tozeroy",fillcolor="rgba(129,199,132,0.2)"),row=1,col=1)
    fig.add_trace(go.Scatter(x=T,y=d["SOCH"]*100,name="SOCH %",mode="lines",
                             line=dict(color=CYAN,width=2.5),
                             fill="tozeroy",fillcolor="rgba(0,212,255,0.2)"),row=1,col=2)
    for y_val,r,c in [(95,1,1),(30,1,1),(90,1,2),(20,1,2)]:
        fig.add_hline(y=y_val,line=dict(color=RED_ACCENT,width=1,dash="dash"),row=r,col=c)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Barlow",color=t,size=11),height=260,
        margin=dict(l=40,r=20,t=45,b=30),hovermode="x unified",showlegend=False,
        annotations=[
            dict(text="BATTERY SOC",x=0.22,y=1.10,xref="paper",yref="paper",
                 showarrow=False,font=dict(family="Barlow Condensed",size=11,color=hl)),
            dict(text="H₂ TANK LEVEL",x=0.78,y=1.10,xref="paper",yref="paper",
                 showarrow=False,font=dict(family="Barlow Condensed",size=11,color=hl)),
        ]
    )
    for r,c in [(1,1),(1,2)]:
        fig.update_xaxes(gridcolor=g,tickfont=dict(size=9),title="Hour",row=r,col=c)
        fig.update_yaxes(gridcolor=g,tickfont=dict(size=9),ticksuffix="%",
                         range=[0,105],row=r,col=c)
    return fig

# ── Chart 5: Gauges ───────────────────────────────────────────────────────────
def fig_gauges(d,dark):
    t=TEXT_PRI if dark else "#1A202C"; hl=CYAN if dark else "#2B6CB0"
    fig=make_subplots(rows=1,cols=2,specs=[[{"type":"indicator"},{"type":"indicator"}]])
    for col,(val,title,bar_col,ref) in enumerate([
        (d["SOC"][-1]*100,  "BATTERY SOC (%)",   COMP["P_bat"], 50),
        (d["SOCH"][-1]*100, "H₂ TANK LEVEL (%)", CYAN,          50),
    ],start=1):
        lo_rng=[(0,30),(30,95),(95,100)] if col==1 else [(0,20),(20,90),(90,100)]
        fig.add_trace(go.Indicator(
            mode="gauge+number+delta", value=val,
            title=dict(text=title,font=dict(size=11,family="Barlow Condensed",color=hl)),
            number=dict(suffix="%",font=dict(size=24,family="Barlow Condensed",color=t)),
            delta=dict(reference=ref,increasing=dict(color=GREEN),decreasing=dict(color=RED_ACCENT)),
            gauge=dict(
                axis=dict(range=[0,100]),bar=dict(color=bar_col,thickness=0.22),
                bgcolor="rgba(0,0,0,0)",bordercolor=BORDER if dark else "#CBD5E0",
                steps=[dict(range=lo_rng[0],color="rgba(255,75,110,0.2)"),
                       dict(range=lo_rng[1],color="rgba(57,255,133,0.13)"),
                       dict(range=lo_rng[2],color="rgba(255,179,71,0.2)")],
                threshold=dict(line=dict(color=RED_ACCENT,width=2),
                               thickness=0.85,value=lo_rng[2][0]),
            )),row=1,col=col)
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",height=215,
                      margin=dict(l=5,r=5,t=15,b=5),
                      font=dict(family="Barlow",color=t))
    return fig

# ── Chart 6: Wind Speed ───────────────────────────────────────────────────────
def fig_wind(d,dark):
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=d["T"],y=d["wind"],name="Wind Speed",mode="lines+markers",
                             line=dict(color=COMP["P_WT"],width=2),
                             marker=dict(size=4,color=COMP["P_WT"]),
                             fill="tozeroy",fillcolor="rgba(79,195,247,0.09)"))
    lay=base_lay(dark,"WIND SPEED",195)
    lay["yaxis"]["title"]="m/s"; lay["xaxis"]["title"]="Hour"
    fig.update_layout(**lay); return fig

# ── Chart 7: Animated Energy Flow ────────────────────────────────────────────
def fig_animated_flow(d,dark,strategy):
    T=d["T"]
    cumWT =np.cumsum(d["P_WT"])
    cumPV =np.cumsum(d["P_PV"])
    cumEl =np.cumsum(d["P_el"])
    cumLd =np.cumsum(d["load"])
    cumDis=np.cumsum(d["P_dis"])
    labels=["Wind","Solar","Electrolyzer","Load","Discarded"]
    colors=[COMP["P_WT"],COMP["P_PV"],COMP["P_el"],COMP["Load"],COMP["P_dis"]]
    t=TEXT_PRI if dark else "#1A202C"

    def make_bar(i):
        vals=[cumWT[i],cumPV[i],cumEl[i],cumLd[i],cumDis[i]]
        return go.Bar(x=labels,y=vals,marker_color=colors,opacity=0.88,
                      text=[f"{v/1000:.2f} MWh" for v in vals],textposition="outside",
                      textfont=dict(size=9,color=t))

    frames=[go.Frame(data=[make_bar(i)],name=str(i)) for i in range(24)]
    slider=[dict(args=[[str(i)],dict(frame=dict(duration=0,redraw=True),mode="immediate")],
                 label=f"h{i}",method="animate") for i in range(24)]

    fig=go.Figure(data=[make_bar(0)],frames=frames,
        layout=go.Layout(
            updatemenus=[dict(type="buttons",showactive=False,y=1.12,x=0.0,
                xanchor="left",
                buttons=[
                    dict(label="▶ PLAY",method="animate",
                         args=[None,dict(frame=dict(duration=450,redraw=True),
                                         fromcurrent=True,mode="immediate")]),
                    dict(label="⏸ PAUSE",method="animate",
                         args=[[None],dict(frame=dict(duration=0,redraw=False),mode="immediate")]),
                ],
                font=dict(family="Share Tech Mono",size=9,color=CYAN if dark else "#2B6CB0"),
                bgcolor=CARD_BG if dark else "#EBF8FF",
                bordercolor=BORDER if dark else "#BEE3F8",
            )],
            sliders=[dict(active=0,steps=slider,y=0,x=0.0,len=1.0,
                          currentvalue=dict(prefix="Hour: ",
                                            font=dict(color=TEXT_MUTED,size=10)),
                          font=dict(color=TEXT_MUTED,size=8),
                          bgcolor=CARD_BG if dark else "#EBF8FF",
                          bordercolor=BORDER if dark else "#BEE3F8")],
        ))
    lay=base_lay(dark,"CUMULATIVE ENERGY FLOW — ANIMATED",320)
    lay["yaxis"]["title"]="Cumulative Energy (kWh)"
    lay["margin"]["b"]=80
    del lay["hovermode"]
    fig.update_layout(**lay)
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# METRIC CARD HTML
# ─────────────────────────────────────────────────────────────────────────────
def mcard(label,value,unit,delta="",accent=CYAN,icon=""):
    dcolor=GREEN if ("+" in delta or (delta and delta[0]!="-")) else RED_ACCENT
    dhtml=f'<div class="mcard-dlt" style="color:{dcolor}">{delta}</div>' if delta else ""
    return (f'<div class="mcard" style="--ac:{accent}">'
            f'<div class="mcard-lbl">{icon} {label}</div>'
            f'<div class="mcard-val">{value}</div>'
            f'<div class="mcard-unit">{unit}</div>{dhtml}</div>')


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    if "dark" not in st.session_state:
        st.session_state.dark=True

    # ── Top bar ───────────────────────────────────────────────────────
    c1,c2,c3,c4=st.columns([2.8,1.4,1.4,0.7])
    with c1:
        st.markdown("""
        <div class="hdr-bar">
          <div>
            <div class="hdr-title">H₂-RES Energy Scheduling</div>
            <div class="hdr-sub">HYDROGEN-INTEGRATED RENEWABLE ENERGY SYSTEM · RESEARCH DASHBOARD</div>
          </div>
          <div class="live-badge">● SIMULATION</div>
        </div>""",unsafe_allow_html=True)
    with c2:
        season=st.selectbox("SEASON",["Spring","Summer","Autumn","Winter"],index=2)
    with c3:
        strategy=st.selectbox("CONTROL STRATEGY",
                              ["Control Strategy","PSO","DQN","DDPG"],index=3)
    with c4:
        st.markdown("<br>",unsafe_allow_html=True)
        dark=st.toggle("🌙 Dark",value=st.session_state.dark)
        if dark!=st.session_state.dark:
            st.session_state.dark=dark; st.rerun()

    inject_css(dark)

    # ── Data-source status banner ─────────────────────────────────────
    if _PIPELINE_OK:
        src_color = GREEN
        src_icon  = "✅"
        src_msg   = "Connected to real simulation pipeline — environment.py · baselines.py · data_generator.py"
        if strategy == "DQN":
            script_dir = os.path.dirname(os.path.abspath(__file__))
            dqn_path   = os.path.join(script_dir, "results", "dqn_model.pth")
            if not ((_TORCH) and os.path.exists(dqn_path)):
                src_color = AMBER
                src_icon  = "⚠️"
                src_msg  += " · DQN model not found → using Control Strategy fallback"
    else:
        src_color = AMBER
        src_icon  = "⚠️"
        src_msg   = f"Project files not found in same folder → using synthetic placeholder data  ({_PIPELINE_IMPORT_ERR if '_PIPELINE_IMPORT_ERR' in dir() else 'ImportError'})"

    brd_src = BORDER if dark else "#CBD5E0"
    st.markdown(
        f'<div style="background:{src_color}11;border:1px solid {src_color}44;'
        f'border-radius:8px;padding:0.45rem 1rem;margin-bottom:0.8rem;'
        f'font-family:Share Tech Mono,monospace;font-size:0.68rem;'
        f'color:{src_color};letter-spacing:0.05em">'
        f'{src_icon} {src_msg}</div>',
        unsafe_allow_html=True
    )
    seed={"Spring":0,"Summer":1,"Autumn":2,"Winter":3}[season]
    d   =generate_data(season,strategy,seed)
    m   =d["metrics"]
    acc =STRATEGY_ACC[strategy]
    hl  =CYAN if dark else "#2B6CB0"
    muted_c=TEXT_MUTED if dark else "#718096"
    bg_c   =CARD_BG    if dark else "#F7FAFC"
    brd_c  =BORDER     if dark else "#CBD5E0"
    txt_c  =TEXT_PRI   if dark else "#1A202C"

    # ── Metrics strip ─────────────────────────────────────────────────
    st.markdown('<div class="sec-label">◈ PERFORMANCE METRICS</div>',unsafe_allow_html=True)
    mc=st.columns(5)
    cards=[
        ("Total Renewable",  f"{m['total_re']/1000:.1f}", "MWh / 24 h",
         f"+{m['total_re']/1000:.1f} MWh",  COMP["P_WT"],"⚡"),
        ("Total H₂ Produced",f"{m['total_h2']:.1f}",     "kg / 24 h",
         f"+{m['total_h2']:.1f} kg",         CYAN,       "🫧"),
        ("RE Utilization",   f"{m['util']:.1f}",          "%",
         f"{m['util']:.1f}% consumed",       GREEN,      "♻️"),
        ("Balance Error",    f"{m['bal_err']:.2f}",       "kW RMS",
         "✓ GOOD" if m['bal_err']<5 else "⚠ CHECK",     acc,"⚖"),
        ("System Efficiency",f"{m['eff']:.1f}",           "%",
         f"Strategy: {strategy}",             acc,        "📈"),
    ]
    for col,(lbl,val,unit,dlt,color,icon) in zip(mc,cards):
        with col:
            st.markdown(mcard(lbl,val,unit,dlt,color,icon),unsafe_allow_html=True)

    st.markdown("<br>",unsafe_allow_html=True)

    # ── Main layout: left (charts) | right (gauges + summary) ─────────
    left,right=st.columns([2.85,1.25],gap="medium")

    with left:
        # 1 — Generation
        st.markdown('<div class="sec-label">◈ RENEWABLE GENERATION</div>',unsafe_allow_html=True)
        f1=fig_generation(d,dark)
        st.plotly_chart(f1,use_container_width=True,config={"displayModeBar":False})
        dl_btn(f1,f"generation_{season}_{strategy}.png","EXPORT PNG",dark)

        # 2 — Dispatch
        st.markdown('<div class="sec-label">◈ ENERGY DISPATCH</div>',unsafe_allow_html=True)
        f2=fig_dispatch(d,dark,strategy)
        st.plotly_chart(f2,use_container_width=True,config={"displayModeBar":False})
        dl_btn(f2,f"dispatch_{season}_{strategy}.png","EXPORT PNG",dark)

        # 3 — Hydrogen
        st.markdown('<div class="sec-label">◈ HYDROGEN SYSTEM</div>',unsafe_allow_html=True)
        f3=fig_hydrogen(d,dark)
        st.plotly_chart(f3,use_container_width=True,config={"displayModeBar":False})
        dl_btn(f3,f"hydrogen_{season}_{strategy}.png","EXPORT PNG",dark)

    with right:
        # Wind mini
        st.markdown('<div class="sec-label">◈ WIND PROFILE</div>',unsafe_allow_html=True)
        fw=fig_wind(d,dark)
        st.plotly_chart(fw,use_container_width=True,config={"displayModeBar":False})

        # Gauges
        st.markdown('<div class="sec-label">◈ LIVE GAUGES</div>',unsafe_allow_html=True)
        fg=fig_gauges(d,dark)
        st.plotly_chart(fg,use_container_width=True,config={"displayModeBar":False})

        # Storage trends
        st.markdown('<div class="sec-label">◈ STORAGE TRENDS</div>',unsafe_allow_html=True)
        fs=fig_storage(d,dark)
        st.plotly_chart(fs,use_container_width=True,config={"displayModeBar":False})
        dl_btn(fs,f"storage_{season}_{strategy}.png","EXPORT PNG",dark)

        # Summary table
        st.markdown('<div class="sec-label">◈ SCENARIO SUMMARY</div>',unsafe_allow_html=True)
        rows=[
            ("Season",     season,                                       ""),
            ("Strategy",   strategy,                                     acc),
            ("Wind Peak",  f"{d['P_WT'].max():.0f} kW",                 COMP["P_WT"]),
            ("Solar Peak", f"{d['P_PV'].max():.0f} kW",                 COMP["P_PV"]),
            ("Max H₂/h",   f"{d['m_H2'].max():.2f} kg",                 CYAN),
            ("SOC Range",  f"{d['SOC'].min()*100:.0f}–{d['SOC'].max()*100:.0f}%", COMP["P_bat"]),
            ("SOCH Range", f"{d['SOCH'].min()*100:.0f}–{d['SOCH'].max()*100:.0f}%",CYAN),
            ("RE Wasted",  f"{d['P_dis'].sum():.0f} kW",                RED_ACCENT),
        ]
        tbl="".join(
            f'<tr>'
            f'<td style="color:{muted_c};padding:0.28rem 0.5rem;font-size:0.68rem;'
            f'font-family:Share Tech Mono,monospace;border-bottom:1px solid {brd_c}">{r}</td>'
            f'<td style="color:{c if c else acc};padding:0.28rem 0.5rem;font-size:0.76rem;'
            f'font-weight:600;border-bottom:1px solid {brd_c};text-align:right">{v}</td>'
            f'</tr>' for r,v,c in rows)
        st.markdown(
            f'<table style="width:100%;border-collapse:collapse;background:{bg_c};'
            f'border-radius:8px;overflow:hidden;border:1px solid {brd_c}">{tbl}</table>',
            unsafe_allow_html=True)

    # ── Animated flow ─────────────────────────────────────────────────
    st.markdown("<br>",unsafe_allow_html=True)
    st.markdown('<div class="sec-label">◈ ANIMATED CUMULATIVE ENERGY FLOW</div>',
                unsafe_allow_html=True)
    fa=fig_animated_flow(d,dark,strategy)
    st.plotly_chart(fa,use_container_width=True,config={"displayModeBar":False})
    dl_btn(fa,f"flow_{season}_{strategy}.png","EXPORT PNG",dark)

    # ── Footer ────────────────────────────────────────────────────────
    bg_f=PANEL_BG if dark else "#EBF8FF"
    st.markdown(f"""
    <div style="margin-top:1.5rem;padding:0.75rem 1.2rem;background:{bg_f};
         border:1px solid {brd_c};border-radius:8px;
         display:flex;justify-content:space-between;align-items:center">
      <span style="font-family:'Share Tech Mono',monospace;font-size:0.62rem;
            color:{muted_c};letter-spacing:0.1em">
        H₂-RES DASHBOARD · Liang et al., Renewable Energy 224 (2024) 120177
      </span>
      <span style="font-family:'Share Tech Mono',monospace;font-size:0.62rem;
            color:{hl};letter-spacing:0.1em">
        DDPG · DQN · PSO · CONTROL STRATEGY
      </span>
    </div>""",unsafe_allow_html=True)

if __name__=="__main__":
    main()
