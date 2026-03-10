"""views/clientes.py — Gestión de clientes frecuentes"""
import streamlit as st
import pandas as pd
from database import get_clientes, upsert_cliente, get_conn


def render_clientes():
    st.markdown('<div class="tab-content">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">👥 Clientes Frecuentes</div>', unsafe_allow_html=True)

    clientes = get_clientes()

    # ── Lista de clientes ───────────────────────────────────────────────
    if clientes:
        df = pd.DataFrame(clientes)[["nombre","telefono","email","puntos","creado"]]
        df.columns = ["Nombre","Teléfono","Email","Puntos 🏅","Registrado"]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No hay clientes registrados aún.")

    st.markdown("---")

    # ── Formulario de cliente ───────────────────────────────────────────
    with st.expander("➕ Registrar / Actualizar cliente"):
        modo = st.radio("", ["Nuevo cliente", "Editar existente"], horizontal=True, key="cli_modo")
        cli_edit = None
        if modo == "Editar existente" and clientes:
            opts = {c["id"]: f"👤 {c['nombre']}" for c in clientes}
            eid  = st.selectbox("Cliente", list(opts.keys()), format_func=lambda x: opts[x], key="cli_edit_sel")
            cli_edit = next(c for c in clientes if c["id"] == eid)

        with st.form("form_cliente"):
            c1, c2 = st.columns(2)
            nombre = c1.text_input("Nombre *", value=cli_edit["nombre"] if cli_edit else "")
            tel    = c2.text_input("Teléfono", value=cli_edit["telefono"] if cli_edit else "")
            email  = st.text_input("Email",    value=cli_edit["email"]    if cli_edit else "")
            if st.form_submit_button("💾 Guardar cliente", type="primary"):
                if not nombre:
                    st.error("El nombre es obligatorio.")
                else:
                    upsert_cliente({
                        "id":       cli_edit["id"] if cli_edit else None,
                        "nombre":   nombre,
                        "telefono": tel,
                        "email":    email,
                    })
                    st.success("✅ Cliente guardado.")
                    st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)
