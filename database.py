"""
database.py — Capa de datos del POS La Casa del Chilaquil
Maneja conexión, creación de tablas y todas las consultas SQL.
"""
import sqlite3
from datetime import datetime
from contextlib import contextmanager

DB_PATH = "pos_lacasa.db"


@contextmanager
def get_conn():
    """Context manager que garantiza transacciones atómicas y cierre limpio."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # Acceso por nombre de columna
    conn.execute("PRAGMA foreign_keys = ON") # Activar claves foráneas
    conn.execute("PRAGMA journal_mode = WAL") # Mejor rendimiento concurrente
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ─────────────────────────────────────────────
# INICIALIZACIÓN DE TABLAS
# ─────────────────────────────────────────────

def init_db():
    """Crea todas las tablas si no existen. Idempotente."""
    with get_conn() as conn:
        conn.executescript("""
        -- Categorías del menú
        CREATE TABLE IF NOT EXISTS categorias (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre  TEXT    NOT NULL UNIQUE,
            emoji   TEXT    DEFAULT '🍽️',
            orden   INTEGER DEFAULT 0
        );

        -- Productos del menú
        CREATE TABLE IF NOT EXISTS productos (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre      TEXT    NOT NULL,
            descripcion TEXT    DEFAULT '',
            categoria_id INTEGER REFERENCES categorias(id) ON DELETE SET NULL,
            precio      REAL    NOT NULL CHECK(precio >= 0),
            costo       REAL    DEFAULT 0 CHECK(costo >= 0),
            stock       INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            activo      INTEGER DEFAULT 1,
            imagen_emoji TEXT   DEFAULT '🍽️'
        );

        -- Clientes frecuentes
        CREATE TABLE IF NOT EXISTS clientes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre   TEXT NOT NULL,
            telefono TEXT DEFAULT '',
            email    TEXT DEFAULT '',
            puntos   INTEGER DEFAULT 0,
            creado   TEXT DEFAULT (datetime('now','localtime'))
        );

        -- Mesas del restaurante
        CREATE TABLE IF NOT EXISTS mesas (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            numero   TEXT NOT NULL UNIQUE,
            capacidad INTEGER DEFAULT 4,
            estado   TEXT DEFAULT 'libre' CHECK(estado IN ('libre','ocupada','reservada'))
        );

        -- Cabecera de ventas
        CREATE TABLE IF NOT EXISTS ventas (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha        TEXT    DEFAULT (datetime('now','localtime')),
            subtotal     REAL    NOT NULL DEFAULT 0,
            descuento    REAL    DEFAULT 0,
            costo_envio  REAL    DEFAULT 0,
            total        REAL    NOT NULL DEFAULT 0,
            metodo_pago  TEXT    DEFAULT 'efectivo',
            tipo_servicio TEXT   DEFAULT 'local' CHECK(tipo_servicio IN ('local','para_llevar','delivery')),
            mesa_id      INTEGER REFERENCES mesas(id) ON DELETE SET NULL,
            cliente_id   INTEGER REFERENCES clientes(id) ON DELETE SET NULL,
            notas        TEXT    DEFAULT '',
            estado       TEXT    DEFAULT 'pagada' CHECK(estado IN ('abierta','pagada','cancelada'))
        );

        -- Detalle de cada venta (tabla que faltaba)
        CREATE TABLE IF NOT EXISTS detalle_venta (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id        INTEGER NOT NULL REFERENCES ventas(id) ON DELETE CASCADE,
            producto_id     INTEGER NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
            cantidad        INTEGER NOT NULL DEFAULT 1 CHECK(cantidad > 0),
            precio_unitario REAL    NOT NULL,
            subtotal_linea  REAL    GENERATED ALWAYS AS (cantidad * precio_unitario) VIRTUAL,
            notas           TEXT    DEFAULT ''
        );

        -- Historial de movimientos de inventario
        CREATE TABLE IF NOT EXISTS movimientos_inventario (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id  INTEGER NOT NULL REFERENCES productos(id),
            tipo         TEXT    NOT NULL CHECK(tipo IN ('entrada','salida','ajuste')),
            cantidad     INTEGER NOT NULL,
            motivo       TEXT    DEFAULT '',
            fecha        TEXT    DEFAULT (datetime('now','localtime'))
        );

        -- Gastos del restaurante
        CREATE TABLE IF NOT EXISTS gastos (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            concepto TEXT NOT NULL,
            monto    REAL NOT NULL CHECK(monto > 0),
            categoria TEXT DEFAULT 'general',
            fecha    TEXT DEFAULT (datetime('now','localtime')),
            notas    TEXT DEFAULT ''
        );
        """)
    _seed_demo_data()


def _seed_demo_data():
    """Inserta datos de ejemplo si la DB está vacía."""
    with get_conn() as conn:
        if conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0] > 0:
            return  # Ya tiene datos

        # Categorías
        cats = [
            ("Chilaquiles", "🍳", 1),
            ("Antojitos", "🌮", 2),
            ("Bebidas", "🥤", 3),
            ("Postres", "🍮", 4),
        ]
        conn.executemany(
            "INSERT INTO categorias (nombre, emoji, orden) VALUES (?,?,?)", cats
        )

        # Productos
        prods = [
            # (nombre, desc, cat_id, precio, costo, stock, emoji)
            ("Chilaquiles Rojos",    "Con crema y queso",       1, 85,  30, 50, "🍳"),
            ("Chilaquiles Verdes",   "Salsa verde tatemada",    1, 85,  30, 50, "🥗"),
            ("Chilaquiles con Huevo","Con huevo estrellado",    1, 95,  35, 40, "🍳"),
            ("Chilaquiles con Pollo","Pechuga desmenuzada",     1, 110, 40, 30, "🍗"),
            ("Taco de Canasta",      "3 tacos surtidos",        2, 55,  20, 60, "🌮"),
            ("Quesadilla",           "Queso Oaxaca + hongo",    2, 70,  25, 40, "🧀"),
            ("Gordita",              "Chicharrón o frijoles",   2, 45,  15, 30, "🫓"),
            ("Agua Fresca",          "Jamaica, horchata, limón",3, 35,  8,  80, "🥤"),
            ("Café de Olla",         "Canela y piloncillo",     3, 40,  10, 50, "☕"),
            ("Refresco",             "Coca, Fanta, Sprite",     3, 30,  10, 60, "🥤"),
            ("Flan Napolitano",      "Receta de la abuela",     4, 55,  15, 20, "🍮"),
            ("Arroz con Leche",      "Con canela molida",       4, 45,  12, 25, "🍚"),
        ]
        conn.executemany(
            "INSERT INTO productos (nombre, descripcion, categoria_id, precio, costo, stock, imagen_emoji) VALUES (?,?,?,?,?,?,?)",
            prods,
        )

        # Mesas
        mesas = [(str(i), 4) for i in range(1, 9)]
        conn.executemany("INSERT INTO mesas (numero, capacidad) VALUES (?,?)", mesas)


# ─────────────────────────────────────────────
# CONSULTAS — PRODUCTOS
# ─────────────────────────────────────────────

def get_productos_activos():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT p.*, c.nombre AS categoria, c.emoji AS cat_emoji
            FROM productos p
            LEFT JOIN categorias c ON p.categoria_id = c.id
            WHERE p.activo = 1
            ORDER BY c.orden, p.nombre
        """).fetchall()
    return [dict(r) for r in rows]


