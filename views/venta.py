"""views/venta.py — Punto de Venta"""
import streamlit as st
from database import get_productos_activos, get_categorias, get_mesas, get_clientes, registrar_venta, set_estado_mesa

def _agregar(prod):
    for item in st.session_state.carrito:
        if item["id"] == prod["id"]:
            item["cantidad"] += 1
            return
    st.session_state.carrito.append({"id": prod["id"], "nombre": prod["nombre"], "precio": float(prod["precio"]), "cantidad": 1, "emoji": prod["imagen_emoji"], "notas": ""})

def _grid(lista, prefijo):
    if not lista:
        st.info("Sin productos.")
        return
    for i in range(0, len(lista), 3):
        fila = lista[i:i+3]
        cols = st.columns(3)
        for j, p in enumerate(fila):
            with cols[j]:
                sin_stock = p["stock"] <= 0
                stock_txt = "❌ Sin stock" if sin_stock else f"⚠️ {p['stock']}" if p["stock"] <= 5 else f"Stock: {p['stock']}"
                if st.button(f"{p['imagen_emoji']} {p['nombre']}\n${float(p['precio']):.0f}  ·  {stock_txt}", key=f"{prefijo}_{p['id']}_{i}_{j}", disabled=sin_stock, use_container_width=True):
                    _agregar(p)
                    st.rerun()

def render_venta():
    productos = get_productos_activos()
    categorias = get_categorias()
    mesas = get_mesas()
    clientes = get_clientes()

    if st.session_state.get("venta_exitosa"):
        st.success(f"✅ Venta #{st.session_state.get('ultimo_ticket')} registrada")
        st.session_state.venta_exitosa = False

    c1, c2, c3 = st.columns(3)
    with c1:
        tipo = st.selectbox("Tipo de servicio", ["local","para_llevar","delivery"], format_func=lambda x: {"local":"🪑 En mesa","para_llevar":"🥡 Para llevar","delivery":"🛵 Delivery"}[x], key="tipo_sel")
        st.session_state.tipo_servicio = tipo
    with c2:
        if tipo == "local":
            op = {0: "— Sin mesa —"}
            op.update({m["id"]: f"Mesa {m['numero']}" for m in mesas if m["estado"] == "libre"})
            mid = st.selectbox("Mesa", list(op.keys()), format_func=lambda x: op[x], key="mesa_sel2")
            st.session_state.mesa_sel = mid if mid != 0 else None
        elif tipo == "delivery":
            st.number_input("Costo envío $", min_value=0, value=30, step=5, key="envio_inp")
            st.session_state.mesa_sel = None
        else:
            st.session_state.mesa_sel = None
    with c3:
        op2 = {0: "— Cliente general —"}
        op2.update({c["id"]: f"👤 {c['nombre']}" for c in clientes})
        cid = st.selectbox("Cliente", list(op2.keys()), format_func=lambda x: op2[x], key="cli_sel2")
        st.session_state.cliente_sel = cid if cid != 0 else None

    st.divider()
    cm, ct = st.columns([13, 7], gap="medium")

    with cm:
        busqueda = st.text_input("🔍 Buscar…", key="busq", placeholder="Escribe para filtrar")
        filtrados = [p for p in productos if busqueda.lower() in p["nombre"].lower()] if busqueda else productos
        if not categorias:
            st.warning("Sin categorías.")
            return
        tabs = st.tabs([f"{c['emoji']} {c['nombre']}" for c in categorias] + ["⭐ Todos"])
        for idx, cat in enumerate(categorias):
            with tabs[idx]:
                _grid([p for p in filtrados if p["categoria_id"] == cat["id"]], f"cat{cat['id']}")
        with tabs[-1]:
            _grid(filtrados, "todos")

    with ct:
        st.markdown("### 🧾 Ticket")
        carrito = st.session_state.carrito
        if not carrito:
            st.markdown("<div style='text-align:center;color:#8b7355;padding:40px 0;font-size:14px;'>🛒<br><br>Carrito vacío<br>Selecciona productos</div>", unsafe_allow_html=True)
        else:
            borrar = []
            for idx, item in enumerate(carrito):
                a, b, c, d = st.columns([4,2,2,1])
                a.markdown(f"**{item['emoji']} {item['nombre']}**")
                a.caption(f"${item['precio']:.0f} c/u")
                qty = b.number_input("q", min_value=1, max_value=99, value=item["cantidad"], key=f"q_{idx}", label_visibility="collapsed")
                carrito[idx]["cantidad"] = qty
                c.markdown(f"**${item['precio']*qty:.0f}**")
                if d.button("✕", key=f"x_{idx}"):
                    borrar.append(idx)
            for i in sorted(borrar, reverse=True):
                st.session_state.carrito.pop(i)
            if borrar:
                st.rerun()

            st.divider()
            subtotal = sum(i["precio"]*i["cantidad"] for i in carrito)
            desc = st.number_input("Descuento $", min_value=0.0, max_value=float(subtotal), value=0.0, step=5.0, key="desc_inp")
            envio = float(st.session_state.get("envio_inp", 30)) if tipo == "delivery" else 0.0
            total = float(subtotal) - float(desc) + float(envio)
            st.metric("Subtotal", f"${subtotal:.2f}")
            st.markdown(f"<div style='font-family:serif;font-size:28px;font-weight:900;color:#c0392b;text-align:center;padding:10px 0;'>TOTAL: ${total:.2f}</div>", unsafe_allow_html=True)
            metodo = st.radio("Pago", ["efectivo","tarjeta","transferencia"], format_func=lambda x: {"efectivo":"💵 Efectivo","tarjeta":"💳 Tarjeta","transferencia":"📱 Transferencia"}[x], horizontal=True, key="metodo_sel")
            if metodo == "efectivo":
                pago = st.number_input("Pago con $", min_value=float(total), value=float(total), step=10.0, key="pago_inp")
                if pago > total:
                    st.success(f"💰 Cambio: **${pago-total:.2f}**")
            notas = st.text_input("Notas", placeholder="Alergias, preferencias…", key="notas_inp")
            b1, b2 = st.columns(2)
            with b1:
                if st.button("🗑️ Vaciar", use_container_width=True, key="btn_vaciar"):
                    st.session_state.carrito = []
                    st.rerun()
            with b2:
                if st.button("💰 COBRAR", type="primary", use_container_width=True, key="btn_cobrar"):
                    try:
                        vid = registrar_venta(carrito=st.session_state.carrito, metodo_pago=metodo, tipo_servicio=st.session_state.tipo_servicio, costo_envio=envio, descuento=desc, mesa_id=st.session_state.get("mesa_sel"), cliente_id=st.session_state.get("cliente_sel"), notas=notas)
                        if st.session_state.get("mesa_sel"):
                            set_estado_mesa(st.session_state["mesa_sel"], "libre")
                        st.session_state.carrito = []
                        st.session_state.venta_exitosa = True
                        st.session_state.ultimo_ticket = vid
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")
