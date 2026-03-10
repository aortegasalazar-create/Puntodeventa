"""views/reportes.py — Reportes y análisis del negocio"""
import streamlit as st
import pandas as pd
from database import (
    get_ventas_hoy, get_detalle_venta, get_resumen_periodo,
    get_top_productos, get_utilidad_estimada, get_gastos_hoy,
    registrar_gasto,
)

def render_reportes():
    st.markdown('<div class="tab-content">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📊 Panel de Reportes</div>', unsafe_allow_html=True)
    sub1, sub2, sub3, sub4 = st.tabs(["📅 Hoy", "📈 Tendencias", "🏆 Top productos", "💸 Gastos"])
    with sub1:
        ventas = get_ventas_hoy()
        utilidad = get_utilidad_estimada()
        gastos_hoy = get_gastos_hoy()
        total_ing = sum(v["total"] for v in ventas)
        total_env = sum(v["costo_envio"] for v in ventas)
        total_gasto = sum(g["monto"] for g in gastos_hoy)
        utilidad_neta = (utilidad["utilidad"] or 0) - total_gasto
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("💵 Ingresos", f"${total_ing:.2f}")
        k2.metric("🎟️ Tickets", len(ventas))
        k3.metric("🛵 Envíos", f"${total_env:.2f}")
        k4.metric("📦 Costo", f"${utilidad['costo_total'] or 0:.2f}")
        k5.metric("✨ Utilidad", f"${utilidad_neta:.2f}")
        if ventas:
            st.info(f"🎯 Ticket promedio: **${total_ing/len(ventas):.2f}**")
        st.markdown("---")
        st.markdown("**Historial de ventas de hoy**")
        if ventas:
            for v in ventas:
                with st.expander(f"#{v['id']} · {v['fecha'][11:16]} · **${v['total']:.2f}** · {v['metodo_pago']}"):
                    for d in get_detalle_venta(v["id"]):
                        st.write(f"  {d['emoji']} {d['producto']} × {d['cantidad']} — ${d['subtotal_linea']:.2f}")
                    if v["notas"]:
                        st.caption(f"📝 {v['notas']}")
        else:
            st.info("No hay ventas registradas hoy.")
    with sub2:
        periodo = st.selectbox("Período", [7, 14, 30, 60], format_func=lambda x: f"Últimos {x} días")
        datos = get_resumen_periodo(periodo)
        if datos:
            df = pd.DataFrame(datos)
            df["dia"] = pd.to_datetime(df["dia"])
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**📈 Ingresos diarios**")
                st.bar_chart(df.set_index("dia")["ingresos"], color="#c0392b", height=260)
            with c2:
                st.markdown("**🎟️ Tickets diarios**")
                st.bar_chart(df.set_index("dia")["tickets"], color="#d4a017", height=260)
            df_show = df.copy()
            df_show["dia"] = df_show["dia"].dt.strftime("%a %d %b")
            df_show.columns = ["Día","Tickets","Ingresos $","Envíos $"]
            st.dataframe(df_show, use_container_width=True, hide_index=True)
            csv = df_show.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Exportar CSV", csv, f"ventas_{periodo}dias.csv", "text/csv")
        else:
            st.info("No hay datos suficientes aún.")
    with sub3:
        top = get_top_productos(12)
        if top:
            df_top = pd.DataFrame(top)
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Por unidades vendidas**")
                st.bar_chart(df_top.set_index(df_top["emoji"] + " " + df_top["nombre"])["unidades"], color="#27ae60", height=300)
            with c2:
                st.markdown("**Por ingresos $**")
                st.bar_chart(df_top.set_index(df_top["emoji"] + " " + df_top["nombre"])["ingresos"], color="#2980b9", height=300)
            df_show = df_top[["emoji","nombre","unidades","ingresos"]].copy()
            df_show.columns = ["","Producto","Unidades","Ingresos $"]
            st.dataframe(df_show, use_container_width=True, hide_index=True)
        else:
            st.info("Aún no hay ventas con detalle registradas.")
    with sub4:
        st.markdown("**Registrar gasto**")
        with st.form("form_gasto"):
            c1, c2, c3 = st.columns(3)
            concepto = c1.text_input("Concepto *")
            monto = c2.number_input("Monto $", min_value=1.0, step=10.0)
            cat_g = c3.selectbox("Categoría", ["insumos","servicios","nomina","mantenimiento","otro"])
            if st.form_submit_button("💾 Registrar", type="primary"):
                if concepto:
                    registrar_gasto(concepto, monto, cat_g, "")
                    st.success("Gasto registrado.")
                    st.rerun()
        gastos = get_gastos_hoy()
        if gastos:
            st.markdown(f"**Total hoy: ${sum(g['monto'] for g in gastos):.2f}**")
            df_g = pd.DataFrame(gastos)[["fecha","concepto","categoria","monto"]]
            df_g.columns = ["Hora","Concepto","Categoría","Monto $"]
            df_g["Hora"] = df_g["Hora"].str[11:16]
            st.dataframe(df_g, use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)