def get_categorias():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM categorias ORDER BY orden, nombre").fetchall()
    return [dict(r) for r in rows]


def get_todos_productos():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT p.*, c.nombre AS categoria
            FROM productos p LEFT JOIN categorias c ON p.categoria_id = c.id
            ORDER BY c.orden, p.nombre
        """).fetchall()
    return [dict(r) for r in rows]


def update_stock(producto_id: int, delta: int, motivo: str = "venta"):
    with get_conn() as conn:
        conn.execute(
            "UPDATE productos SET stock = stock + ? WHERE id = ?",
            (delta, producto_id),
        )
        conn.execute(
            "INSERT INTO movimientos_inventario (producto_id, tipo, cantidad, motivo) VALUES (?,?,?,?)",
            (producto_id, "entrada" if delta > 0 else "salida", abs(delta), motivo),
        )


def upsert_producto(data: dict):
    with get_conn() as conn:
        if data.get("id"):
            conn.execute("""
                UPDATE productos SET nombre=?, descripcion=?, categoria_id=?,
                precio=?, costo=?, stock=?, activo=?, imagen_emoji=?
                WHERE id=?
            """, (data["nombre"], data["descripcion"], data["categoria_id"],
                  data["precio"], data["costo"], data["stock"], data["activo"],
                  data["imagen_emoji"], data["id"]))
        else:
            conn.execute("""
                INSERT INTO productos (nombre, descripcion, categoria_id, precio, costo, stock, imagen_emoji)
                VALUES (?,?,?,?,?,?,?)
            """, (data["nombre"], data["descripcion"], data["categoria_id"],
                  data["precio"], data["costo"], data["stock"], data["imagen_emoji"]))


# ─────────────────────────────────────────────
# CONSULTAS — VENTAS
# ─────────────────────────────────────────────

def registrar_venta(carrito: list, metodo_pago: str, tipo_servicio: str,
                    costo_envio: float, descuento: float, mesa_id,
                    cliente_id, notas: str) -> int:
    """
    Transacción atómica: inserta venta + detalle + descuenta stock.
    Retorna el id de la venta creada.
    """
    subtotal = sum(i["precio"] * i.get("cantidad", 1) for i in carrito)
    total = subtotal - descuento + costo_envio

    with get_conn() as conn:
        cur = conn.execute("""
            INSERT INTO ventas (subtotal, descuento, costo_envio, total,
                                metodo_pago, tipo_servicio, mesa_id, cliente_id, notas)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (subtotal, descuento, costo_envio, total,
              metodo_pago, tipo_servicio, mesa_id or None, cliente_id or None, notas))
        venta_id = cur.lastrowid

        for item in carrito:
            qty = item.get("cantidad", 1)
            conn.execute("""
                INSERT INTO detalle_venta (venta_id, producto_id, cantidad, precio_unitario, notas)
                VALUES (?,?,?,?,?)
            """, (venta_id, item["id"], qty, item["precio"], item.get("notas", "")))
            # Descontar stock
            conn.execute(
                "UPDATE productos SET stock = stock - ? WHERE id = ?",
                (qty, item["id"]),
            )
            conn.execute("""
                INSERT INTO movimientos_inventario (producto_id, tipo, cantidad, motivo)
                VALUES (?,?,?,?)
            """, (item["id"], "salida", qty, f"venta #{venta_id}"))

    return venta_id


