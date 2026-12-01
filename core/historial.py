"""Historial local de ejercicios en SQLite.

Guarda los datos de cada ejercicio y un resultado corto, nunca el
procedimiento: se vuelve a obtener al cargar el ejercicio y resolverlo.
Ningún fallo del historial interrumpe la calculadora: se anota en el registro.
"""

import hashlib
import json
import logging
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from fractions import Fraction

from core.ui import preferencias

MAXIMO_POR_MODULO = 500
TAMANO_PAGINA = 30
_VERSION = 1
# El formato solo cambia cómo se muestra el resultado, no el ejercicio.
_CLAVES_FUERA_DE_HUELLA = {"formato"}
_NUMERO = re.compile(r"[+-]?(\d{1,40}(\.\d{0,40})?|\.\d{1,40})(/\d{1,40})?")

_registro = logging.getLogger("heyalgb.historial")
_activo = False


def activar(valor=True):
    """``main`` lo activa; las pruebas y las vistas sueltas no escriben nada."""
    global _activo
    _activo = valor


def guardado_habilitado():
    return _activo and preferencias.cargar()["historial_habilitado"]


def ruta_base():
    return preferencias.carpeta_configuracion() / "historial.db"


# ---------------------------------------------------------------- huella

def _normalizar(valor):
    if isinstance(valor, dict):
        return {
            clave: _normalizar(contenido)
            for clave, contenido in valor.items()
            if clave not in _CLAVES_FUERA_DE_HUELLA
        }
    if isinstance(valor, (list, tuple)):
        return [_normalizar(elemento) for elemento in valor]
    if not isinstance(valor, str):
        return valor
    texto = "".join(valor.replace("−", "-").split())
    # 0.5, 1/2 y 2/4 son el mismo dato; las funciones se comparan como texto.
    if _NUMERO.fullmatch(texto):
        try:
            numerador, _, denominador = texto.partition("/")
            return str(Fraction(numerador) / Fraction(denominador or 1))
        except ZeroDivisionError:
            pass
    return texto


def calcular_huella(modulo, datos):
    texto = json.dumps(
        [modulo, _normalizar(datos)], ensure_ascii=False, sort_keys=True
    )
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ base

def _conectar():
    ruta = ruta_base()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = sqlite3.connect(ruta, timeout=1)
    try:
        conexion.row_factory = sqlite3.Row
        version = conexion.execute("PRAGMA user_version").fetchone()[0]
        if version > _VERSION:
            raise sqlite3.OperationalError(
                "el historial fue creado por una versión más nueva de HeyAlgb"
            )
        if version < _VERSION:
            conexion.executescript(
                f"""
                CREATE TABLE IF NOT EXISTS ejercicios (
                    id        INTEGER PRIMARY KEY,
                    fecha     TEXT NOT NULL,
                    modulo    TEXT NOT NULL,
                    tipo      TEXT NOT NULL,
                    datos     TEXT NOT NULL,
                    resultado TEXT NOT NULL,
                    huella    TEXT NOT NULL UNIQUE
                );
                CREATE INDEX IF NOT EXISTS ejercicios_modulo_fecha
                    ON ejercicios (modulo, fecha);
                PRAGMA user_version = {_VERSION};
                """
            )
        return conexion
    except BaseException:
        conexion.close()
        raise


def _ejecutar(accion, si_falla):
    """Ejecuta ``accion(conexion)`` en una transacción, sin propagar fallos."""
    for intento in range(2):
        try:
            with closing(_conectar()) as conexion, conexion:
                return accion(conexion)
        except (sqlite3.OperationalError, sqlite3.IntegrityError, OSError) as error:
            _registro.warning("Historial no disponible en %s (%s).", ruta_base(), error)
            return si_falla
        except sqlite3.DatabaseError as error:
            # Archivo dañado: se aparta (no se borra) y se empieza uno nuevo.
            _registro.warning("Historial dañado en %s (%s).", ruta_base(), error)
            if intento or not _apartar_danado():
                return si_falla
    return si_falla


def _apartar_danado():
    ruta = ruta_base()
    destino = ruta.with_name(f"historial-danado-{datetime.now():%Y%m%d-%H%M%S}.db")
    try:
        ruta.replace(destino)
        return True
    except OSError as error:
        _registro.warning("No se pudo apartar el historial dañado (%s).", error)
        return False


def guardar(modulo, tipo, datos, resultado):
    """Guarda el ejercicio; si ya existe, actualiza su fecha y lo deja primero.

    El nombre (``tipo``) se conserva: así un ejercicio ingresado como
    «Ej. 12 · …» no pierde su número al volver a resolverlo.
    """
    fila = (
        datetime.now().isoformat(timespec="microseconds"),
        modulo,
        tipo,
        json.dumps(datos, ensure_ascii=False),
        resultado,
        calcular_huella(modulo, datos),
    )

    def accion(conexion):
        conexion.execute(
            """
            INSERT INTO ejercicios (fecha, modulo, tipo, datos, resultado, huella)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (huella) DO UPDATE SET
                fecha = excluded.fecha,
                datos = excluded.datos, resultado = excluded.resultado
            """,
            fila,
        )
        conexion.execute(
            """
            DELETE FROM ejercicios WHERE modulo = ? AND id NOT IN (
                SELECT id FROM ejercicios WHERE modulo = ?
                ORDER BY fecha DESC, id DESC LIMIT ?
            )
            """,
            (modulo, modulo, MAXIMO_POR_MODULO),
        )
        return True

    return _ejecutar(accion, False)


def listar(modulo=None, limite=TAMANO_PAGINA):
    """Los más recientes primero. ``modulo=None`` incluye todos."""

    def accion(conexion):
        ejercicios = []
        for fila in conexion.execute(
            "SELECT id, fecha, modulo, tipo, datos, resultado FROM ejercicios "
            "WHERE ? IS NULL OR modulo = ? ORDER BY fecha DESC, id DESC LIMIT ?",
            (modulo, modulo, limite),
        ):
            try:
                ejercicio = dict(fila)
                ejercicio["datos"] = json.loads(ejercicio["datos"])
                ejercicio["fecha"] = datetime.fromisoformat(ejercicio["fecha"])
            except (TypeError, ValueError):
                _registro.warning("Registro %s ilegible; se omite.", fila["id"])
                continue
            ejercicios.append(ejercicio)
        return ejercicios

    return _ejecutar(accion, [])


def contar(modulo=None):
    return _ejecutar(
        lambda conexion: conexion.execute(
            "SELECT COUNT(*) FROM ejercicios WHERE ? IS NULL OR modulo = ?",
            (modulo, modulo),
        ).fetchone()[0],
        0,
    )


def existe(modulo, datos):
    return _ejecutar(
        lambda conexion: conexion.execute(
            "SELECT 1 FROM ejercicios WHERE huella = ?",
            (calcular_huella(modulo, datos),),
        ).fetchone()
        is not None,
        False,
    )


def borrar(identificador):
    return _ejecutar(
        lambda conexion: conexion.execute(
            "DELETE FROM ejercicios WHERE id = ?", (identificador,)
        ).rowcount
        > 0,
        False,
    )


def borrar_todo(modulo=None):
    def accion(conexion):
        conexion.execute(
            "DELETE FROM ejercicios WHERE ? IS NULL OR modulo = ?", (modulo, modulo)
        )
        return True

    return _ejecutar(accion, False)
