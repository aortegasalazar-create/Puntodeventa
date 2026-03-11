"""
app.py — POS La Casa del Chilaquil
Punto de entrada principal de la aplicación Streamlit.
"""
import streamlit as st
import os
os.environ["DATABASE_URL"] = "postgresql://postgres.hhxrtavyirwbhmiaargl:Constitucional1.@aws-1-us-east-1.pooler.supabase.com:5432/postgres"
from database import init_db

# ── Configuración de página (DEBE ser lo primero) ──────────────────────────
st.set_page_config(
    page_title="POS · La Casa del Chilaquil",
    page_icon="🍳",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Inicializar base de datos ───────────────────────────────────────────────
init_db()

# ── CSS Global ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;700;900&family=DM+Sans:wght@400;500;600&family=DM+Mono:wght@400;500&display=swap');

:root {
    --brand:    #c0392b;
    --brand-lt: #e74c3c;
    --gold:     #d4a017;
    --cream:    #fdf6e3;
    --dark:     #1a0a00;
    --surface:  #ffffff;
    --border:   #e8dcc8;
    --text:     #2d1a00;
    --muted:    #8b7355;
    --green:    #27ae60;
    --blue:     #2980b9;
}

/* Reset & Base */
html, body, [data-testid="stAppViewContainer"] {
    background: var(--cream) !important;
    font-family: 'DM Sans', sans-serif;
}

/* Sidebar */
[data-testid="stSidebar"] { background: var(--dark) !important; }
[data-testid="stSidebar"] * { color: #f5e6c8 !important; }

/* Ocultar elementos de Streamlit */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stDecoration"] { display: none; }
.block-container { padding: 0 !important; max-width: 100% !important; }

/* ── Header de la app ── */
.pos-header {
    background: var(--dark);
    padding: 12px 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 3px solid var(--brand);
    position: sticky; top: 0; z-index: 100;
}
.pos-header h1 {
    font-family: 'Fraunces', serif;
    font-size: 22px; font-weight: 900;
    color: var(--cream); margin: 0;
    letter-spacing: -0.5px;
}
.pos-header h1 span { color: var(--brand-lt); }
.pos-clock {
    font-family: 'DM Mono', monospace;
    font-size: 13px; color: #f5e6c8;
    background: rgba(255,255,255,.07);
    padding: 4px 12px; border-radius: 6px;
    border: 1px solid rgba(255,255,255,.1);
}

/* ── Tabs ── */
[data-testid="stTabs"] > div:first-child {
    background: var(--dark);
    padding: 0 20px;
    border-bottom: none !important;
    gap: 0 !important;
}
button[data-baseweb="tab"] {
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    color: #a89070 !important;
    padding: 14px 20px !important;
    border-bottom: 3px solid transparent !important;
    border-radius: 0 !important;
    transition: all .2s !important;
}
button[data-baseweb="tab"]:hover { color: var(--cream) !important; }
button[data-baseweb="tab"][aria-selected="true"] {
    color: var(--cream) !important;
    border-bottom-color: var(--brand-lt) !important;
    background: transparent !important;
}
[data-testid="stTabsContent"] {
    padding: 0 !important;
    background: var(--cream) !important;
}

/* ── Botones de producto ── */
.prod-btn button {
    background: var(--surface) !important;
    border: 2px solid var(--border) !important;
    border-radius: 14px !important;
    height: 100px !important;
    width: 100% !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    color: var(--text) !important;
    transition: all .18s ease !important;
    box-shadow: 0 2px 8px rgba(0,0,0,.06) !important;
    white-space: pre-wrap !important;
}
.prod-btn button:hover {
    border-color: var(--brand) !important;
    background: #fff5f5 !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(192,57,43,.15) !important;
}
.prod-btn button:active { transform: scale(.97) !important; }

/* ── Ticket ── */
.ticket-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 4px 24px rgba(0,0,0,.08);
}
.ticket-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px dashed var(--border);
    font-size: 14px;
}
.ticket-item:last-child { border-bottom: none; }
.ticket-total {
    font-family: 'Fraunces', serif;
    font-size: 28px; font-weight: 900;
    color: var(--brand);
    text-align: center;
    padding: 16px 0;
}

