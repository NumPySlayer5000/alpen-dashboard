"""
Alpen Cereal Import Project — Financial Dashboard (Trimestral)
OSF / Ragasa Industrias · Planeación Estratégica 2026-2028

Run:  streamlit run dashboard.py
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from io import BytesIO

# ═══════════════════════════════════════════════════════════════
# PAGE CONFIG
# ═══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Alpen Cereal · Modelo Financiero 2026-2028",
    page_icon="🥣",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════
# THEME PALETTE
# ═══════════════════════════════════════════════════════════════
BG        = "#0d1f14"
BG_CARD   = "#15352a"
BG_CARD2  = "#1a4030"
ACCENT    = "#4ade80"
ACCENT2   = "#7cc576"
WHITE     = "#f1f5f9"
MUTED     = "#94a3b8"
RED       = "#ef4444"
YELLOW    = "#fbbf24"
PALETTE   = ["#4ade80", "#2dd4bf", "#38bdf8", "#a78bfa", "#fb923c"]
OPEX_COLORS = ["#7c3aed", "#f59e0b", "#10b981", "#f97316", "#3b82f6"]

# ═══════════════════════════════════════════════════════════════
# CUSTOM CSS
# ═══════════════════════════════════════════════════════════════
st.markdown("""<style>
#MainMenu, footer, header {visibility:hidden}
.stApp {background: linear-gradient(160deg,#0d1f14 0%,#081a0e 100%)}
section[data-testid="stSidebar"]{background:#0a1810;border-right:1px solid #1a3c2a}
.metric-card{background:linear-gradient(135deg,#15352a,#1a4030);border:1px solid #2a5a45;
  border-radius:12px;padding:1.1rem 1rem;text-align:center}
.metric-card .val{font-size:1.9rem;font-weight:700;color:#4ade80;margin:.2rem 0}
.metric-card .lbl{font-size:.78rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.06em}
.section-hdr{font-size:1.3rem;font-weight:600;color:#f1f5f9;
  border-bottom:2px solid #4ade80;padding-bottom:.45rem;margin:2rem 0 1rem}
.eco-table{width:100%;border-collapse:collapse;font-size:.92rem}
.eco-table th{background:#1a4030;color:#4ade80;padding:.55rem .8rem;text-align:left;
  border-bottom:2px solid #2a5a45}
.eco-table td{padding:.5rem .8rem;border-bottom:1px solid #1a3c2a;color:#f1f5f9}
.eco-table tr:last-child td{font-weight:700;border-top:2px solid #4ade80}
.eco-table tr:hover td{background:#1a3c2a}
.info-pill{display:inline-block;background:#1a4030;border:1px solid #2a5a45;
  border-radius:20px;padding:.3rem .9rem;margin:.2rem;font-size:.82rem;color:#94a3b8}
.ctx-card{background:linear-gradient(135deg,#15352a,#1a4030);border:1px solid #2a5a45;
  border-radius:12px;padding:1rem;text-align:center;height:100%}
.ctx-card .big{font-size:1.6rem;font-weight:700;color:#4ade80}
.ctx-card .sub{font-size:.75rem;color:#94a3b8;margin-top:.2rem}
h1,h2,h3{color:#f1f5f9!important}
.stDownloadButton>button{background:#15352a;color:#4ade80;border:1px solid #4ade80;border-radius:8px}
.stDownloadButton>button:hover{background:#1a4030;border-color:#7cc576}
div[data-testid="stExpander"]{border:1px solid #1a3c2a;border-radius:8px;background:#0f261a}
</style>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# DEFAULT DATA
# ═══════════════════════════════════════════════════════════════
OPEX_ITEMS = {
    "Logística internacional": 0.07,
    "Aduanas":                 0.03,
    "Arancel":                 0.05,
    "Logística nacional":      0.04,
    "Cumplimiento nacional":   0.005,
}
CAPEX_ITEMS = {
    "Inventario inicial":        500_000,
    "Marketing y lanzamiento":   500_000,
    "Registro y permisos":       200_000,
}
DEFAULT_UNITS = {2026: 5_000, 2027: 50_000, 2028: 200_000}

Q_WEIGHTS = [
    [0.08, 0.17, 0.30, 0.45],   # launch year: ramp-up
    [0.18, 0.23, 0.27, 0.32],   # growth year
    [0.22, 0.25, 0.26, 0.27],   # scale year: nearly even
]
Q_LABELS = ["T1", "T2", "T3", "T4"]

# ═══════════════════════════════════════════════════════════════
# FINANCIAL ENGINE (QUARTERLY)
# ═══════════════════════════════════════════════════════════════

def compute(purchase, price, opex_rates, capex_dict, units_map, annual_fixed=0):
    opex_rate  = sum(opex_rates.values())
    opex_unit  = purchase * opex_rate
    cost_unit  = purchase + opex_unit
    profit_unit = price - cost_unit
    margin     = profit_unit / price if price else 0
    total_capex = sum(capex_dict.values())
    qtr_fixed  = annual_fixed / 4

    years = sorted(units_map)
    rows = []
    cumul = -total_capex

    for yi, y in enumerate(years):
        w = Q_WEIGHTS[min(yi, len(Q_WEIGHTS) - 1)]
        annual_u = units_map[y]
        for qi in range(4):
            u     = round(annual_u * w[qi])
            rev   = u * price
            cogs  = u * cost_unit
            gross = u * profit_unit
            net   = gross - qtr_fixed
            cumul += net
            roi   = cumul / total_capex * 100 if total_capex else 0
            rows.append(dict(
                Año=y, Trimestre=Q_LABELS[qi], Periodo=f"{Q_LABELS[qi]} {y}",
                Unidades=u, Ingresos=rev, Costos=cogs,
                Fijos=qtr_fixed, Utilidad_bruta=gross,
                Utilidad_neta=net, Acumulado=cumul, ROI_pct=roi,
            ))

    df = pd.DataFrame(rows)

    payback_label = None
    for r in rows:
        if r["Acumulado"] >= 0:
            payback_label = r["Periodo"]
            break

    annual_rows = []
    acum = -total_capex
    for y in years:
        ydf = df[df["Año"] == y]
        net_y = ydf["Utilidad_neta"].sum()
        acum += net_y
        annual_rows.append(dict(
            Año=y, Unidades=ydf["Unidades"].sum(),
            Ingresos=ydf["Ingresos"].sum(), Costos=ydf["Costos"].sum(),
            Utilidad_neta=net_y, Acumulado=acum,
            ROI_pct=acum / total_capex * 100 if total_capex else 0,
        ))

    return dict(
        opex_rate=opex_rate, opex_unit=opex_unit, cost_unit=cost_unit,
        profit_unit=profit_unit, margin=margin, total_capex=total_capex,
        df=df, annual=pd.DataFrame(annual_rows),
        payback_label=payback_label, purchase=purchase, price=price,
        opex_rates=opex_rates, capex_dict=capex_dict,
    )


def fmt_money(n):
    if abs(n) >= 1e6:
        return f"${n/1e6:,.2f}M"
    if abs(n) >= 1e3:
        return f"${n/1e3:,.1f}K"
    return f"${n:,.2f}"


def ordered_x(df_q, with_inv=False):
    """Every label unique: 'T1<br>2026', 'T2<br>2026', … so plotly never merges."""
    labels = [f"{row['Trimestre']}<br><b>{row['Año']}</b>"
              for _, row in df_q.iterrows()]
    if with_inv:
        labels = ["Inv.<br><b>CAPEX</b>"] + labels
    return labels


def base_layout(title="", h=400, xcat=None, **kw):
    d = dict(
        title=dict(text=title, font=dict(color=WHITE, size=15)),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=MUTED, size=12),
        margin=dict(l=50, r=30, t=55, b=60), height=h,
        legend=dict(font=dict(color=WHITE, size=11)),
        xaxis=dict(gridcolor="#1a3c2a", zerolinecolor="#2a5a45"),
        yaxis=dict(gridcolor="#1a3c2a", zerolinecolor="#2a5a45"),
    )
    if xcat is not None:
        d["xaxis"]["type"] = "category"
        d["xaxis"]["categoryorder"] = "array"
        d["xaxis"]["categoryarray"] = xcat
    d.update(kw)
    return d

# ═══════════════════════════════════════════════════════════════
# SIDEBAR — SIMULATION CONTROLS
# ═══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 🎯 Simulador de Escenarios")
    st.caption("Ajusta parámetros anuales — se distribuyen por trimestre automáticamente.")

    st.markdown("---")
    st.markdown("**Economía unitaria**")
    sim_purchase = st.slider("Costo de compra (MXN)", 20.0, 60.0, 36.0, 0.5)
    sim_price    = st.slider("Precio de venta (MXN)", 50.0, 120.0, 75.0, 1.0)

    st.markdown("---")
    st.markdown("**Volumen anual de ventas**")
    sim_u26 = st.number_input("Unidades 2026", 0, 500_000, 5_000,   step=1_000)
    sim_u27 = st.number_input("Unidades 2027", 0, 1_000_000, 50_000,  step=5_000)
    sim_u28 = st.number_input("Unidades 2028", 0, 2_000_000, 200_000, step=25_000)

    st.markdown("---")
    st.markdown("**Costos adicionales**")
    sim_opex_adj = st.slider("Ajuste OPEX (%)", -5.0, 10.0, 0.0, 0.5,
                             help="Sumar/restar puntos porcentuales a la tasa OPEX base de 19.5%")
    sim_fixed = st.number_input("Gastos fijos anuales (MXN)", 0, 2_000_000, 0, step=50_000)

    st.markdown("---")
    st.markdown("**Inversión inicial (CAPEX)**")
    sim_capex_inv = st.number_input("Inventario", 0, 5_000_000, 500_000, step=50_000)
    sim_capex_mkt = st.number_input("Marketing", 0, 5_000_000, 500_000, step=50_000)
    sim_capex_reg = st.number_input("Registro/Permisos", 0, 2_000_000, 200_000, step=50_000)

adj_opex = {k: max(0, v + sim_opex_adj / 100 / len(OPEX_ITEMS))
            for k, v in OPEX_ITEMS.items()}
adj_capex = {"Inventario inicial": sim_capex_inv,
             "Marketing y lanzamiento": sim_capex_mkt,
             "Registro y permisos": sim_capex_reg}
adj_units = {2026: sim_u26, 2027: sim_u27, 2028: sim_u28}

fin = compute(sim_purchase, sim_price, adj_opex, adj_capex, adj_units, sim_fixed)
qdf = fin["df"]
xcat = ordered_x(qdf)
xcat_inv = ordered_x(qdf, with_inv=True)

# ═══════════════════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════════════════
st.markdown("""
<div style="text-align:center;padding:1.2rem 0 .4rem">
  <span style="color:#94a3b8;font-size:.85rem;letter-spacing:.15em">
    ALPEN CEREAL IMPORT PROJECT · OSF / RAGASA INDUSTRIAS
  </span>
  <h1 style="margin:.3rem 0;font-size:2.2rem;font-weight:800;
    background:linear-gradient(90deg,#4ade80,#7cc576);-webkit-background-clip:text;
    -webkit-text-fill-color:transparent">Modelo Financiero 2026 – 2028</h1>
</div>""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# MARKET CONTEXT ROW
# ═══════════════════════════════════════════════════════════════
cx1, cx2, cx3, cx4 = st.columns(4)
for col, val, label in [
    (cx1, "+22%",      "Crecimiento cereales<br>plant-based"),
    (cx2, "43%",       "Consume cereal<br>como snack"),
    (cx3, "$1,963M",   "USD mercado cereales<br>México 2025"),
    (cx4, "6.4%",      "CAGR cereales<br>México → 2035"),
]:
    col.markdown(f'<div class="ctx-card"><div class="big">{val}</div>'
                 f'<div class="sub">{label}</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# KPI ROW
# ═══════════════════════════════════════════════════════════════
k1, k2, k3, k4, k5 = st.columns(5)
last_q = qdf.iloc[-1]
payback_str = fin["payback_label"] if fin["payback_label"] else "N/A"
for col, val, lbl in [
    (k1, f"{fin['margin']*100:.1f}%", "Margen neto"),
    (k2, f"{last_q['ROI_pct']:,.0f}%", "ROI acumulado 2028"),
    (k3, payback_str, "Payback"),
    (k4, fmt_money(fin["total_capex"]), "Inversión total"),
    (k5, fmt_money(last_q["Acumulado"]), "Utilidad acum. 2028"),
]:
    col.markdown(f'<div class="metric-card"><div class="lbl">{lbl}</div>'
                 f'<div class="val">{val}</div></div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# UNIT ECONOMICS  +  OPEX BREAKDOWN
# ═══════════════════════════════════════════════════════════════
st.markdown('<div class="section-hdr">Economía Unitaria y Costos Operativos</div>',
            unsafe_allow_html=True)

col_ue, col_opex = st.columns([2, 3])

with col_ue:
    opex_detail = {k: sim_purchase * v for k, v in adj_opex.items()}
    tbl_rows = "".join(f"<tr><td>{c}</td><td style='text-align:right'>${v:,.2f}</td></tr>"
                       for c, v in [
                           ("Costo de compra (FOB)", sim_purchase),
                           *[(k, opex_detail[k]) for k in adj_opex],
                           ("Costo operativo total", fin["opex_unit"]),
                           ("Costo total por unidad", fin["cost_unit"]),
                           ("Precio de venta", sim_price),
                           ("Utilidad neta por unidad", fin["profit_unit"]),
                       ])
    st.markdown(f"""<table class="eco-table">
    <tr><th>Concepto</th><th style='text-align:right'>MXN</th></tr>
    {tbl_rows}</table>""", unsafe_allow_html=True)

with col_opex:
    labels = list(adj_opex.keys())
    values = [v * 100 for v in adj_opex.values()]
    fig_opex = go.Figure(go.Pie(
        labels=labels, values=values, hole=.52,
        marker=dict(colors=OPEX_COLORS, line=dict(color=BG, width=2)),
        textinfo="label+percent", textfont=dict(size=12, color=WHITE),
        hovertemplate="%{label}: %{value:.1f}%<extra></extra>",
    ))
    fig_opex.update_layout(**base_layout("Desglose OPEX (% del costo de compra)", h=370))
    fig_opex.add_annotation(text=f"<b>{fin['opex_rate']*100:.1f}%</b><br>Total",
                            x=.5, y=.5, font=dict(size=18, color=ACCENT),
                            showarrow=False)
    st.plotly_chart(fig_opex, use_container_width=True)

# Waterfall — Price decomposition
st.markdown('<div class="section-hdr">Descomposición del Precio Unitario</div>',
            unsafe_allow_html=True)
wf_labels = ["Precio de venta", "Costo FOB"] + list(adj_opex.keys()) + ["Utilidad neta"]
wf_values = [sim_price, -sim_purchase] + [-sim_purchase * v for v in adj_opex.values()] + [0]
wf_measures = ["absolute"] + ["relative"] * (len(adj_opex) + 1) + ["total"]

fig_wf = go.Figure(go.Waterfall(
    x=wf_labels, y=wf_values, measure=wf_measures,
    connector=dict(line=dict(color=MUTED, width=1)),
    increasing=dict(marker=dict(color=ACCENT)),
    decreasing=dict(marker=dict(color="#ef4444")),
    totals=dict(marker=dict(color=ACCENT2)),
    textposition="outside",
    text=[f"${abs(v):,.2f}" for v in [sim_price, sim_purchase]
          + [sim_purchase * v for v in adj_opex.values()]
          + [fin["profit_unit"]]],
    textfont=dict(color=WHITE, size=11),
))
fig_wf.update_layout(**base_layout(h=400))
fig_wf.update_yaxes(title_text="MXN por unidad")
st.plotly_chart(fig_wf, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# CAPEX BREAKDOWN
# ═══════════════════════════════════════════════════════════════
st.markdown('<div class="section-hdr">CAPEX — Inversión Inicial</div>', unsafe_allow_html=True)

cap_names = list(adj_capex.keys())
cap_vals  = list(adj_capex.values())

fig_cap = go.Figure(go.Bar(
    y=cap_names, x=cap_vals, orientation="h",
    marker=dict(color=PALETTE[:len(cap_names)],
                line=dict(color=BG, width=1.5)),
    text=[fmt_money(v) for v in cap_vals],
    textposition="outside", textfont=dict(color=WHITE, size=13),
    hovertemplate="%{y}: %{x:$,.0f}<extra></extra>",
))
max_cap = max(cap_vals) if cap_vals else 1
fig_cap.update_layout(**base_layout(
    f"Total CAPEX: {fmt_money(fin['total_capex'])}", h=260))
fig_cap.update_xaxes(title_text="MXN", range=[0, max_cap * 1.25])
st.plotly_chart(fig_cap, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# QUARTERLY SALES PROJECTIONS
# ═══════════════════════════════════════════════════════════════
st.markdown('<div class="section-hdr">Proyección Trimestral de Ventas 2026 – 2028</div>',
            unsafe_allow_html=True)

fig_proj = make_subplots(specs=[[{"secondary_y": True}]])

fig_proj.add_trace(go.Bar(
    x=xcat, y=qdf["Ingresos"].tolist(), name="Ingresos",
    marker=dict(color=ACCENT, opacity=.85),
    text=[fmt_money(v) for v in qdf["Ingresos"]],
    textposition="outside", textfont=dict(color=ACCENT, size=10),
    hovertemplate="%{x}: %{y:$,.0f}<extra></extra>",
), secondary_y=False)

fig_proj.add_trace(go.Bar(
    x=xcat, y=qdf["Utilidad_neta"].tolist(), name="Utilidad neta",
    marker=dict(color=ACCENT2, opacity=.85),
    text=[fmt_money(v) for v in qdf["Utilidad_neta"]],
    textposition="outside", textfont=dict(color=ACCENT2, size=10),
    hovertemplate="%{x}: %{y:$,.0f}<extra></extra>",
), secondary_y=False)

q_margins = qdf["Utilidad_neta"] / qdf["Ingresos"].replace(0, np.nan) * 100
fig_proj.add_trace(go.Scatter(
    x=xcat, y=q_margins.tolist(), name="Margen %",
    mode="lines+markers",
    line=dict(color=YELLOW, width=2, dash="dot"),
    marker=dict(size=6, color=YELLOW),
    hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
), secondary_y=True)

fig_proj.update_layout(**base_layout("Ingresos, Utilidad y Margen por Trimestre", h=480,
                                     xcat=xcat, barmode="group"))
fig_proj.update_yaxes(title_text="MXN", secondary_y=False)
fig_proj.update_yaxes(title_text="Margen %", secondary_y=True,
                      range=[0, 100], gridcolor="rgba(0,0,0,0)")
st.plotly_chart(fig_proj, use_container_width=True)

# Units bar chart (quarterly)
fig_units = go.Figure(go.Bar(
    x=xcat, y=qdf["Unidades"].tolist(), name="Unidades",
    marker=dict(color="#38bdf8", opacity=.85),
    text=[f"{u:,.0f}" for u in qdf["Unidades"]],
    textposition="outside", textfont=dict(color="#38bdf8", size=10),
))
fig_units.update_layout(**base_layout("Unidades Vendidas por Trimestre", h=350, xcat=xcat))
fig_units.update_yaxes(title_text="Unidades")
st.plotly_chart(fig_units, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# QUARTERLY CASH FLOW  &  ROI
# ═══════════════════════════════════════════════════════════════
st.markdown('<div class="section-hdr">Flujo de Caja Acumulado y ROI (Trimestral)</div>',
            unsafe_allow_html=True)

col_cf, col_roi = st.columns(2)

cumul_vals = [-fin["total_capex"]] + qdf["Acumulado"].tolist()
colors_cf = [ACCENT if v >= 0 else RED for v in cumul_vals]

with col_cf:
    fig_cf = go.Figure()
    fig_cf.add_trace(go.Scatter(
        x=xcat_inv, y=cumul_vals, mode="lines+markers+text",
        fill="tozeroy", fillcolor="rgba(74,222,128,0.10)",
        line=dict(color=ACCENT, width=2.5),
        marker=dict(size=8, color=colors_cf, line=dict(color=BG, width=1.5)),
        text=[fmt_money(v) if i % 2 == 0 or abs(v) > 500_000 else ""
              for i, v in enumerate(cumul_vals)],
        textposition=["bottom center" if v < 0 else "top center" for v in cumul_vals],
        textfont=dict(color=WHITE, size=10),
        hovertemplate="%{x}: %{y:$,.0f}<extra></extra>",
    ))
    fig_cf.add_hline(y=0, line=dict(color=YELLOW, width=1.5, dash="dash"))
    if fin["payback_label"]:
        fig_cf.add_annotation(
            text=f"Payback → {fin['payback_label']}",
            x=0.5, y=1.02, xref="paper", yref="paper",
            font=dict(color=YELLOW, size=12), showarrow=False,
        )
    fig_cf.update_layout(**base_layout("Flujo de Caja Acumulado (MXN)", h=420,
                                       xcat=xcat_inv))
    st.plotly_chart(fig_cf, use_container_width=True)

with col_roi:
    roi_vals = [0.0] + qdf["ROI_pct"].tolist()
    fig_roi = go.Figure()
    fig_roi.add_trace(go.Scatter(
        x=xcat_inv, y=roi_vals, mode="lines+markers+text",
        line=dict(color=ACCENT2, width=2.5),
        marker=dict(size=8, color=ACCENT2, line=dict(color=BG, width=1.5)),
        text=[f"{v:,.0f}%" if i % 2 == 0 else "" for i, v in enumerate(roi_vals)],
        textposition="top center", textfont=dict(color=WHITE, size=10),
        hovertemplate="%{x}: ROI %{y:,.1f}%<extra></extra>",
    ))
    fig_roi.add_hline(y=0, line=dict(color=MUTED, width=1, dash="dot"))
    fig_roi.add_hline(y=100, line=dict(color=YELLOW, width=1, dash="dash"),
                      annotation_text="100% ROI", annotation_font_color=YELLOW)
    fig_roi.update_layout(**base_layout("ROI Acumulado (%)", h=420, xcat=xcat_inv))
    st.plotly_chart(fig_roi, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# 2028 SCENARIO COMPARISON
# ═══════════════════════════════════════════════════════════════
st.markdown('<div class="section-hdr">Comparación de Escenarios al 2028</div>',
            unsafe_allow_html=True)

base = compute(36, 75, OPEX_ITEMS, CAPEX_ITEMS, DEFAULT_UNITS, 0)

scenarios = {
    "Pesimista": compute(36*1.10, 75, OPEX_ITEMS, CAPEX_ITEMS,
                         {2026:3000, 2027:25000, 2028:100000}, 100_000),
    "Base":       base,
    "Simulación": fin,
    "Optimista":  compute(36*0.95, 80, OPEX_ITEMS, CAPEX_ITEMS,
                          {2026:8000, 2027:70000, 2028:300000}, 0),
}

sc_names, sc_rev, sc_prof, sc_roi = [], [], [], []
for name, sc in scenarios.items():
    a28 = sc["annual"]
    a28 = a28[a28["Año"] == 2028]
    if len(a28):
        r = a28.iloc[0]
        sc_names.append(name)
        sc_rev.append(r["Ingresos"])
        sc_prof.append(r["Utilidad_neta"])
        sc_roi.append(r["ROI_pct"])

fig_sc = make_subplots(rows=1, cols=3,
                       subplot_titles=["Ingresos 2028", "Utilidad 2028", "ROI Acumulado 2028"])
bar_colors = [RED, MUTED, ACCENT, ACCENT2]

fig_sc.add_trace(go.Bar(x=sc_names, y=sc_rev, marker_color=bar_colors,
                         text=[fmt_money(v) for v in sc_rev],
                         textposition="outside", textfont=dict(color=WHITE, size=11),
                         showlegend=False), row=1, col=1)
fig_sc.add_trace(go.Bar(x=sc_names, y=sc_prof, marker_color=bar_colors,
                         text=[fmt_money(v) for v in sc_prof],
                         textposition="outside", textfont=dict(color=WHITE, size=11),
                         showlegend=False), row=1, col=2)
fig_sc.add_trace(go.Bar(x=sc_names, y=sc_roi, marker_color=bar_colors,
                         text=[f"{v:,.0f}%" for v in sc_roi],
                         textposition="outside", textfont=dict(color=WHITE, size=11),
                         showlegend=False), row=1, col=3)

fig_sc.update_layout(**base_layout(h=420))
for i in range(1, 4):
    fig_sc.update_xaxes(gridcolor="#1a3c2a", row=1, col=i)
    fig_sc.update_yaxes(gridcolor="#1a3c2a", row=1, col=i)
fig_sc.update_annotations(font=dict(color=WHITE, size=13))
st.plotly_chart(fig_sc, use_container_width=True)

# ═══════════════════════════════════════════════════════════════
# DETAILED IMPORT COSTS (expandable)
# ═══════════════════════════════════════════════════════════════
with st.expander("📦 Detalle de costos de importación"):
    detail = {
        "Logística internacional (7%)": {
            "Flete marítimo/aéreo": "4%", "Seguro": "0.5%",
            "Almacén": "1%", "Manejo portuario": "1%",
            "Manejo inicial": "1%", "Potenciales demoras": "1%",
        },
        "Aduanas (3%)": {
            "Agente aduanal": "2%", "DTA": "0.4%",
            "Maniobras": "0.2%", "Inspecciones": "0.6%",
        },
        "Arancel (5%)": {"IGI (Impuesto General de Importación)": "~5%"},
        "Logística nacional (4%)": {
            "Transporte a MTY": "2%", "Almacén local": "1%",
            "Liberación interna": "0.2%", "Otros": "0.8%",
        },
        "Cumplimiento nacional (0.5%)": {
            "Ajustes de empaquetado": "0.3%", "Otros": "0.2%",
        },
    }
    for cat, items in detail.items():
        st.markdown(f"**{cat}**")
        for item, pct in items.items():
            st.markdown(f'<span class="info-pill">{item}: {pct}</span>',
                        unsafe_allow_html=True)
        st.markdown("")

    st.info("Nota: El IVA (16%) es un impuesto trasladable y no impacta el margen neto. "
            "Se cobra al cliente final y se entera al SAT.")

# ═══════════════════════════════════════════════════════════════
# SUMMARY TABLE (QUARTERLY)
# ═══════════════════════════════════════════════════════════════
st.markdown('<div class="section-hdr">Tabla Resumen Trimestral</div>',
            unsafe_allow_html=True)

tdf = qdf[["Año", "Trimestre", "Unidades", "Ingresos", "Costos",
           "Utilidad_neta", "Acumulado", "ROI_pct"]].copy()
money_cols = ["Ingresos", "Costos", "Utilidad_neta", "Acumulado"]
for c in money_cols:
    tdf[c] = tdf[c].apply(lambda x: f"${x:,.0f}")
tdf["Unidades"] = tdf["Unidades"].apply(lambda x: f"{x:,.0f}")
tdf["ROI_pct"]  = tdf["ROI_pct"].apply(lambda x: f"{x:,.1f}%")
tdf.columns = ["Año", "Trim.", "Unidades", "Ingresos", "Costos",
               "Utilidad neta", "Acumulado", "ROI %"]

tbl_html = '<table class="eco-table"><tr>' + "".join(
    f"<th>{c}</th>" for c in tdf.columns) + "</tr>"
for _, row in tdf.iterrows():
    tbl_html += "<tr>" + "".join(f"<td>{row[c]}</td>" for c in tdf.columns) + "</tr>"
tbl_html += "</table>"
st.markdown(tbl_html, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
# EXCEL DOWNLOAD
# ═══════════════════════════════════════════════════════════════
st.markdown("<br>", unsafe_allow_html=True)


def generate_excel():
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame([
            {"Concepto": "Costo de compra (FOB)", "Valor MXN": fin["purchase"]},
            {"Concepto": "Tasa OPEX total", "Valor MXN": f"{fin['opex_rate']*100:.1f}%"},
            {"Concepto": "Costo operativo por unidad", "Valor MXN": fin["opex_unit"]},
            {"Concepto": "Costo total por unidad", "Valor MXN": fin["cost_unit"]},
            {"Concepto": "Precio de venta", "Valor MXN": fin["price"]},
            {"Concepto": "Utilidad por unidad", "Valor MXN": fin["profit_unit"]},
            {"Concepto": "Margen neto", "Valor MXN": f"{fin['margin']*100:.2f}%"},
        ]).to_excel(w, "Unit Economics", index=False)

        pd.DataFrame([
            {"Categoría": k, "Porcentaje": f"{v*100:.1f}%",
             "MXN por unidad": round(fin["purchase"] * v, 2)}
            for k, v in fin["opex_rates"].items()
        ]).to_excel(w, "OPEX", index=False)

        capex_data = pd.DataFrame([
            {"Concepto": k, "MXN": v} for k, v in fin["capex_dict"].items()
        ])
        capex_data.loc[len(capex_data)] = {"Concepto": "TOTAL", "MXN": fin["total_capex"]}
        capex_data.to_excel(w, "CAPEX", index=False)

        fin["df"].to_excel(w, "Proyecciones Trimestrales", index=False)
        fin["annual"].to_excel(w, "Resumen Anual", index=False)

    return buf.getvalue()


dl1, _, _ = st.columns([1, 1, 3])
with dl1:
    st.download_button(
        "⬇ Descargar Excel",
        data=generate_excel(),
        file_name="alpen_cereal_modelo_financiero.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# ═══════════════════════════════════════════════════════════════
# FOOTER
# ═══════════════════════════════════════════════════════════════
st.markdown("""<div style="text-align:center;padding:2rem 0 1rem;color:#4a6355;font-size:.75rem">
  Alpen Cereal Import Project · Planeación Estratégica Gpo 104 · 2026<br>
  Melendez · Pacheco · Del Alto · Cortes · Zendejas
</div>""", unsafe_allow_html=True)
