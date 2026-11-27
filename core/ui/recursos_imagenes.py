"""Resolución y preparación de imágenes locales para la interfaz."""

import logging
from pathlib import Path
import sys

from PIL import Image

from core.ui.ctk_compat import ctk


_registro = logging.getLogger("heyalgb.ui.imagenes")

ICONOS_MODULO = {
    "matriz": "MatrIndvICON.png",
    "vector": "EcVectorialesCON.png",
    "matricial": "EcMatriciaIesCON.png",
    "sistemas": "EcLinealICON.png",
    "limites": "LimitesICON.png",
    "numerica": "SisNumICON.png",
    "determinantes": "DeterminantesICON.png",
    "metodos": "metNumericosICON.png",
}

ICONOS_AYUDA = {
    "general": "HeyAlgbICON.png",
    "matriz": ICONOS_MODULO["matriz"],
    "vector": ICONOS_MODULO["vector"],
    "matricial": ICONOS_MODULO["matricial"],
    "intercambio": ICONOS_MODULO["matricial"],
    "flujo_red": ICONOS_MODULO["matricial"],
    "particiones": ICONOS_MODULO["matricial"],
    "sistemas": ICONOS_MODULO["sistemas"],
    "limites": ICONOS_MODULO["limites"],
    "numerica": ICONOS_MODULO["numerica"],
    "determinantes": ICONOS_MODULO["determinantes"],
    "biseccion": ICONOS_MODULO["metodos"],
    "regla_falsa": ICONOS_MODULO["metodos"],
    "abiertos": ICONOS_MODULO["metodos"],
    "errores": "HeyAlgbICON.png",
}

CAPTURAS_FICHA = {
    "matriz": {
        "datos": ("TutoMatrices2.png", (0, 0, 964, 46)),
        "ejemplo": ("TutoMatrices3.png", None),
    },
    "numerica": {
        "datos": ("TutoNumericos2.png", None),
        "ejemplo": ("TutoNumericos3.png", (0, 0, 340, 210)),
    },
    "metodos": {
        "datos": ("TutoIcon2.png", (0, 235, 1058, 353)),
        "ejemplo": ("TutoIcon2.png", (0, 235, 1058, 313)),
    },
}


def ruta_recurso_imagen(nombre):
    """Busca primero dentro del paquete y luego en el árbol del proyecto."""
    base_paquete = getattr(sys, "_MEIPASS", None)
    if base_paquete:
        candidato = Path(base_paquete) / "core" / "assets" / nombre
        if candidato.is_file():
            return candidato
    return Path(__file__).resolve().parents[1] / "assets" / nombre


def nombre_variante_oscura(nombre):
    ruta = Path(nombre)
    return f"{ruta.stem}_dark{ruta.suffix}"


def cargar_imagen_ctk(
    nombre,
    tamano_maximo,
    *,
    variante_oscura=None,
    recorte=None,
):
    """Carga una imagen proporcional; una variante o captura ausente no bloquea la UI."""
    ruta_clara = ruta_recurso_imagen(nombre)
    ruta_oscura = ruta_recurso_imagen(variante_oscura) if variante_oscura else None
    imagen_clara = _abrir_imagen(ruta_clara, recorte)
    imagen_oscura = _abrir_imagen(ruta_oscura, recorte) if ruta_oscura else None

    if imagen_clara is None and imagen_oscura is None:
        _registro.warning("No se encontró el recurso de imagen %s.", nombre)
        return None
    if imagen_clara is None:
        imagen_clara = imagen_oscura.copy()
    if imagen_oscura is None:
        imagen_oscura = imagen_clara.copy()

    ancho, alto = tamano_maximo
    if ancho <= 0 or alto <= 0:
        raise ValueError("El tamaño máximo de imagen debe ser positivo.")
    imagen_clara.thumbnail((ancho, alto), Image.Resampling.LANCZOS)
    imagen_oscura.thumbnail((ancho, alto), Image.Resampling.LANCZOS)
    return ctk.CTkImage(
        light_image=imagen_clara,
        dark_image=imagen_oscura,
        size=imagen_clara.size,
    )


def _abrir_imagen(ruta, recorte):
    if ruta is None or not ruta.is_file():
        return None
    try:
        with Image.open(ruta) as original:
            imagen = original.convert("RGBA")
            if recorte is not None:
                izquierda, arriba, derecha, abajo = recorte
                if (
                    izquierda < 0
                    or arriba < 0
                    or derecha > imagen.width
                    or abajo > imagen.height
                    or derecha <= izquierda
                    or abajo <= arriba
                ):
                    raise ValueError(f"El recorte no cabe dentro de {ruta}.")
                imagen = imagen.crop(recorte)
            return imagen
    except OSError as error:
        _registro.warning("No se pudo leer la imagen %s (%s).", ruta, error)
        return None
