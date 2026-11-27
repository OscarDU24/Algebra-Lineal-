import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from core.ui import recursos_imagenes


class RecursosImagenesTests(unittest.TestCase):
    def test_prefiere_recursos_del_paquete(self):
        with tempfile.TemporaryDirectory() as temporal:
            empaquetado = Path(temporal) / "core" / "assets"
            empaquetado.mkdir(parents=True)
            recurso = empaquetado / "demo.png"
            Image.new("RGBA", (12, 8), (20, 30, 40, 255)).save(recurso)

            with mock.patch.object(
                recursos_imagenes.sys, "_MEIPASS", temporal, create=True
            ):
                self.assertEqual(
                    recursos_imagenes.ruta_recurso_imagen("demo.png"), recurso
                )

    def test_carga_capturas_con_crop_proporcional_y_fallback_si_falta(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "captura.png"
            Image.new("RGBA", (400, 200), (25, 30, 35, 255)).save(ruta)

            def resolver(nombre):
                if nombre == "captura.png":
                    return ruta
                return Path(temporal) / nombre

            with mock.patch.object(
                recursos_imagenes, "ruta_recurso_imagen", side_effect=resolver
            ):
                imagen = recursos_imagenes.cargar_imagen_ctk(
                    "captura.png", (100, 100), recorte=(0, 0, 200, 100)
                )
                faltante = recursos_imagenes.cargar_imagen_ctk(
                    "no-existe.png", (100, 100)
                )

            self.assertEqual(imagen.cget("size"), (100, 50))
            self.assertIsNone(faltante)

    def test_variantes_de_iconos_conservan_rojo_y_transparencia(self):
        origen = recursos_imagenes.ruta_recurso_imagen("SisNumICON.png")
        oscuro = recursos_imagenes.ruta_recurso_imagen("SisNumICON_dark.png")
        with Image.open(origen) as original:
            original = original.convert("RGBA")
        with Image.open(oscuro) as variante:
            variante = variante.convert("RGBA")

        self.assertEqual(original.size, variante.size)
        self.assertEqual(original.getchannel("A").tobytes(), variante.getchannel("A").tobytes())
        rojo = next(
            (x, y)
            for y in range(original.height)
            for x in range(original.width)
            if (
                (pixel := original.getpixel((x, y)))[3] > 0
                and pixel[0] > 30
                and pixel[0] * 100 > pixel[1] * 135
                and pixel[0] * 100 > pixel[2] * 135
            )
        )
        negro = next(
            (x, y)
            for y in range(original.height)
            for x in range(original.width)
            if original.getpixel((x, y)) == (0, 0, 0, 255)
        )
        self.assertEqual(original.getpixel(rojo), variante.getpixel(rojo))
        r, g, b, alpha = original.getpixel(negro)
        self.assertEqual(variante.getpixel(negro), (255, 255, 255, alpha))


if __name__ == "__main__":
    unittest.main()
