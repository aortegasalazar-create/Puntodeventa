import os
import psycopg2
import psycopg2.extras
from contextlib import contextmanager

DATABASE_URL = os.environ.get("DATABASE_URL", "")

@contextmanager
def get_conn():
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _fetch(conn, sql, params=()):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]

def _exec(conn, sql, params=()):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        try:
            return cur.fetchone()[0]
        except:
            return None

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS categorias (id SERIAL PRIMARY KEY, nombre TEXT NOT NULL UNIQUE, emoji TEXT DEFAULT '🍽️', orden INT DEFAULT 0);
            CREATE TABLE IF NOT EXISTS productos (id SERIAL PRIMARY KEY, nombre TEXT NOT NULL, descripcion TEXT DEFAULT '', categoria_id INT REFERENCES categorias(id) ON DELETE SET NULL, precio NUMERIC(10,2) NOT NULL CHECK(precio >= 0), costo NUMERIC(10,2) DEFAULT 0, stock INT NOT NULL DEFAULT 0 CHECK(stock >= 0), activo BOOLEAN DEFAULT TRUE, imagen_emoji TEXT DEFAULT '🍽️');
            CREATE TABLE IF NOT EXISTS clientes (id SERIAL PRIMARY KEY, nombre TEXT NOT NULL, telefono TEXT DEFAULT '', email TEXT DEFAULT '', puntos INT DEFAULT 0, creado TIMESTAMP DEFAULT NOW());
            CREATE TABLE IF NOT EXISTS mesas (id SERIAL PRIMARY KEY, numero TEXT NOT NULL UNIQUE, capacidad INT DEFAULT 4, estado TEXT DEFAULT 'libre' CHECK(estado IN ('libre','ocupada','reservada')));
            CREATE TABLE IF NOT EXISTS ventas (id SERIAL PRIMARY KEY, fecha TIMESTAMP DEFAULT NOW(), subtotal NUMERIC(10,2) DEFAULT 0, descuento NUMERIC(10,2) DEFAULT 0, costo_envio NUMERIC(10,2) DEFAULT 0, total NUMERIC(10,2) NOT NULL DEFAULT 0, metodo_pago TEXT DEFAULT 'efectivo', tipo_servicio TEXT DEFAULT 'local', mesa_id INT REFERENCES mesas(id) ON DELETE SET NULL, cliente_id INT REFERENCES clientes(id) ON DELETE SET NULL, notas TEXT DEFAULT '', estado TEXT DEFAULT 'pagada');
            CREATE TABLE IF NOT EXISTS detalle_venta (id SERIAL PRIMARY KEY, venta_id INT NOT NULL REFERENCES ventas(id) ON DELETE CASCADE, producto_id INT NOT NULL REFERENCES productos(id), cantidad INT NOT NULL DEFAULT 1, precio_unitario NUMERIC(10,2) NOT NULL, notas TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS movimientos_inventario (id SERIAL PRIMARY KEY, producto_id INT NOT NULL REFERENCES productos(id), tipo TEXT NOT NULL, cantidad INT NOT NULL, motivo TEXT DEFAULT '', fecha TIMESTAMP DEFAULT NOW());
            CREATE TABLE IF NOT EXISTS gastos (id SERIAL PRIMARY KEY, concepto TEXT NOT NULL, monto NUMERIC(10,2) NOT NULL, categoria TEXT DEFAULT 'general', fecha TIMESTAMP DEFAULT NOW(), notas TEXT DEFAULT '');
            """)
    _seed_demo_data()

def _seed_demo_data():
    with get_conn() as conn:
        if _fetch(conn, "SELECT COUNT(*) AS n FROM productos")[0]["n"] > 0:
            return
        cats = [("Chilaquiles","🍳",1),("Antojitos","🌮",2),("Bebidas","🥤",3),("Postres","🍮",4)]
        for c in cats:
            _exec(conn, "INSERT INTO categorias (nombre,emoji,orden) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", c)
        prods = [
            ("Chilaquiles Rojos","Con crema y queso",1,85,30,50,"🍳"),
            ("Chilaquiles Verdes","Salsa verde tatemada",1,85,30,50,"🥗"),
            ("Chilaquiles con Huevo","Con huevo estrellado",1,95,35,40,"🍳"),
            ("Chilaquiles con Pollo","Pechuga desmenuzada",1,110,40,30,"🍗"),
            ("Taco de Canasta","3 tacos surtidos",2,55,20,60,"🌮"),
            ("Quesadilla","Queso Oaxaca + hongo",2,70,25,40,"🧀"),
            ("Gordita","Chicharrón o frijoles",2,45,15,30,"🫓"),
            ("Agua Fresca","Jamaica, horchata, limón",3,35,8,80,"🥤"),
            ("Café de Olla","Canela y piloncillo",3,40,10,50,"☕"),
            ("Refresco","Coca, Fanta, Sprite",3,30,10,60,"🥤"),
            ("Flan Napolitano","Receta de la abuela",4,55,15,20,"🍮"),
            ("Arroz con Leche","Con canela molida",4,45,12,25,"🍚"),
        ]
        for p in prods:
            _exec(conn, "INSERT INTO productos (nombre,descripcion,categoria_id,precio,costo,stock,imagen_emoji) VALUES (%s,%s,%s,%s,%s,%s,%s)", p)
        for i in range(1,9):
            _exec(conn, "INSERT INTO mesas (numero,capacidad) VALUES (%s,%s) ON CONFLICT DO NOTHING", (str(i),4))

def get_productos_activos():
    with get_conn() as conn:
        return _fetch(conn, "SELECT p.*, c.nombre AS categoria, c.emoji AS cat_emoji FROM productos p LEFT JOIN categorias c ON p.categoria_id = c.id WHERE p.activo = TRUE ORDER BY c.orden, p.nombre")

def get_categorias():
    with get_conn() as conn:
        return _fetch(conn, "SELECT * FROM categorias ORDER BY orden, nombre")

def get_todos_productos():
    with get_conn() as conn:
        return _fetch(conn, "SELECT p.*, c.nombre AS categoria FROM productos p LEFT JOIN categorias c ON p.categoria_id = c.id ORDER BY c.orden, p.nombre")

def update_stock(producto_id, delta, motivo="reposición"):
    with get_conn() as conn:
        _exec(conn, "UPDATE productos SET stock = stock + %s WHERE id = %s", (delta, producto_id))
        _exec(conn, "INSERT INTO movimientos_inventario (producto_id,tipo,cantidad,motivo) VALUES (%s,%s,%s,%s)", (producto_id, "entrada" if delta > 0 else "salida", abs(delta), motivo))

def upsert_producto(data):
    with get_conn() as conn:
        if data.get("id"):
            _exec(conn, "UPDATE productos SET nombre=%s,descripcion=%s,categoria_id=%s,precio=%s,costo=%s,stock=%s,activo=%s,imagen_emoji=%s WHERE id=%s",
                (data["nombre"],data["descripcion"],data["categoria_id"],data["precio"],data["costo"],data["stock"],data["activo"],data["imagen_emoji"],data["id"]))
        else:
            _exec(conn, "INSERT INTO productos (nombre,descripcion,categoria_id,precio,costo,stock,imagen_emoji) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (data["nombre"],data["descripcion"],data["categoria_id"],data["precio"],data["costo"],data["stock"],data["imagen_emoji"]))

def registrar_venta(carrito, metodo_pago, tipo_servicio, costo_envio, descuento, mesa_id, cliente_id, notas):
    subtotal = sum(i["precio"] * i.get("cantidad",1) for i in carrito)
    total = subtotal - descuento + costo_envio
    with get_conn() as conn:
        venta_id = _exec(conn, "INSERT INTO ventas (subtotal,descuento,costo_envio,total,metodo_pago,tipo_servicio,mesa_id,cliente_id,notas) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
            (subtotal,descuento,costo_envio,total,metodo_pago,tipo_servicio,mesa_id or None,cliente_id or None,notas))
        for item in carrito:
            qty = item.get("cantidad",1)
            _exec(conn, "INSERT INTO detalle_venta (venta_id,producto_id,cantidad,precio_unitario) VALUES (%s,%s,%s,%s)", (venta_id,item["id"],qty,item["precio"]))
            _exec(conn, "UPDATE productos SET stock = stock - %s WHERE id = %s", (qty,item["id"]))
            _exec(conn, "INSERT INTO movimientos_inventario (producto_id,tipo,cantidad,motivo) VALUES (%s,'salida',%s,%s)", (item["id"],qty,f"venta #{venta_id}"))
    return venta_id

def get_ventas_hoy():
    with get_conn() as conn:
        return _fetch(conn, "SELECT v.*, m.numero AS mesa_num, c.nombre AS cliente_nombre FROM ventas v LEFT JOIN mesas m ON v.mesa_id = m.id LEFT JOIN clientes c ON v.cliente_id = c.id WHERE v.fecha::date = CURRENT_DATE AND v.estado != 'cancelada' ORDER BY v.fecha DESC")

def get_detalle_venta(venta_id):
    with get_conn() as conn:
        return _fetch(conn, "SELECT dv.*, p.nombre AS producto, p.imagen_emoji AS emoji, dv.cantidad * dv.precio_unitario AS subtotal_linea FROM detalle_venta dv JOIN productos p ON dv.producto_id = p.id WHERE dv.venta_id = %s", (venta_id,))

def get_resumen_periodo(dias=7):
    with get_conn() as conn:
        return _fetch(conn, "SELECT fecha::date AS dia, COUNT(*) AS tickets, SUM(total) AS ingresos, SUM(costo_envio) AS envios FROM ventas WHERE fecha::date >= CURRENT_DATE - %s AND estado != 'cancelada' GROUP BY dia ORDER BY dia", (dias,))

def get_top_productos(limite=10):
    with get_conn() as conn:
        return _fetch(conn, "SELECT p.nombre, p.imagen_emoji AS emoji, SUM(dv.cantidad) AS unidades, SUM(dv.cantidad * dv.precio_unitario) AS ingresos FROM detalle_venta dv JOIN productos p ON dv.producto_id = p.id JOIN ventas v ON dv.venta_id = v.id WHERE v.estado != 'cancelada' GROUP BY p.id, p.nombre, p.imagen_emoji ORDER BY unidades DESC LIMIT %s", (limite,))

def get_utilidad_estimada():
    with get_conn() as conn:
        rows = _fetch(conn, "SELECT COALESCE(SUM(dv.cantidad * dv.precio_unitario),0) AS ventas_brutas, COALESCE(SUM(dv.cantidad * p.costo),0) AS costo_total, COALESCE(SUM(dv.cantidad * (dv.precio_unitario - p.costo)),0) AS utilidad FROM detalle_venta dv JOIN productos p ON dv.producto_id = p.id JOIN ventas v ON dv.venta_id = v.id WHERE v.fecha::date = CURRENT_DATE AND v.estado != 'cancelada'")
    return rows[0] if rows else {"ventas_brutas":0,"costo_total":0,"utilidad":0}

def get_mesas():
    with get_conn() as conn:
        return _fetch(conn, "SELECT * FROM mesas ORDER BY numero")

def set_estado_mesa(mesa_id, estado):
    with get_conn() as conn:
        _exec(conn, "UPDATE mesas SET estado=%s WHERE id=%s", (estado, mesa_id))

def get_clientes():
    with get_conn() as conn:
        return _fetch(conn, "SELECT * FROM clientes ORDER BY nombre")

def upsert_cliente(data):
    with get_conn() as conn:
        if data.get("id"):
            _exec(conn, "UPDATE clientes SET nombre=%s,telefono=%s,email=%s WHERE id=%s", (data["nombre"],data["telefono"],data["email"],data["id"]))
        else:
            _exec(conn, "INSERT INTO clientes (nombre,telefono,email) VALUES (%s,%s,%s)", (data["nombre"],data["telefono"],data["email"]))

def registrar_gasto(concepto, monto, categoria, notas=""):
    with get_conn() as conn:
        _exec(conn, "INSERT INTO gastos (concepto,monto,categoria,notas) VALUES (%s,%s,%s,%s)", (concepto,monto,categoria,notas))

def get_gastos_hoy():
    with get_conn() as conn:
        return _fetch(conn, "SELECT * FROM gastos WHERE fecha::date = CURRENT_DATE ORDER BY fecha DESC")

def get_movimientos_inventario(producto_id=None, limit=50):
    with get_conn() as conn:
        if producto_id:
            return _fetch(conn, "SELECT mi.*, p.nombre AS producto FROM movimientos_inventario mi JOIN productos p ON mi.producto_id = p.id WHERE mi.producto_id = %s ORDER BY mi.fecha DESC LIMIT %s", (producto_id, limit))
        return _fetch(conn, "SELECT mi.*, p.nombre AS producto FROM movimientos_inventario mi JOIN productos p ON mi.producto_id = p.id ORDER BY mi.fecha DESC LIMIT %s", (limit,))