/* ── Métricas ── */
[data-testid="stMetric"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 16px 20px !important;
    box-shadow: 0 2px 8px rgba(0,0,0,.04) !important;
}
[data-testid="stMetricLabel"] { font-size: 12px !important; color: var(--muted) !important; }
[data-testid="stMetricValue"] {
    font-family: 'Fraunces', serif !important;
    font-size: 26px !important; color: var(--text) !important;
}

/* ── Botón primario ── */
button[kind="primary"] {
    background: var(--brand) !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 700 !important;
    font-size: 15px !important;
    height: 52px !important;
    transition: all .2s !important;
}
button[kind="primary"]:hover {
    background: var(--brand-lt) !important;
    box-shadow: 0 4px 16px rgba(231,76,60,.35) !important;
    transform: translateY(-1px) !important;
}

/* ── Alerta de stock bajo ── */
.stock-alert {
    background: #fff3cd;
    border: 1px solid #ffc107;
    border-left: 4px solid #ffc107;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 12px;
    color: #856404;
    margin-bottom: 6px;
}

/* ── Mesa chip ── */
.mesa-chip {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 12px; font-weight: 600;
    margin: 3px;
}
.mesa-libre   { background:#d4edda; color:#155724; border:1px solid #c3e6cb; }
.mesa-ocupada { background:#f8d7da; color:#721c24; border:1px solid #f5c6cb; }
.mesa-reservada { background:#fff3cd; color:#856404; border:1px solid #ffc107; }

/* ── Tabla ── */
[data-testid="stDataFrame"] { border-radius: 12px !important; overflow: hidden; }

/* ── Separador ── */
.section-title {
    font-family: 'Fraunces', serif;
    font-size: 18px; font-weight: 700;
    color: var(--text);
    padding: 16px 0 8px;
    border-bottom: 2px solid var(--border);
    margin-bottom: 16px;
}

/* Padding del contenido de tabs */
.tab-content { padding: 20px 24px; }

/* ── Notificación de venta ── */
@keyframes slideIn {
    from { opacity:0; transform: translateY(-10px); }
    to   { opacity:1; transform: translateY(0); }
}
.venta-ok {
    background: var(--green); color: white;
    padding: 16px; border-radius: 12px;
    text-align: center; font-weight: 700;
    animation: slideIn .3s ease;
    font-size: 16px;
}

/* Quitar padding extra de columnas */
[data-testid="column"] { padding: 0 8px !important; }
</style>
""", unsafe_allow_html=True)

# ── Inicializar session state ───────────────────────────────────────────────
defaults = {
    "carrito":        [],
    "mesa_sel":       None,
    "cliente_sel":    None,
    "tipo_servicio":  "local",
    "notas_orden":    "",
    "venta_exitosa":  False,
    "ultimo_ticket":  None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Header ─────────────────────────────────────────────────────────────────
from datetime import datetime
ahora = datetime.now().strftime("%A %d %b · %H:%M")

st.markdown(f"""
<div class="pos-header">
  <h1>🍳 La Casa del <span>Chilaquil</span></h1>
  <div class="pos-clock">🕐 {ahora}</div>
</div>
""", unsafe_allow_html=True)

# ── Tabs principales ────────────────────────────────────────────────────────
tab_venta, tab_mesas, tab_inv, tab_clientes, tab_reportes, tab_config = st.tabs([
    "🛒  Punto de Venta",
    "🪑  Mesas",
    "📦  Inventario",
    "👥  Clientes",
    "📊  Reportes",
    "⚙️  Configuración",
])

# ── Importar vistas ─────────────────────────────────────────────────────────
# Cada tab se renderiza en su propio módulo para mantener el código limpio
with tab_venta:
    from views.venta import render_venta
    render_venta()

with tab_mesas:
    from views.mesas import render_mesas
    render_mesas()

with tab_inv:
    from views.inventario import render_inventario
    render_inventario()

with tab_clientes:
    from views.clientes import render_clientes
    render_clientes()

with tab_reportes:
    from views.reportes import render_reportes
    render_reportes()

with tab_config:
    from views.config import render_config
    render_config()