def get_ventas_hoy():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT v.*,
                   m.numero AS mesa_num,
                   c.nombre AS cliente_nombre
            FROM ventas v
            LEFT JOIN mesas m ON v.mesa_id = m.id
            LEFT JOIN clientes c ON v.cliente_id = c.id
            WHERE DATE(v.fecha) = DATE('now','localtime')
              AND v.estado != 'cancelada'
            ORDER BY v.fecha DESC
        """).fetchall()
    return [dict(r) for r in rows]


def get_detalle_venta(venta_id: int):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT dv.*, p.nombre AS producto, p.imagen_emoji AS emoji
            FROM detalle_venta dv
            JOIN productos p ON dv.producto_id = p.id
            WHERE dv.venta_id = ?
        """, (venta_id,)).fetchall()
    return [dict(r) for r in rows]


def get_resumen_periodo(dias: int = 7):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT DATE(fecha) AS dia,
                   COUNT(*)    AS tickets,
                   SUM(total)  AS ingresos,
                   SUM(costo_envio) AS envios
            FROM ventas
            WHERE DATE(fecha) >= DATE('now', ?, 'localtime')
              AND estado != 'cancelada'
            GROUP BY dia ORDER BY dia
        """, (f"-{dias} days",)).fetchall()
    return [dict(r) for r in rows]


def get_top_productos(limite: int = 10):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT p.nombre, p.imagen_emoji AS emoji,
                   SUM(dv.cantidad)        AS unidades,
                   SUM(dv.subtotal_linea)  AS ingresos
            FROM detalle_venta dv
            JOIN productos p ON dv.producto_id = p.id
            JOIN ventas v    ON dv.venta_id = v.id
            WHERE v.estado != 'cancelada'
            GROUP BY p.id
            ORDER BY unidades DESC
            LIMIT ?
        """, (limite,)).fetchall()
    return [dict(r) for r in rows]


