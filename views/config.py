"""views/config.py — Configuración del sistema POS"""
import streamlit as st
from database import get_categorias, get_conn


def render_config():
    st.markdown('<div class="tab-content">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">⚙️ Configuración del Sistema</div>', unsafe_allow_html=True)

    sub1, sub2, sub3 = st.tabs(["🏷️ Categorías", "🗃️ Base de datos", "ℹ️ Acerca de"])

    # ── CATEGORÍAS ────────────────────────────────────────────────────────
    with sub1:
        cats = get_categorias()
        if cats:
            import pandas as pd
            df_c = pd.DataFrame(cats)[["emoji","nombre","orden"]]
            df_c.columns = ["Emoji","Categoría","Orden"]
            st.dataframe(df_c, use_container_width=True, hide_index=True)

        with st.form("form_cat"):
            c1, c2, c3 = st.columns(3)
            cat_nombre = c1.text_input("Nombre *")
            cat_emoji  = c2.text_input("Emoji", value="🍽️")
            cat_orden  = c3.number_input("Orden", min_value=0, value=len(cats)+1)
            if st.form_submit_button("➕ Agregar categoría", type="primary"):
                if cat_nombre:
                    with get_conn() as conn:
                        conn.execute(
                            "INSERT OR IGNORE INTO categorias (nombre, emoji, orden) VALUES (?,?,?)",
                            (cat_nombre, cat_emoji, cat_orden),
                        )
                    st.success(f"Categoría '{cat_nombre}' creada.")
                    st.rerun()

    # ── BASE DE DATOS ─────────────────────────────────────────────────────
    with sub2:
        st.info("📂 La base de datos se guarda en **pos_lacasa.db** en la carpeta del proyecto.")

        col1, col2 = st.columns(2)
        with col1:
            with get_conn() as conn:
                tablas = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).fetchall()
            st.markdown("**Tablas en la base de datos:**")
            for t in tablas:
                with get_conn() as conn:
                    count = conn.execute(f"SELECT COUNT(*) FROM {t[0]}").fetchone()[0]
                st.markdown(f"- `{t[0]}` — **{count}** registros")

        with col2:
            st.markdown("**Exportar datos:**")
            with get_conn() as conn:
                import pandas as pd
                df_exp = pd.read_sql_query("""
                    SELECT v.id, v.fecha, v.total, v.metodo_pago, v.tipo_servicio,
                           p.nombre AS producto, dv.cantidad, dv.precio_unitario, dv.subtotal_linea
                    FROM ventas v
                    JOIN detalle_venta dv ON v.id = dv.venta_id
                    JOIN productos p ON dv.producto_id = p.id
                    ORDER BY v.fecha DESC
                """, conn)

            if not df_exp.empty:
                csv = df_exp.to_csv(index=False).encode("utf-8")
                st.download_button("⬇️ Exportar todas las ventas (CSV)", csv,
                                   "ventas_completas.csv", "text/csv", type="primary")
            else:
                st.info("No hay ventas para exportar aún.")

    # ── ACERCA DE ─────────────────────────────────────────────────────────
    with sub3:
        st.markdown("""
        <div style="background:white;border:1px solid #e8dcc8;border-radius:16px;padding:28px;max-width:500px">
          <div style="font-family:'Fraunces',serif;font-size:28px;font-weight:900;color:#1a0a00">
            🍳 La Casa del Chilaquil
          </div>
          <div style="color:#8b7355;margin-top:4px;font-size:14px">Sistema POS v2.0</div>
          <hr style="border-color:#e8dcc8;margin:16px 0">
          <div style="font-size:13px;color:#2d1a00;line-height:1.8">
            <b>Módulos activos:</b><br>
            ✅ Punto de venta con carrito inteligente<br>
            ✅ Tabla detalle_venta (ítems por ticket)<br>
            ✅ Control de mesas en tiempo real<br>
            ✅ Inventario con historial de movimientos<br>
            ✅ Clientes frecuentes<br>
            ✅ Reportes de tendencias y top productos<br>
            ✅ Registro de gastos del día<br>
            ✅ Exportación a CSV<br>
            ✅ Transacciones atómicas (sin datos corruptos)<br>
            ✅ Márgenes y utilidad estimada
          </div>
          <hr style="border-color:#e8dcc8;margin:16px 0">
          <div style="font-size:12px;color:#8b7355">
            Construido con Python · Streamlit · SQLite
          </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)
