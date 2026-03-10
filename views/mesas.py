"""views/mesas.py — Gestión de mesas"""
import streamlit as st
from database import get_mesas, set_estado_mesa, get_conn


def render_mesas():
    st.markdown('<div class="tab-content">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🪑 Estado de Mesas</div>', unsafe_allow_html=True)

    mesas = get_mesas()
    colores = {"libre": "mesa-libre", "ocupada": "mesa-ocupada", "reservada": "mesa-reservada"}
    iconos  = {"libre": "✅", "ocupada": "🔴", "reservada": "📋"}

    # ── Grid de mesas ──────────────────────────────────────────────────
    cols = st.columns(4)
    for i, mesa in enumerate(mesas):
        with cols[i % 4]:
            estado = mesa["estado"]
            color  = {"libre":"#d4edda","ocupada":"#f8d7da","reservada":"#fff3cd"}[estado]
            border = {"libre":"#27ae60","ocupada":"#c0392b","reservada":"#d4a017"}[estado]
            txt    = {"libre":"#155724","ocupada":"#721c24","reservada":"#856404"}[estado]

            st.markdown(f"""
            <div style="background:{color};border:2px solid {border};border-radius:14px;
                        padding:18px;text-align:center;margin-bottom:12px;">
                <div style="font-size:28px">🪑</div>
                <div style="font-family:'Fraunces',serif;font-size:20px;font-weight:900;color:{txt}">
                    Mesa {mesa['numero']}
                </div>
                <div style="font-size:12px;color:{txt};margin:4px 0">
                    {iconos[estado]} {estado.capitalize()} · {mesa['capacidad']} personas
                </div>
            </div>
            """, unsafe_allow_html=True)

            nuevo_estado = st.selectbox(
                f"Estado mesa {mesa['numero']}",
                ["libre", "ocupada", "reservada"],
                index=["libre", "ocupada", "reservada"].index(estado),
                key=f"mesa_estado_{mesa['id']}",
                label_visibility="collapsed",
            )
            if nuevo_estado != estado:
                set_estado_mesa(mesa["id"], nuevo_estado)
                st.rerun()

    st.markdown("---")

    # ── Agregar mesa ───────────────────────────────────────────────────
    with st.expander("➕ Agregar nueva mesa"):
        with st.form("form_nueva_mesa"):
            c1, c2 = st.columns(2)
            num    = c1.text_input("Número / nombre", placeholder="9, Terraza, VIP…")
            cap    = c2.number_input("Capacidad", min_value=1, max_value=20, value=4)
            if st.form_submit_button("Crear mesa", type="primary"):
                if num:
                    with get_conn() as conn:
                        conn.execute("INSERT INTO mesas (numero, capacidad) VALUES (?,?)", (num, cap))
                    st.success(f"Mesa '{num}' creada.")
                    st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)
