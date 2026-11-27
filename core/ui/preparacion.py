"""Progreso persistente de la preparación inicial de HeyAlgb."""

import json
import logging
import tempfile
from pathlib import Path

from core.ui import preferencias


VERSION_FORMATO = 1
MODULOS_REQUERIDOS = ("matriz", "numerica", "metodos")
_REGISTRO = logging.getLogger("heyalgb.preparacion")


def ruta_progreso():
    return preferencias.carpeta_configuracion() / "preparacion.json"


def _predeterminado():
    return {
        "version": VERSION_FORMATO,
        "progreso": {"modulos_completados": []},
        "preferencia": {
            "mostrar_centro_al_iniciar": preferencias.cargar()[
                "mostrar_bienvenida"
            ]
        },
    }


def cargar():
    """Carga el progreso sin convertir errores de archivo en finalizaciones."""
    ruta = ruta_progreso()
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return _predeterminado()
    except (OSError, ValueError) as error:
        _REGISTRO.warning(
            "Progreso de preparación ilegible en %s; se inicia sin módulos "
            "completados (%s).",
            ruta,
            error,
        )
        return _predeterminado()

    if not isinstance(datos, dict):
        _REGISTRO.warning(
            "Progreso de preparación con formato inesperado en %s; se inicia "
            "sin módulos completados.",
            ruta,
        )
        return _predeterminado()

    progreso = datos.get("progreso")
    completados = (
        progreso.get("modulos_completados")
        if isinstance(progreso, dict)
        else None
    )
    if isinstance(completados, list):
        modulos = list(dict.fromkeys(
            modulo
            for modulo in completados
            if isinstance(modulo, str) and modulo in MODULOS_REQUERIDOS
        ))
    else:
        _REGISTRO.warning(
            "La lista de módulos completados está dañada en %s; se recupera "
            "con progreso vacío.",
            ruta,
        )
        modulos = []

    preferencia = datos.get("preferencia")
    mostrar = (
        preferencia.get("mostrar_centro_al_iniciar")
        if isinstance(preferencia, dict)
        else True
    )
    if type(mostrar) is not bool:
        _REGISTRO.warning(
            "La preferencia de inicio está dañada en %s; se usa el valor "
            "predeterminado.",
            ruta,
        )
        mostrar = True

    return {
        "version": VERSION_FORMATO,
        "progreso": {"modulos_completados": modulos},
        "preferencia": {"mostrar_centro_al_iniciar": mostrar},
    }


def guardar_preferencia(mostrar):
    if type(mostrar) is not bool:
        raise TypeError("La preferencia de inicio debe ser booleana.")
    estado = cargar()
    estado["preferencia"]["mostrar_centro_al_iniciar"] = mostrar
    return _guardar(estado)


def registrar_modulo_completado(modulo):
    if modulo not in MODULOS_REQUERIDOS:
        raise ValueError(f"Módulo de preparación desconocido: {modulo}")
    estado = cargar()
    completados = estado["progreso"]["modulos_completados"]
    if modulo in completados:
        return True
    completados.append(modulo)
    return _guardar(estado)


def cantidad_completada():
    return len(cargar()["progreso"]["modulos_completados"])


def requiere_preparacion():
    return cantidad_completada() < len(MODULOS_REQUERIDOS)


def mostrar_centro_al_iniciar():
    return cargar()["preferencia"]["mostrar_centro_al_iniciar"]


def _guardar(estado):
    ruta = ruta_progreso()
    temporal = None
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=ruta.parent,
            prefix="preparacion-",
            suffix=".tmp",
            delete=False,
        ) as archivo:
            temporal = archivo.name
            json.dump(estado, archivo, ensure_ascii=False, indent=2)
            archivo.flush()
        Path(temporal).replace(ruta)
        return True
    except OSError as error:
        _REGISTRO.warning(
            "No se pudo guardar el progreso de preparación en %s (%s).",
            ruta,
            error,
        )
        return False
    finally:
        if temporal is not None:
            ruta_temporal = Path(temporal)
            if ruta_temporal.exists():
                try:
                    ruta_temporal.unlink()
                except OSError as error:
                    _REGISTRO.warning(
                        "No se pudo retirar el temporal %s (%s).",
                        ruta_temporal,
                        error,
                    )
