"""views/inventario.py — Control de inventario"""
import streamlit as st
import pandas as pd
from database import (
    get_todos_productos, get_categorias, upsert_producto,
    update_stock, get_movimientos_inventario,
)


def render_inventario():
    st.markdown('<div class="tab-content">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📦 Gestión de Inventario</div>', unsafe_allow_html=True)

    productos  = get_todos_productos()
    categorias = get_categorias()

    # ── KPIs rápidos ────────────────────────────────────────────────────
    total_items  = len(productos)
    bajo_stock   = [p for p in productos if p["stock"] <= 5 and p["activo"]]
    sin_stock    = [p for p in productos if p["stock"] == 0 and p["activo"]]

    k1, k2, k3 = st.columns(3)
    k1.metric("Total productos", total_items)
    k2.metric("⚠️ Stock bajo (≤5)", len(bajo_stock))
    k3.metric("❌ Sin stock", len(sin_stock))

    # ── Alertas de stock bajo ───────────────────────────────────────────
    if bajo_stock:
        st.warning(f"**Productos con stock bajo:** " +
                   ", ".join(f"{p['imagen_emoji']} {p['nombre']} ({p['stock']})" for p in bajo_stock[:6]))

    st.markdown("---")

    sub_tab1, sub_tab2, sub_tab3 = st.tabs(["📋 Lista de productos", "➕ Agregar / Editar", "📜 Historial movimientos"])

    # ── Lista de productos ──────────────────────────────────────────────
    with sub_tab1:
        df = pd.DataFrame(productos)
        if not df.empty:
            df_show = df[["imagen_emoji","nombre","categoria","precio","costo","stock","activo"]].copy()
            df_show.columns = ["🖼️","Producto","Categoría","Precio $","Costo $","Stock","Activo"]
            df_show["Margen %"] = ((df["precio"] - df["costo"]) / df["precio"] * 100).round(1)

            # Resaltado condicional de stock
            def highlight_stock(row):
                if row["Stock"] == 0:
                    return ["background-color:#f8d7da"] * len(row)
                elif row["Stock"] <= 5:
                    return ["background-color:#fff3cd"] * len(row)
                return [""] * len(row)

            st.dataframe(
                df_show.style.apply(highlight_stock, axis=1),
                use_container_width=True, hide_index=True, height=420,
            )

        # ── Reposición rápida ─────────────────────────────────────────
        st.markdown("**Reposición rápida de stock**")
        if productos:
            prod_options = {p["id"]: f"{p['imagen_emoji']} {p['nombre']} (stock: {p['stock']})" for p in productos}
            c1, c2, c3 = st.columns([3, 2, 2])
            prod_id = c1.selectbox("Producto", list(prod_options.keys()),
                                   format_func=lambda x: prod_options[x], key="rep_prod")
            cantidad = c2.number_input("Cantidad a agregar", min_value=1, value=10, key="rep_cant")
            if c3.button("📥 Reponer", type="primary", key="rep_btn", use_container_width=True):
                update_stock(prod_id, cantidad, "reposición manual")
                st.success(f"Stock actualizado +{cantidad}")
                st.rerun()

    # ── Agregar / Editar producto ───────────────────────────────────────
    with sub_tab2:
        modo = st.radio("Modo", ["Agregar nuevo", "Editar existente"], horizontal=True, key="inv_modo")

        prod_edit = None
        if modo == "Editar existente" and productos:
            prod_opts = {p["id"]: f"{p['imagen_emoji']} {p['nombre']}" for p in productos}
            eid = st.selectbox("Selecciona producto", list(prod_opts.keys()),
                               format_func=lambda x: prod_opts[x], key="edit_prod_sel")
            prod_edit = next(p for p in productos if p["id"] == eid)

        cat_opts = {c["id"]: f"{c['emoji']} {c['nombre']}" for c in categorias}

        with st.form("form_producto"):
            c1, c2 = st.columns(2)
            nombre = c1.text_input("Nombre del producto *",
                                    value=prod_edit["nombre"] if prod_edit else "")
            emoji  = c2.text_input("Emoji", value=prod_edit["imagen_emoji"] if prod_edit else "🍽️")
            desc   = st.text_area("Descripción",
                                   value=prod_edit["descripcion"] if prod_edit else "", height=80)
            c3, c4, c5 = st.columns(3)
            cat_id = c3.selectbox("Categoría", list(cat_opts.keys()),
                                   format_func=lambda x: cat_opts[x],
                                   index=list(cat_opts.keys()).index(prod_edit["categoria_id"])
                                         if prod_edit and prod_edit["categoria_id"] in cat_opts else 0,
                                   key="prod_cat")
            precio = c4.number_input("Precio de venta $", min_value=0.0,
                                      value=float(prod_edit["precio"]) if prod_edit else 0.0, step=5.0)
            costo  = c5.number_input("Costo $", min_value=0.0,
                                      value=float(prod_edit["costo"]) if prod_edit else 0.0, step=5.0)
            c6, c7 = st.columns(2)
            stock  = c6.number_input("Stock inicial", min_value=0,
                                      value=int(prod_edit["stock"]) if prod_edit else 0)
            activo = c7.checkbox("Producto activo", value=bool(prod_edit["activo"]) if prod_edit else True)

            if precio > 0 and costo > 0:
                margen = (precio - costo) / precio * 100
                st.info(f"💡 Margen estimado: **{margen:.1f}%** · Ganancia por unidad: **${precio-costo:.2f}**")

            submitted = st.form_submit_button("💾 Guardar producto", type="primary")
            if submitted:
                if not nombre:
                    st.error("El nombre es obligatorio.")
                else:
                    data = {
                        "id":           prod_edit["id"] if prod_edit else None,
                        "nombre":       nombre,
                        "descripcion":  desc,
                        "categoria_id": cat_id,
                        "precio":       precio,
                        "costo":        costo,
                        "stock":        stock,
                        "activo":       1 if activo else 0,
                        "imagen_emoji": emoji,
                    }
                    upsert_producto(data)
                    st.success("✅ Producto guardado.")
                    st.rerun()

    # ── Historial de movimientos ────────────────────────────────────────
    with sub_tab3:
        movs = get_movimientos_inventario(limit=100)
        if movs:
            df_mov = pd.DataFrame(movs)
            df_mov = df_mov[["fecha","producto","tipo","cantidad","motivo"]]
            df_mov.columns = ["Fecha","Producto","Tipo","Cantidad","Motivo"]

            tipo_icon = {"entrada":"📥","salida":"📤","ajuste":"🔧"}
            df_mov["Tipo"] = df_mov["Tipo"].map(lambda t: f"{tipo_icon.get(t,'')} {t}")
            st.dataframe(df_mov, use_container_width=True, hide_index=True, height=420)
        else:
            st.info("No hay movimientos registrados aún.")

    st.markdown('</div>', unsafe_allow_html=True)
