"""views/config.py — Configuración"""
import streamlit as st
import pandas as pd
from database import get_categorias, get_conn

def render_config():
    st.markdown('<div class="tab-content">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">⚙️ Configuración del Sistema</div>', unsafe_allow_html=True)
    sub1, sub2, sub3 = st.tabs(["🏷️ Categorías", "🗃️ Base de datos", "ℹ️ Acerca de"])

    with sub1:
        cats = get_categorias()
        if cats:
            df_c = pd.DataFrame(cats)[["emoji","nombre","orden"]]
            df_c.columns = ["Emoji","Categoría","Orden"]
            st.dataframe(df_c, use_container_width=True, hide_index=True)
        with st.form("form_cat"):
            c1, c2, c3 = st.columns(3)
            cat_nombre = c1.text_input("Nombre *")
            cat_emoji = c2.text_input("Emoji", value="🍽️")
            cat_orden = c3.number_input("Orden", min_value=0, value=len(cats)+1)
            if st.form_submit_button("➕ Agregar categoría", type="primary"):
                if cat_nombre:
                    with get_conn() as conn:
                        with conn.cursor() as cur:
                            cur.execute("INSERT INTO categorias (nombre,emoji,orden) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", (cat_nombre, cat_emoji, cat_orden))
                    st.success(f"Categoría '{cat_nombre}' creada.")
                    st.rerun()

    with sub2:
        st.info("📂 Base de datos conectada a **Supabase** (PostgreSQL en la nube).")
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
                tablas = cur.fetchall()
        st.markdown("**Tablas activas:**")
        for t in tablas:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(f"SELECT COUNT(*) FROM {t[0]}")
                    count = cur.fetchone()[0]
            st.markdown(f"- `{t[0]}` — **{count}** registros")
        st.markdown("**Exportar datos:**")
        with get_conn() as conn:
            df_exp = pd.read_sql("""
                SELECT v.id, v.fecha, v.total, v.metodo_pago, v.tipo_servicio,
                       p.nombre AS producto, dv.cantidad, dv.precio_unitario,
                       dv.cantidad * dv.precio_unitario AS subtotal_linea
                FROM ventas v
                JOIN detalle_venta dv ON v.id = dv.venta_id
                JOIN productos p ON dv.producto_id = p.id
                ORDER BY v.fecha DESC
            """, conn)
        if not df_exp.empty:
            csv = df_exp.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Exportar todas las ventas (CSV)", csv, "ventas_completas.csv", "text/csv", type="primary")
        else:
            st.info("No hay ventas para exportar aún.")

    with sub3:
        st.markdown("""
        <div style="background:white;border:1px solid #e8dcc8;border-radius:16px;padding:28px;max-width:500px">
          <div style="font-family:'Fraunces',serif;font-size:28px;font-weight:900;color:#1a0a00">🍳 La Casa del Chilaquil</div>
          <div style="color:#8b7355;margin-top:4px;font-size:14px">Sistema POS v2.0 — Supabase Edition</div>
          <hr style="border-color:#e8dcc8;margin:16px 0">
          <div style="font-size:13px;color:#2d1a00;line-height:1.8">
            ✅ Punto de venta con carrito<br>
            ✅ Base de datos en la nube (Supabase)<br>
            ✅ Tabla detalle_venta por ticket<br>
            ✅ Control de mesas en tiempo real<br>
            ✅ Inventario con historial<br>
            ✅ Clientes frecuentes<br>
            ✅ Reportes y top productos<br>
            ✅ Registro de gastos<br>
            ✅ Exportación a CSV
          </div>
          <hr style="border-color:#e8dcc8;margin:16px 0">
          <div style="font-size:12px;color:#8b7355">Python · Streamlit · PostgreSQL · Supabase</div>
        </div>
        """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