def get_utilidad_estimada():
    with get_conn() as conn:
        row = conn.execute("""
            SELECT
                SUM(dv.subtotal_linea)                     AS ventas_brutas,
                SUM(dv.cantidad * p.costo)                 AS costo_total,
                SUM(dv.subtotal_linea) - SUM(dv.cantidad * p.costo) AS utilidad
            FROM detalle_venta dv
            JOIN productos p ON dv.producto_id = p.id
            JOIN ventas v    ON dv.venta_id = v.id
            WHERE DATE(v.fecha) = DATE('now','localtime')
              AND v.estado != 'cancelada'
        """).fetchone()
    return dict(row) if row else {"ventas_brutas": 0, "costo_total": 0, "utilidad": 0}


# ─────────────────────────────────────────────
# CONSULTAS — MESAS Y CLIENTES
# ─────────────────────────────────────────────

def get_mesas():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM mesas ORDER BY CAST(numero AS INTEGER)").fetchall()
    return [dict(r) for r in rows]


def set_estado_mesa(mesa_id: int, estado: str):
    with get_conn() as conn:
        conn.execute("UPDATE mesas SET estado=? WHERE id=?", (estado, mesa_id))


def get_clientes():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM clientes ORDER BY nombre").fetchall()
    return [dict(r) for r in rows]


def upsert_cliente(data: dict):
    with get_conn() as conn:
        if data.get("id"):
            conn.execute(
                "UPDATE clientes SET nombre=?, telefono=?, email=? WHERE id=?",
                (data["nombre"], data["telefono"], data["email"], data["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO clientes (nombre, telefono, email) VALUES (?,?,?)",
                (data["nombre"], data["telefono"], data["email"]),
            )


# ─────────────────────────────────────────────
# CONSULTAS — GASTOS
# ─────────────────────────────────────────────

def registrar_gasto(concepto: str, monto: float, categoria: str, notas: str = ""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO gastos (concepto, monto, categoria, notas) VALUES (?,?,?,?)",
            (concepto, monto, categoria, notas),
        )


def get_gastos_hoy():
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT * FROM gastos
            WHERE DATE(fecha) = DATE('now','localtime')
            ORDER BY fecha DESC
        """).fetchall()
    return [dict(r) for r in rows]


def get_movimientos_inventario(producto_id: int = None, limit: int = 50):
    with get_conn() as conn:
        if producto_id:
            rows = conn.execute("""
                SELECT mi.*, p.nombre AS producto FROM movimientos_inventario mi
                JOIN productos p ON mi.producto_id = p.id
                WHERE mi.producto_id = ? ORDER BY mi.fecha DESC LIMIT ?
            """, (producto_id, limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT mi.*, p.nombre AS producto FROM movimientos_inventario mi
                JOIN productos p ON mi.producto_id = p.id
                ORDER BY mi.fecha DESC LIMIT ?
            """, (limit,)).fetchall()
    return [dict(r) for r in rows]
