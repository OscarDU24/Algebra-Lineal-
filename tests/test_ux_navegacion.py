"""Pruebas de la etapa final de UX: preferencias, navegación, ayuda, bienvenida,
ejemplos y copia de resultados. Las que necesitan Tk crean ventanas fuera de la
pantalla y se omiten si no hay escritorio disponible."""

import json
import os
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

from core.ui import preferencias


class _ConfigTemporal(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self._env = mock.patch.dict(os.environ, {"HEYALGB_CONFIG_DIR": self._dir.name})
        self._env.start()

    def tearDown(self):
        self._env.stop()
        self._dir.cleanup()


class PreferenciasTests(_ConfigTemporal):
    def test_sin_archivo_usa_predeterminadas(self):
        self.assertEqual(preferencias.cargar(), preferencias.PREDETERMINADAS)

    def test_guardar_y_recuperar(self):
        self.assertTrue(preferencias.guardar(mostrar_bienvenida=False, efectos_habilitados=False))
        datos = preferencias.cargar()
        self.assertFalse(datos["mostrar_bienvenida"])
        self.assertFalse(datos["efectos_habilitados"])
        self.assertTrue(datos["musica_habilitada"])

    def test_ultimo_modulo_utilizado_se_guarda_y_recupera(self):
        self.assertTrue(
            preferencias.guardar(ultimo_modulo_utilizado="Métodos Numéricos")
        )
        self.assertEqual(
            preferencias.cargar()["ultimo_modulo_utilizado"], "Métodos Numéricos"
        )

    def test_volumenes_por_defecto_y_validacion_de_rango(self):
        valores = preferencias.cargar()
        self.assertEqual(valores["volumen_musica"], 50)
        self.assertEqual(valores["volumen_efectos"], 45)
        with self.assertLogs("heyalgb.preferencias", level="WARNING"):
            preferencias.guardar(volumen_musica=101, volumen_efectos=-1)
        valores = preferencias.cargar()
        self.assertEqual(valores["volumen_musica"], 50)
        self.assertEqual(valores["volumen_efectos"], 45)

    def test_archivo_danado_o_con_tipos_incorrectos(self):
        ruta = preferencias.ruta_preferencias()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("{esto no es json", encoding="utf-8")
        with self.assertLogs("heyalgb.preferencias", level="WARNING"):
            self.assertEqual(preferencias.cargar(), preferencias.PREDETERMINADAS)
        ruta.write_text(json.dumps({"mostrar_bienvenida": "no", "otra": 1}), encoding="utf-8")
        self.assertTrue(preferencias.cargar()["mostrar_bienvenida"])
        ruta.write_text("[1, 2]", encoding="utf-8")
        with self.assertLogs("heyalgb.preferencias", level="WARNING"):
            self.assertEqual(preferencias.cargar(), preferencias.PREDETERMINADAS)
        # Guardar sobre un archivo dañado lo repara.
        self.assertTrue(preferencias.guardar(musica_habilitada=False))
        self.assertFalse(preferencias.cargar()["musica_habilitada"])

    def test_la_carpeta_no_esta_dentro_del_repositorio(self):
        with mock.patch.dict(os.environ, {"HEYALGB_CONFIG_DIR": ""}):
            carpeta = preferencias.carpeta_configuracion().resolve()
        repositorio = Path(__file__).resolve().parents[1]
        self.assertNotIn(repositorio, [carpeta, *carpeta.parents])


class AjusteVentanaTests(unittest.TestCase):
    def test_ajuste_reduce_geometria_y_minimo_en_pantalla_baja_con_dpi(self):
        from core.ui.navegacion import ajustar_a_contenido

        class VentanaFalsa:
            geometria = None
            minimo = (850, 650)
            _min_width = 850
            _min_height = 650

            def winfo_exists(self):
                return True

            def winfo_ismapped(self):
                return True

            def update_idletasks(self):
                pass

            def winfo_width(self):
                return 1375

            def winfo_height(self):
                return 975

            def winfo_reqwidth(self):
                return 1375

            def winfo_reqheight(self):
                return 975

            def winfo_screenwidth(self):
                return 1366

            def winfo_screenheight(self):
                return 768

            def minsize(self, ancho=None, alto=None):
                if ancho is not None and alto is not None:
                    self.minimo = (ancho, alto)
                    self._min_width = ancho
                    self._min_height = alto
                return self.minimo

            def geometry(self, valor):
                self.geometria = valor

        ventana = VentanaFalsa()
        with mock.patch(
            "customtkinter.windows.widgets.scaling.ScalingTracker.get_window_scaling",
            return_value=1.25,
        ):
            ajustar_a_contenido(ventana)

        self.assertEqual(ventana.geometria, "1061x550")
        self.assertEqual(ventana.minimo, (850, 550))


class PreparacionTests(_ConfigTemporal):
    def test_solo_cuenta_modulos_distintos_y_persiste_al_recargar(self):
        from core.ui import preparacion

        self.assertTrue(preparacion.requiere_preparacion())
        self.assertTrue(preparacion.registrar_modulo_completado("matriz"))
        self.assertTrue(preparacion.registrar_modulo_completado("matriz"))
        self.assertEqual(preparacion.cantidad_completada(), 1)
        self.assertTrue(preparacion.registrar_modulo_completado("numerica"))
        self.assertTrue(preparacion.requiere_preparacion())
        self.assertTrue(preparacion.registrar_modulo_completado("metodos"))
        self.assertFalse(preparacion.requiere_preparacion())
        estado = preparacion.cargar()
        self.assertEqual(
            estado["progreso"]["modulos_completados"],
            ["matriz", "numerica", "metodos"],
        )
        self.assertTrue(estado["preferencia"]["mostrar_centro_al_iniciar"])

    def test_preferencia_de_inicio_es_independiente_del_progreso(self):
        from core.ui import preparacion

        self.assertTrue(preparacion.registrar_modulo_completado("matriz"))
        self.assertTrue(preparacion.guardar_preferencia(False))
        estado = preparacion.cargar()
        self.assertEqual(
            estado["progreso"]["modulos_completados"], ["matriz"]
        )
        self.assertFalse(estado["preferencia"]["mostrar_centro_al_iniciar"])
        self.assertTrue(preparacion.requiere_preparacion())
        datos = json.loads(preparacion.ruta_progreso().read_text(encoding="utf-8"))
        self.assertIn("progreso", datos)
        self.assertIn("preferencia", datos)

    def test_preferencia_de_inicio_existente_se_migra_sin_progreso_falso(self):
        from core.ui import preparacion

        self.assertTrue(preferencias.guardar(mostrar_bienvenida=False))
        estado = preparacion.cargar()
        self.assertEqual(estado["progreso"]["modulos_completados"], [])
        self.assertFalse(estado["preferencia"]["mostrar_centro_al_iniciar"])
        self.assertTrue(preparacion.requiere_preparacion())

    def test_configuracion_danada_se_recupera_sin_registrar_finalizaciones(self):
        from core.ui import preparacion

        ruta = preparacion.ruta_progreso()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("{configuración dañada", encoding="utf-8")
        with self.assertLogs("heyalgb.preparacion", level="WARNING"):
            estado = preparacion.cargar()
        self.assertEqual(estado["progreso"]["modulos_completados"], [])
        self.assertTrue(estado["preferencia"]["mostrar_centro_al_iniciar"])
        self.assertTrue(preparacion.requiere_preparacion())
        self.assertTrue(preparacion.registrar_modulo_completado("matriz"))
        self.assertEqual(preparacion.cantidad_completada(), 1)
        self.assertTrue(preparacion.requiere_preparacion())

    def test_cambiar_version_no_reinicia_progreso_existente(self):
        from core.ui import preparacion

        ruta = preparacion.ruta_progreso()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(
            json.dumps(
                {
                    "version": 999,
                    "progreso": {
                        "modulos_completados": ["matriz", "numerica"]
                    },
                    "preferencia": {
                        "mostrar_centro_al_iniciar": False
                    },
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(preparacion.cantidad_completada(), 2)
        self.assertTrue(preparacion.requiere_preparacion())
        self.assertFalse(preparacion.mostrar_centro_al_iniciar())
        self.assertTrue(preparacion.registrar_modulo_completado("metodos"))
        self.assertFalse(preparacion.requiere_preparacion())


class AyudaContenidoTests(unittest.TestCase):
    def test_todas_las_herramientas_tienen_ayuda_completa(self):
        from core.ui.ayuda import CONTENIDO, texto_ayuda

        claves = {
            "general", "matriz", "vector", "matricial", "intercambio", "flujo_red",
            "particiones", "sistemas", "limites", "numerica", "determinantes",
            "operaciones_matrices", "biseccion", "regla_falsa", "abiertos", "errores",
        }
        self.assertEqual(set(CONTENIDO), claves)
        for clave in claves:
            texto = texto_ayuda(clave)
            for seccion in ("PARA QUÉ SIRVE", "FORMATOS ADMITIDOS", "EJEMPLO VÁLIDO",
                            "RESTRICCIONES", "CÓMO LEER LA SALIDA", "ATAJOS DE TECLADO"):
                self.assertIn(seccion, texto, (clave, seccion))

    def test_ejemplos_de_la_ayuda_coinciden_con_el_codigo(self):
        from fractions import Fraction as F

        from core.determinantes import operaciones_determinantes as det
        from core.lineal.solucion import enrutar_resolucion_matricial
        from core.sistemas_numericos import operaciones_numericas as num

        resultado = enrutar_resolucion_matricial(
            [[F(2), F(1), F(-1)], [F(-3), F(-1), F(2)], [F(-2), F(1), F(2)]],
            vector_b=[F(8), F(-11), F(-3)],
        )
        self.assertEqual(resultado["solucion"], [2, 3, -1])
        self.assertEqual(
            det.determinante_lu_valor([[F(2), F(-1), F(0)], [F(1), F(3), F(2)], [F(0), F(1), F(4)]]),
            24,
        )
        self.assertEqual(
            num.convertir_decimal_a_base(num.parsear_decimal("45.75"), 2, "Binario")[0],
            "101101.11",
        )


class _ConTk(_ConfigTemporal):
    def setUp(self):
        super().setUp()
        from core.ui import preparacion

        for modulo in preparacion.MODULOS_REQUERIDOS:
            preparacion.registrar_modulo_completado(modulo)
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk no disponible: {error}")
        self.root.geometry("300x200+-4000+-4000")
        self.root.update()

    def tearDown(self):
        try:
            # CustomTkinter programa tareas internas (barra de título, scrollbars)
            # unos cientos de ms después de crear ventanas; se dejan terminar para
            # que no se ejecuten sobre el intérprete de la siguiente prueba.
            self.root.after(400, self.root.quit)
            self.root.mainloop()
            self.root.destroy()
        finally:
            super().tearDown()


class NavegacionTests(_ConTk):
    def _abrir_limites(self):
        from core.ui.vista_limites import VistaLimites

        self.root.withdraw()
        vista = VistaLimites(self.root)
        vista.geometry("+-4000+-4000")
        self.root.update()
        return vista

    def _escribir(self, vista, entrada, texto):
        entrada._entry.focus_force()
        self.root.update()
        entrada.delete(0, "end")
        for caracter in texto:
            entrada._entry.event_generate("<KeyPress>", keysym=caracter, when="now")
        entrada.insert(0, texto)
        self.root.update()

    def test_volver_sin_cambios_no_pregunta_y_restaura_el_padre(self):
        vista = self._abrir_limites()
        with mock.patch("core.ui.navegacion.messagebox.askyesno") as pregunta:
            vista.volver()
        pregunta.assert_not_called()
        self.assertFalse(vista.winfo_exists())
        self.assertEqual(self.root.state(), "normal")

    def test_volver_con_datos_pide_confirmacion(self):
        vista = self._abrir_limites()
        self._escribir(vista, vista.entry_fx, "x")
        self.assertTrue(vista._guardia_cambios.modificada)
        with mock.patch("core.ui.navegacion.messagebox.askyesno", return_value=False) as pregunta:
            vista.volver()
        pregunta.assert_called_once()
        self.assertTrue(vista.winfo_exists())  # el usuario canceló: no se pierde nada
        with mock.patch("core.ui.navegacion.messagebox.askyesno", return_value=True):
            vista.volver()
        self.assertFalse(vista.winfo_exists())

    def test_tab_y_navegacion_no_cuentan_como_cambio(self):
        vista = self._abrir_limites()
        vista.entry_fx._entry.focus_force()
        self.root.update()
        for tecla in ("Tab", "Left", "Right", "Home"):
            vista.entry_fx._entry.event_generate("<KeyPress>", keysym=tecla, when="now")
        self.assertFalse(vista._guardia_cambios.modificada)
        vista.volver()

    def test_ayuda_es_unica_y_se_cierra_al_volver(self):
        from core.ui.ayuda import mostrar_ayuda

        vista = self._abrir_limites()
        primera = mostrar_ayuda(vista, "limites")
        self.assertEqual(primera._titulo_ayuda.cget("text"), "Evaluación de Límites")
        self.assertTrue(primera._imagenes)
        segunda = mostrar_ayuda(vista, "limites")
        self.assertIs(primera, segunda)
        self.assertIn("EJEMPLO VÁLIDO", primera._texto.get("1.0", "end"))
        mostrar_ayuda(vista, "matriz")
        self.assertEqual(
            primera._titulo_ayuda.cget("text"), "Operaciones Básicas de Matrices"
        )
        vista.volver()
        self.assertFalse(primera.winfo_exists())

    def test_cargar_ejemplo_no_calcula_y_confirma_reemplazo(self):
        vista = self._abrir_limites()
        # Valores iniciales de la vista: se reemplazan sin preguntar.
        with mock.patch("core.ui.navegacion.messagebox.askyesno") as pregunta:
            self.assertTrue(vista.cargar_ejemplo())
        pregunta.assert_not_called()
        self.assertEqual(vista.entry_fx.get(), "sin(x)/x")
        self.assertNotIn("RESULTADO", vista.texto_resultado.get("1.0", "end"))
        # Datos propios distintos: se pregunta y se respeta un «No».
        vista.entry_fx.delete(0, "end")
        vista.entry_fx.insert(0, "x^2")
        with mock.patch("core.ui.navegacion.messagebox.askyesno", return_value=False):
            self.assertFalse(vista.cargar_ejemplo())
        self.assertEqual(vista.entry_fx.get(), "x^2")
        vista._guardia_cambios.modificada = False
        vista.volver()

    def test_campo_vacio_recibe_foco_y_marca(self):
        vista = self._abrir_limites()
        vista.entry_fx.delete(0, "end")
        vista.ejecutar_calculo()
        self.root.update()
        self.assertTrue(getattr(vista.entry_fx, "_heyalgb_en_error", False))
        self.assertIn("⚠", vista.texto_resultado.get("1.0", "end"))
        vista.volver()


class MetodosNumericosPresentationTests(_ConTk):
    def test_selector_carga_ejemplos_del_banco_y_metodo_sugerido(self):
        from core.ui.vista_metodos_numericos import VistaMetodosNumericos

        self.root.withdraw()
        vista = VistaMetodosNumericos(self.root)
        vista.geometry("+-4000+-4000")
        self.root.update()

        selector = vista._selector_ejemplo
        self.assertEqual(selector.get(), "Cargar ejemplo...")
        self.assertEqual(tuple(selector.cget("values")), tuple(vista.EJEMPLOS))
        self.assertEqual(len(vista.EJEMPLOS), 24)

        selector.set("Ej. 2b (raíz mayor)")
        with mock.patch(
            "core.ui.vista_metodos_numericos.confirmar_reemplazo",
            return_value=True,
        ):
            selector._command("Ej. 2b (raíz mayor)")
        panel_biseccion = vista._paneles["Método de Bisección"]
        self.assertEqual(vista._operacion_activa, "Método de Bisección")
        self.assertEqual(panel_biseccion.funcion_var.get(), "exp(x) - 3*x**2")
        self.assertEqual(panel_biseccion.entradas["a"].get(), "3")
        self.assertEqual(panel_biseccion.entradas["b"].get(), "4")
        self.assertEqual(panel_biseccion.entradas["tolerancia"].get(), "1e-6")

        selector.set("Ej. 3")
        selector._command("Ej. 3")
        panel_abiertos = vista._paneles["Métodos Abiertos"]
        self.assertEqual(vista._operacion_activa, "Métodos Abiertos")
        self.assertEqual(panel_abiertos.metodo_var.get(), "newton")
        self.assertEqual(panel_abiertos.funcion_var.get(), "cos(x) - x*exp(x)")
        self.assertEqual(panel_abiertos.entradas["x0"].get(), "0.5")
        self.assertEqual(panel_abiertos.entradas["tolerancia"].get(), "1e-6")

        vista._guardia_cambios.modificada = False
        selector.set("Ej. 1")
        with mock.patch(
            "core.ui.vista_metodos_numericos.confirmar_reemplazo",
            return_value=False,
        ):
            selector._command("Ej. 1")
        self.assertEqual(selector.get(), "Cargar ejemplo...")
        self.assertFalse(vista._guardia_cambios.modificada)

    def test_ejemplos_40_a_49_cargan_operacion_metodo_y_datos(self):
        from core.ui.vista_metodos_numericos import VistaMetodosNumericos

        self.root.withdraw()
        vista = VistaMetodosNumericos(self.root)
        vista.geometry("+-4000+-4000")
        self.root.update()

        for numero in range(40, 50):
            nombre = f"Ej. {numero}"
            with mock.patch(
                "core.ui.vista_metodos_numericos.confirmar_reemplazo",
                return_value=True,
            ):
                self.assertTrue(vista.seleccionar_ejemplo(nombre))
            ejemplo = vista.EJEMPLOS[nombre]
            self.assertEqual(vista._operacion_activa, ejemplo["operacion"])
            panel = vista._paneles[ejemplo["operacion"]]
            self.assertEqual(panel.funcion_var.get(), ejemplo["funcion"])
            if "metodo" in ejemplo:
                self.assertEqual(panel.metodo_var.get(), ejemplo["metodo"])
            for clave, valor in ejemplo["datos"].items():
                self.assertEqual(panel.entradas[clave].get(), valor)

        vista._guardia_cambios.modificada = False
        vista.volver()

    def test_salida_biseccion_y_copia_academica(self):
        from core.ui.vista_biseccion import VistaBiseccion

        vista = VistaBiseccion(self.root)
        vista.pack(fill="both", expand=True)
        vista.funcion_var.set("x**2 - 2")
        for clave, valor in (("a", "1"), ("b", "2"), ("tolerancia", "1e-6")):
            vista.entradas[clave].delete(0, "end")
            vista.entradas[clave].insert(0, valor)

        vista.resolver()
        salida = vista.texto_salida.get("1.0", "end-1c")
        self.assertIn("Fórmula iterativa: x_r = (a + b) / 2", salida)
        self.assertIn("Ancho del intervalo b - a < tolerancia", salida)
        self.assertRegex(
            salida,
            r"\|f\(raíz\)\| \(residuo\): \d\.\d{10}e[-+]\d+",
        )

        vista.texto_salida.master.barra.copiar()
        reporte = self.root.clipboard_get()
        self.assertIn("Método seleccionado: Bisección", reporte)
        self.assertIn(
            "Justificación de elección e intervalo/valores iniciales: "
            "[Completar por el estudiante]",
            reporte,
        )
        self.assertIn("Tabla de iteraciones:", reporte)
        self.assertIn("Residuo |f(x)|:", reporte)

    def test_salida_regula_falsi_incluye_formula_criterio_y_residuo_preciso(self):
        from core.ui.vista_regla_falsa import VistaReglaFalsa

        vista = VistaReglaFalsa(self.root)
        vista.pack(fill="both", expand=True)
        vista.funcion_var.set("x - 1")
        for clave, valor in (
            ("a", "0"),
            ("b", "2"),
            ("tolerancia", "1e-6"),
            ("max_iteraciones", "100"),
        ):
            vista.entradas[clave].delete(0, "end")
            vista.entradas[clave].insert(0, valor)

        vista.resolver()
        salida = vista.texto_salida.get("1.0", "end-1c")
        self.assertIn("Fórmula iterativa: c = a - f(a)", salida)
        self.assertIn("Criterio de parada: Raíz exacta", salida)
        self.assertIn("|f(aproximación)| (residuo): 0.0000000000e+00", salida)
        self.assertIn("Método seleccionado: Regula Falsi", vista._reporte_academico)

    def test_salida_newton_y_secante_incluye_formula_criterio_y_residuo(self):
        from core.ui.vista_metodos_abiertos import VistaMetodosAbiertos

        vista = VistaMetodosAbiertos(self.root)
        vista.pack(fill="both", expand=True)
        vista.funcion_var.set("x**2 - 2")
        for clave, valor in (
            ("x0", "1.5"),
            ("tolerancia", "1e-6"),
            ("max_iteraciones", "50"),
        ):
            vista.entradas[clave].delete(0, "end")
            vista.entradas[clave].insert(0, valor)
        vista.resolver()
        salida_newton = vista.texto_salida.get("1.0", "end-1c")
        self.assertIn("Fórmula iterativa: x_(n+1) = x_n - f(x_n) / f'(x_n)", salida_newton)
        self.assertIn("Criterio de parada: Residuo", salida_newton)
        self.assertRegex(
            salida_newton,
            r"\|f\(x\)\| \(residuo final\): \d\.\d{10}e[-+]\d+",
        )

        vista.metodo_var.set("secante")
        vista._cambiar_metodo()
        for clave, valor in (
            ("x0", "1"),
            ("x1", "2"),
            ("tolerancia", "1e-6"),
            ("max_iteraciones", "50"),
        ):
            vista.entradas[clave].delete(0, "end")
            vista.entradas[clave].insert(0, valor)
        vista.resolver()
        salida_secante = vista.texto_salida.get("1.0", "end-1c")
        self.assertIn("Fórmula iterativa: x_(n+1) = x_n - f(x_n)", salida_secante)
        self.assertIn("Criterio de parada:", salida_secante)
        self.assertRegex(
            salida_secante,
            r"\|f\(x\)\| \(residuo final\): \d\.\d{10}e[-+]\d+",
        )

    def test_advertencia_de_muestreo_sigue_visible_sin_estado_dinamico(self):
        from core.ui.vista_grafica_biseccion import VistaGraficaBiseccion

        funcion = tk.StringVar(master=self.root, value="x")
        vista = VistaGraficaBiseccion(
            self.root,
            funcion,
            mostrar_estado_actualizacion=False,
        )
        self.root.update()

        self.assertIn("muestreo son aproximados", vista.nota_muestreo.cget("text"))
        self.assertIn("no garantiza detectar todas las raíces", vista.nota_muestreo.cget("text"))
        self.assertEqual(vista.estado.cget("text"), "")
        vista.al_cerrar()


class BancoLinealTests(_ConTk):
    def test_sistemas_50_a_54_se_cargan_y_exponen_solucion_general(self):
        from core.ui.vista_matriz import VistaMatriz

        self.root.withdraw()
        vista = VistaMatriz(self.root)
        vista.geometry("+-4000+-4000")
        for numero in range(50, 55):
            nombre = next(
                clave for clave in vista.EJEMPLOS
                if clave.startswith(f"Ej. {numero} ")
            )
            with mock.patch(
                "core.ui.vista_matriz.confirmar_reemplazo",
                return_value=True,
            ):
                self.assertTrue(vista.seleccionar_ejemplo(nombre))
            vista.accion_resolver()
            salida = vista.txt_resultados.get("1.0", "end")
            self.assertIn("Clasificación:", salida)
            if numero in {50, 52, 54}:
                self.assertIn("Representación paramétrica:", salida)
            if numero == 51:
                self.assertIn("Contradicción en la fila", salida)
        vista._guardia_cambios.modificada = False
        vista.volver()

    def test_matrices_55_a_59_cargan_y_calculan_sus_operaciones(self):
        from core.ui.vista_matricial import VistaMatricial

        self.root.withdraw()
        vista = VistaMatricial(self.root)
        vista.geometry("+-4000+-4000")
        for numero in range(55, 60):
            nombre = next(
                clave for clave in vista.EJEMPLOS
                if clave.startswith(f"Ej. {numero} ")
            )
            with mock.patch(
                "core.ui.vista_matricial.confirmar_reemplazo",
                return_value=True,
            ):
                self.assertTrue(vista.seleccionar_ejemplo(nombre))
            vista.calcular_operaciones_banco()
            salida = vista.texto_resultado.get("1.0", "end")
            for expresion, _ in vista.EJEMPLOS[nombre]["operaciones"]:
                self.assertIn(expresion, salida)
        vista.volver()

    def test_independencia_60_a_64_se_carga_y_clasifica(self):
        from core.ui.vista_vector import VistaVector

        self.root.withdraw()
        vista = VistaVector(self.root)
        vista.geometry("+-4000+-4000")
        for numero in range(60, 65):
            nombre = next(
                clave for clave in vista.EJEMPLOS
                if clave.startswith(f"Ej. {numero} ")
            )
            with mock.patch(
                "core.ui.vista_vector.confirmar_reemplazo",
                return_value=True,
            ):
                self.assertTrue(vista.seleccionar_ejemplo(nombre))
            vista.calcular_independencia_lineal()
            salida = vista.txt_resultados.get("1.0", "end")
            self.assertIn("dependiente", salida)
            self.assertIn("Procedimiento de Gauss-Jordan", salida)
            self.assertIn("Forma reducida", salida)
            if numero == 60:
                self.assertIn("Solución algebraica paramétrica", salida)
                self.assertIn("Verificación por componentes", salida)
        vista.volver()

    def test_particionadas_admite_combinacion_escalar_de_tres_matrices(self):
        from core.ui.particiones_gui import VistaParticiones

        self.root.withdraw()
        vista = VistaParticiones(self.root)
        vista.geometry("+-4000+-4000")
        vista.entrada_cantidad.delete(0, "end")
        vista.entrada_cantidad.insert(0, "3")
        vista.menu_operacion.set("Combinación lineal por bloques")
        vista.generar_datos()

        matrices = (
            [[1, 2], [3, 4]],
            [[5, 6], [7, 8]],
            [[2, 1], [0, -1]],
        )
        for nombre, matriz, coeficiente in zip("ABC", matrices, ("1/2", "-1", "2")):
            for fila_entradas, fila_valores in zip(
                vista.entradas[nombre], matriz
            ):
                for entrada, valor in zip(fila_entradas, fila_valores):
                    entrada.insert(0, str(valor))
            vista.controles[nombre]["coeficiente"].delete(0, "end")
            vista.controles[nombre]["coeficiente"].insert(0, coeficiente)

        vista.calcular()
        salida = vista.texto_resultado.get("1.0", "end")
        self.assertIn("MATRIZ 1/2·A - B + 2·C REENSAMBLADA", salida)
        self.assertIn("[ -1/2   -3 ]", salida)
        vista.entrada_cantidad.delete(0, "end")
        vista.entrada_cantidad.insert(0, "10")
        self.assertEqual(vista._cantidad_requerida(), 10)
        with self.assertRaisesRegex(ValueError, "entre 2 y 10"):
            vista.entrada_cantidad.delete(0, "end")
            vista.entrada_cantidad.insert(0, "1")
            vista._cantidad_requerida()
        with self.assertRaisesRegex(ValueError, "entre 2 y 10"):
            vista.entrada_cantidad.delete(0, "end")
            vista.entrada_cantidad.insert(0, "11")
            vista._cantidad_requerida()
        vista.al_cerrar()

    def test_particionadas_encadena_el_producto_de_tres_matrices(self):
        from core.ui.particiones_gui import VistaParticiones

        self.root.withdraw()
        vista = VistaParticiones(self.root)
        vista.geometry("+-4000+-4000")
        vista.entrada_cantidad.delete(0, "end")
        vista.entrada_cantidad.insert(0, "3")
        vista.menu_operacion.set("Multiplicación por bloques")
        vista.generar_datos()

        matrices = (
            [[1, 0], [0, 1]],
            [[2, 0], [0, 2]],
            [[3, 0], [0, 3]],
        )
        for nombre, matriz in zip("ABC", matrices):
            for fila_entradas, fila_valores in zip(
                vista.entradas[nombre], matriz
            ):
                for entrada, valor in zip(fila_entradas, fila_valores):
                    entrada.insert(0, str(valor))

        vista.calcular()
        salida = vista.texto_resultado.get("1.0", "end")
        self.assertIn("MATRIZ A × B × C REENSAMBLADA", salida)
        self.assertIn("[ 6   0 ]", salida)
        vista.al_cerrar()


class SmallScreenLayoutTests(_ConTk):
    def test_operaciones_basicas_suma_resta_y_combinacion_lineal(self):
        from core.ui.vista_operaciones_matrices import VistaOperacionesMatrices

        vista = VistaOperacionesMatrices(self.root)
        vista.geometry("+-4000+-4000")

        matrices = (
            ((1, -2, 3), (0, 4, 5)),
            ((3, 1, -1), (2, -2, 4)),
        )
        for entradas, valores in zip(vista.entradas_matrices, matrices):
            for fila_entradas, fila_valores in zip(entradas, valores):
                for entrada, valor in zip(fila_entradas, fila_valores):
                    entrada.insert(0, str(valor))

        vista.menu_operacion.set("Suma")
        vista._al_cambiar_operacion("Suma")
        self.assertTrue(vista.calcular())
        salida_suma = vista.texto_resultado.get("1.0", "end")
        self.assertIn("[ 4   -1   2 ]", salida_suma)
        self.assertIn("[ 2   2   9 ]", salida_suma)

        vista.menu_operacion.set("Resta")
        vista._al_cambiar_operacion("Resta")
        self.assertTrue(vista.calcular())
        salida_resta = vista.texto_resultado.get("1.0", "end")
        self.assertIn("[ -2   -3   4 ]", salida_resta)
        self.assertIn("[ -2   6   1 ]", salida_resta)

        vista.entrada_cantidad.delete(0, "end")
        vista.entrada_cantidad.insert(0, "3")
        self.assertTrue(vista.generar_matrices())
        matriz_c = ((1, 2, 0), (0, -2, 3))
        for fila_entradas, fila_valores in zip(
            vista.entradas_matrices[2], matriz_c
        ):
            for entrada, valor in zip(fila_entradas, fila_valores):
                entrada.insert(0, str(valor))
        vista.menu_operacion.set("Combinación lineal")
        vista._al_cambiar_operacion("Combinación lineal")
        for entrada, coeficiente in zip(
            vista.entradas_coeficientes, ("2", "1", "-1")
        ):
            entrada.delete(0, "end")
            entrada.insert(0, coeficiente)
        self.assertTrue(vista.calcular())
        salida_combinacion = vista.texto_resultado.get("1.0", "end")
        self.assertIn("Operación: 2·A + B − C", salida_combinacion)
        self.assertIn("[ 4   -5   5 ]", salida_combinacion)
        self.assertIn("[ 2   8   11 ]", salida_combinacion)
        vista.al_cerrar()

    def _vista_operaciones_abc(self):
        from core.ui.vista_operaciones_matrices import VistaOperacionesMatrices

        vista = VistaOperacionesMatrices(self.root)
        vista.geometry("+-4000+-4000")
        for campo, valor in (
            (vista.entrada_filas, "1"),
            (vista.entrada_columnas, "2"),
            (vista.entrada_cantidad, "3"),
        ):
            campo.delete(0, "end")
            campo.insert(0, valor)
        self.assertTrue(vista.generar_matrices())
        for entradas, valores in zip(
            vista.entradas_matrices, (("1", "2"), ("10", "20"), ("100", "200"))
        ):
            for entrada, valor in zip(entradas[0], valores):
                entrada.insert(0, valor)
        return vista

    def _operar(self, vista, operacion, usar):
        vista.menu_operacion.set(operacion)
        vista._al_cambiar_operacion(operacion)
        for nombre, casilla in zip("ABC", vista.casillas_uso):
            if bool(casilla.get()) != (nombre in usar):
                casilla.toggle()
        calculado = vista.calcular()
        return calculado, vista.texto_resultado.get("1.0", "end")

    def test_operaciones_basicas_permiten_elegir_las_matrices(self):
        vista = self._vista_operaciones_abc()
        casos = (
            ("Suma", "AC", "A + C", "[ 101   202 ]"),
            ("Suma", "BC", "B + C", "[ 110   220 ]"),
            ("Suma", "ABC", "A + B + C", "[ 111   222 ]"),
            ("Resta", "BC", "B − C", "[ -90   -180 ]"),
            ("Resta", "AC", "A − C", "[ -99   -198 ]"),
        )
        for operacion, usar, expresion, esperado in casos:
            with self.subTest(operacion=operacion, expresion=expresion):
                calculado, salida = self._operar(vista, operacion, usar)
                self.assertTrue(calculado)
                self.assertIn(f"Resultado ({expresion}):\n{esperado}", salida)
                self.assertEqual(
                    vista.etiqueta_operacion.cget("text"), f"Operación: {expresion}"
                )
        vista.al_cerrar()

    def test_coeficientes_solo_se_usan_y_se_ven_en_combinacion_lineal(self):
        vista = self._vista_operaciones_abc()
        self._operar(vista, "Combinación lineal", "ABC")
        for entrada, valor in zip(vista.entradas_coeficientes, ("12", "-1", "abc")):
            entrada.delete(0, "end")
            entrada.insert(0, valor)
        # Suma y Resta ignoran los coeficientes escritos, incluso los inválidos.
        casos = (
            ("Suma", "AB", "A + B", "[ 11   22 ]", False),
            ("Resta", "AB", "A − B", "[ -9   -18 ]", False),
            ("Suma", "ABC", "A + B + C", "[ 111   222 ]", False),
            ("Combinación lineal", "AB", "12·A − B", "[ 2   4 ]", True),
        )
        for operacion, usar, expresion, esperado, visibles in casos:
            with self.subTest(operacion=operacion, usar=usar):
                calculado, salida = self._operar(vista, operacion, usar)
                self.assertTrue(calculado)
                self.assertIn(f"Resultado ({expresion}):\n{esperado}", salida)
                self.assertEqual(
                    vista.etiqueta_operacion.cget("text"), f"Operación: {expresion}"
                )
                for marco in vista.marcos_coeficientes:
                    self.assertEqual(bool(marco.winfo_manager()), visibles)
                self.assertEqual(bool(vista.etiqueta_aviso.winfo_manager()), not visibles)
        calculado, salida = self._operar(vista, "Combinación lineal", "AC")
        self.assertFalse(calculado)
        self.assertIn("coeficiente de C", salida)
        self._operar(vista, "Resta", "AB")
        self.assertTrue(vista.generar_matrices())
        self.assertFalse(any(m.winfo_manager() for m in vista.marcos_coeficientes))
        self.assertEqual(vista.entradas_coeficientes[0].get(), "12")
        vista.al_cerrar()

    def test_operaciones_basicas_ignoran_y_conservan_matrices_sin_marcar(self):
        vista = self._vista_operaciones_abc()
        vista.entradas_matrices[1][0][0].delete(0, "end")
        self.assertTrue(self._operar(vista, "Suma", "AC")[0])
        calculado, salida = self._operar(vista, "Suma", "AB")
        self.assertFalse(calculado)
        self.assertIn("B[1,1]", salida)
        self._operar(vista, "Suma", "AC")
        self.assertTrue(vista.generar_matrices())
        self.assertEqual([bool(v.get()) for v in vista.variables_uso], [True, False, True])
        self.assertEqual(vista.entradas_matrices[1][0][1].get(), "20")
        vista.al_cerrar()

    def test_operaciones_basicas_avisan_si_faltan_matrices_marcadas(self):
        vista = self._vista_operaciones_abc()
        for operacion, usar, aviso in (
            ("Suma", "A", "al menos dos matrices"),
            ("Resta", "C", "al menos dos matrices"),
            ("Combinación lineal", "", "al menos una matriz"),
        ):
            with self.subTest(operacion=operacion):
                calculado, salida = self._operar(vista, operacion, usar)
                self.assertFalse(calculado)
                self.assertIn(aviso, salida)
        vista.al_cerrar()

    def test_operaciones_basicas_combinan_una_sola_matriz_y_recuerdan_coeficientes(self):
        vista = self._vista_operaciones_abc()
        vista.menu_operacion.set("Combinación lineal")
        vista._al_cambiar_operacion("Combinación lineal")
        for entrada, valor in zip(vista.entradas_coeficientes, ("2", "5", "-3")):
            entrada.delete(0, "end")
            entrada.insert(0, valor)
        calculado, salida = self._operar(vista, "Combinación lineal", "A")
        self.assertTrue(calculado)
        self.assertIn("Resultado (2·A):\n[ 2   4 ]", salida)
        self.assertNotIn("Matriz B:", salida)
        # Pasar por Suma y regenerar no pierde los coeficientes escritos.
        self._operar(vista, "Suma", "AB")
        self.assertTrue(vista.generar_matrices())
        calculado, salida = self._operar(vista, "Combinación lineal", "AC")
        self.assertTrue(calculado)
        self.assertIn("Resultado (2·A − 3·C):\n[ -298   -596 ]", salida)
        self.assertEqual(vista.entradas_coeficientes[1].get(), "5")
        vista.al_cerrar()

    def test_operaciones_basicas_se_abren_desde_matrices_y_conservan_el_modulo(self):
        from core.ui.vista_matriz import VistaMatriz

        self.root.withdraw()
        vista = VistaMatriz(self.root)
        vista.geometry("+-4000+-4000")
        ventana_operaciones = vista.abrir_operaciones_matrices()
        self.root.update()

        self.assertFalse(vista.winfo_ismapped())
        self.assertTrue(ventana_operaciones.winfo_exists())
        ventana_operaciones.al_cerrar()
        self.root.update()
        self.assertTrue(vista.winfo_ismapped())
        vista.al_cerrar()

    def test_terminales_quedan_visibles_a_1366x768(self):
        from core.ui.navegacion import ajustar_a_contenido
        from core.ui.vista_matricial import VistaMatricial
        from core.ui.vista_matriz import VistaMatriz

        casos = (
            (VistaMatricial, lambda vista: vista.texto_resultado),
            (VistaMatriz, lambda vista: vista.txt_resultados),
        )
        for clase, obtener_terminal in casos:
            with self.subTest(vista=clase.__name__):
                vista = clase(self.root)
                vista.geometry("1120x850+-4000+-4000")
                vista.deiconify()
                vista.update()
                with (
                    mock.patch.object(vista, "winfo_screenwidth", return_value=1366),
                    mock.patch.object(vista, "winfo_screenheight", return_value=768),
                    mock.patch(
                        "customtkinter.windows.widgets.scaling.ScalingTracker.get_window_scaling",
                        return_value=1.0,
                    ),
                ):
                    ajustar_a_contenido(vista)
                vista.update()
                terminal = obtener_terminal(vista)
                margen_inferior_terminal = (
                    terminal.winfo_rooty()
                    - vista.winfo_rooty()
                    + terminal.winfo_height()
                )
                self.assertLessEqual(
                    vista.winfo_height(),
                    688,
                    f"geometry={vista.geometry()}",
                )
                self.assertLessEqual(
                    margen_inferior_terminal,
                    vista.winfo_height(),
                    (
                        f"terminal bottom={margen_inferior_terminal}, "
                        f"window={vista.winfo_height()}, children="
                        f"{[(child.winfo_class(), child.winfo_y(), child.winfo_height()) for child in vista.winfo_children()]}"
                    ),
                )
                self.assertGreaterEqual(terminal.winfo_height(), 60)
                self.assertTrue(terminal.master.controles_zoom.winfo_ismapped())
                vista.destroy()

    def test_particionadas_desplaza_todo_el_contenido_sin_mover_navegacion(self):
        from core.ui.navegacion import ajustar_a_contenido
        from core.ui.particiones_gui import VistaParticiones

        vista = VistaParticiones(self.root)
        vista.geometry("1120x850+-4000+-4000")
        vista.deiconify()
        vista.update()
        with (
            mock.patch.object(vista, "winfo_screenwidth", return_value=1366),
            mock.patch.object(vista, "winfo_screenheight", return_value=768),
            mock.patch(
                "customtkinter.windows.widgets.scaling.ScalingTracker.get_window_scaling",
                return_value=1.0,
            ),
        ):
            ajustar_a_contenido(vista)
        vista.update()

        contenido = vista.contenido
        lienzo = contenido._parent_canvas
        barra = vista._barra_navegacion
        posicion_barra = barra.winfo_rooty()
        region = lienzo.cget("scrollregion").split()
        self.assertIs(barra.master, vista)
        self.assertIs(contenido.winfo_toplevel(), vista)
        self.assertIs(vista.configuracion.master, contenido)
        self.assertIs(vista.area_matrices.master, contenido)
        self.assertIs(vista.contenedor_resultado.master, contenido)
        self.assertGreater(float(region[3]), lienzo.winfo_height())

        resultado_y = lienzo.canvasy(
            vista.contenedor_resultado.winfo_rooty() - lienzo.winfo_rooty()
        )
        altura_region = float(region[3]) - float(region[1])
        fraccion = max(
            0.0,
            min(1.0, (resultado_y - lienzo.winfo_height() / 2) / altura_region),
        )
        lienzo.yview_moveto(fraccion)
        vista.update()

        self.assertGreaterEqual(
            vista.contenedor_resultado.winfo_rooty(), lienzo.winfo_rooty()
        )
        self.assertLessEqual(
            vista.contenedor_resultado.winfo_rooty()
            + vista.contenedor_resultado.winfo_height(),
            lienzo.winfo_rooty() + lienzo.winfo_height(),
        )
        self.assertEqual(barra.winfo_rooty(), posicion_barra)
        vista.geometry("1600x900+-4000+-4000")
        vista.update()
        self.assertGreaterEqual(
            contenido.winfo_width(), vista.winfo_width() - 30
        )
        vista.al_cerrar()

    def test_determinantes_desplaza_procedimiento_y_resultados_sin_mover_navegacion(self):
        from core.ui.navegacion import ajustar_a_contenido
        from core.ui.vista_determinantes import VistaDeterminantes

        vista = VistaDeterminantes(self.root)
        vista.geometry("1080x850+-4000+-4000")
        vista.deiconify()
        vista.update()
        self.assertTrue(vista.cargar_ejemplo())
        vista.calcular()
        self.assertIn("RESULTADO: det(A) = 24", vista.texto_resultado.get("1.0", "end"))

        with (
            mock.patch.object(vista, "winfo_screenwidth", return_value=1366),
            mock.patch.object(vista, "winfo_screenheight", return_value=768),
            mock.patch(
                "customtkinter.windows.widgets.scaling.ScalingTracker.get_window_scaling",
                return_value=1.0,
            ),
        ):
            ajustar_a_contenido(vista)
        vista.update()

        contenido = vista.contenido
        lienzo = contenido._parent_canvas
        barra = vista._barra_navegacion
        posicion_barra = barra.winfo_rooty()
        region = lienzo.cget("scrollregion").split()
        self.assertIs(barra.master, vista)
        self.assertIs(vista.contenido.winfo_toplevel(), vista)
        self.assertIs(vista.area_datos.master, contenido)
        self.assertIs(vista.panel_eficiencia.master, contenido)
        self.assertIs(vista.panel_resultado.master, contenido)
        self.assertGreater(float(region[3]), lienzo.winfo_height())

        lienzo.yview_moveto(1.0)
        vista.update()
        self.assertGreaterEqual(
            vista.panel_resultado.winfo_rooty(), lienzo.winfo_rooty()
        )
        self.assertLessEqual(
            vista.panel_resultado.winfo_rooty()
            + vista.panel_resultado.winfo_height(),
            lienzo.winfo_rooty() + lienzo.winfo_height(),
        )
        self.assertGreaterEqual(vista.texto_resultado.winfo_height(), 60)
        self.assertEqual(barra.winfo_rooty(), posicion_barra)

        vista.geometry("1600x900+-4000+-4000")
        vista.update()
        self.assertGreaterEqual(contenido.winfo_width(), vista.winfo_width() - 30)
        vista.al_cerrar()


class DashboardRegresoTests(_ConTk):
    def test_dashboard_alinea_controles_y_equilibra_margenes_de_tarjetas(self):
        from core.ui.dashboard import Dashboard

        self.root.geometry("980x780+-4000+-4000")
        self.root.update()
        dashboard = Dashboard(self.root)
        self.root.update()
        ancho = dashboard.contenido.winfo_width()
        alto = dashboard.contenido.winfo_height()
        dashboard._reorganizar_elementos(ancho, alto)

        tarjeta_izquierda = next(
            item for item in dashboard.tarjetas
            if item["row"] == 0 and item["column"] == 0
        )
        ecuaciones = next(
            item for item in dashboard.tarjetas
            if item["row"] == 0 and item["column"] == 2
        )
        determinantes = next(
            item for item in dashboard.tarjetas
            if item["row"] == 2 and item["column"] == 2
        )
        ancho_tarjeta = dashboard.contenido.itemcget(
            tarjeta_izquierda["window"], "width"
        )
        ancho_tarjeta = float(ancho_tarjeta)
        centro_izquierdo = dashboard.contenido.coords(
            tarjeta_izquierda["window"]
        )[0]
        centro_derecho = dashboard.contenido.coords(ecuaciones["window"])[0]
        margen_izquierdo = centro_izquierdo - ancho_tarjeta / 2
        margen_derecho = ancho - centro_derecho - ancho_tarjeta / 2

        self.assertAlmostEqual(margen_izquierdo, margen_derecho, delta=1)
        self.assertAlmostEqual(margen_izquierdo, max(20, ancho * 0.14), delta=1)
        self.assertAlmostEqual(
            centro_derecho,
            dashboard.contenido.coords(determinantes["window"])[0],
            delta=1,
        )
        centro_panel = (
            dashboard.contenido.coords(dashboard.musica_item)[1]
            + dashboard.panel_audio.winfo_reqheight() / 2
        )
        centro_boton = (
            dashboard.contenido.coords(dashboard.volver_item)[1]
            + dashboard.boton_inicio.winfo_reqheight() / 2
        )
        self.assertAlmostEqual(
            dashboard.contenido.coords(dashboard.musica_item)[0],
            max(20, ancho * 0.14) - 45,
            delta=1,
        )
        self.assertAlmostEqual(centro_panel, centro_boton + 15, delta=1)
        dashboard.desregistrar_fuentes()

    def test_dashboard_regresa_a_portada_sin_destruir_la_aplicacion(self):
        from core.ui.dashboard import Dashboard

        volver = mock.Mock()
        dashboard = Dashboard(self.root, al_volver_inicio=volver)
        self.root.update()

        dashboard.volver_al_inicio()

        volver.assert_called_once_with()
        self.assertTrue(self.root.winfo_exists())
        self.assertFalse(dashboard.contenido.winfo_exists())


class FormatoSistemasTests(_ConTk):
    def test_vista_previa_escribe_los_signos_como_en_el_cuaderno(self):
        from core.ui.vista_sistemas import VistaSistemas

        vista = VistaSistemas(self.root)
        vista.geometry("+-4000+-4000")
        filas = (
            (("0.5", "-1/3", "1"), "181/60"),
            (("-1", "\u22122", "-1"), "0"),
            (("", "abc", "0"), ""),
        )
        for entradas, entrada_b, (valores, b) in zip(vista.entries_A, vista.entries_b, filas):
            for entrada, valor in zip(entradas, valores):
                entrada.insert(0, valor)
            entrada_b.insert(0, b)
        vista.actualizar_previsualizacion()
        lineas = vista.txt_previsualizacion.get("1.0", "end-1c").splitlines()
        self.assertEqual(
            [linea[1:].strip() for linea in lineas],
            ["0.5x - 1/3y + z = 181/60", "-x - 2y - z = 0", "_x + abcy + 0z = _"],
        )
        vista.al_cerrar()

    def test_selector_cambia_el_formato_del_ultimo_sistema(self):
        from core.ui.vista_sistemas import VistaSistemas

        vista = VistaSistemas(self.root)
        vista.geometry("+-4000+-4000")
        consola = lambda: vista.texto_resultado.get("1.0", "end-1c")
        vista.cargar_ejemplo()
        mensaje = consola()
        vista.selector_formato.set("Decimales")
        vista.cambiar_formato("Decimales")
        self.assertEqual(consola(), mensaje)  # Sin cálculo no cambia nada.
        vista.ejecutar_calculo()
        self.assertIn("y = 4.5\n", consola())
        # Editar un campo no altera el resultado mostrado al cambiar de formato.
        vista.entries_b[0].delete(0, "end")
        vista.selector_formato.set("Fracciones")
        vista.cambiar_formato("Fracciones")
        self.assertIn("y = 9/2\n", consola())
        self.assertIn("Comprobación exitosa", consola())
        # «Limpiar resultados» no reaparece al cambiar de formato.
        vista.texto_resultado.configure(state="normal")
        vista.texto_resultado.delete("1.0", "end")
        vista.cambiar_formato("Decimales")
        self.assertEqual(consola(), "")
        vista.cambiar_modo("Independencia Lineal")
        self.assertEqual(vista.selector_formato.cget("state"), "disabled")
        vista.cambiar_modo("Sistema (Ax = b)")
        self.assertEqual(vista.selector_formato.cget("state"), "normal")
        vista.al_cerrar()


class TecladoMatematicoTests(_ConTk):
    def setUp(self):
        super().setUp()
        from core.ui.ctk_compat import ctk
        from core.ui.teclado_matematico import abrir_teclado_matematico

        self.entrada = ctk.CTkEntry(self.root)
        self.entrada.pack()
        self.teclado = abrir_teclado_matematico(self.root, self.entrada)
        self.teclado.geometry("+-4000+-4000")
        self.root.update()

    def _pulsar(self, *teclas):
        self.teclado._accion("C")
        for tecla in teclas:
            self.teclado._accion(tecla)
        return self.entrada.get()

    def _valor(self, x):
        from core.metodos_numericos.biseccion import _crear_funcion

        return _crear_funcion(self.entrada.get())(x)

    def test_division_dentro_del_exponente_con_parentesis(self):
        import math

        texto = self._pulsar(
            "e", "POWER", "(", "x", "÷", "2", ")", "+", "sin(", "2", "x", ")", "−", "3"
        )
        self.assertEqual(texto, "e⁽ᵡᐟ²⁾+sin(2x)−3")  # Ejercicio 43
        self.assertFalse(self.teclado.modo_exponente)
        self.assertAlmostEqual(self._valor(2), math.e + math.sin(4) - 3, places=12)

    def test_otros_exponentes_compuestos(self):
        import math

        casos = (
            (("e", "POWER", "(", "1", "÷", "x", ")"), math.exp(1 / 3)),
            (("e", "POWER", "(", "−", "x", "÷", "2", ")"), math.exp(-1.5)),
            (("e", "POWER", "(", "2", "×", "x", "−", "1", ")"), math.exp(5)),
            (("e", "POWER", "(", "(", "x", "+", "1", ")", "÷", "2", ")", "+", "1"), math.exp(2) + 1),
            (("e", "POWER", "−", "x"), math.exp(-3)),
        )
        for teclas, esperado in casos:
            with self.subTest(teclas=teclas):
                self._pulsar(*teclas)
                self.assertAlmostEqual(self._valor(3), esperado, places=10)

    def test_sin_parentesis_el_operador_termina_el_exponente(self):
        for operador, esperado in (("÷", 3.0), ("×", 27.0)):
            with self.subTest(operador=operador):
                texto = self._pulsar("x", "POWER", "2", operador, "3")
                self.assertEqual(texto, f"x²{operador}3")
                self.assertAlmostEqual(self._valor(3), esperado)

    def test_teclado_fisico_usa_las_mismas_reglas(self):
        self._pulsar("e", "POWER", "(", "x")
        evento = mock.Mock(char="/")
        self.assertEqual(self.teclado._procesar_tecla(evento), "break")
        self.assertEqual(self.entrada.get(), "e⁽ᵡᐟ")
        self._pulsar("x", "POWER", "2")
        self.assertIsNone(self.teclado._procesar_tecla(evento))
        self.assertFalse(self.teclado.modo_exponente)


class CopiarTests(_ConTk):
    def test_copiar_sin_y_con_resultados(self):
        from core.ui.zoom_resultados import crear_consola_resultados, escribir_consola

        contenedor, texto, zoom = crear_consola_resultados(self.root)
        contenedor.pack()
        barra = contenedor.barra
        barra.copiar()
        self.assertEqual(barra.aviso.cget("text"), "Nada que copiar")
        escribir_consola(texto, "[ 1   2 ]\n[ 3   4 ]")
        zoom.establecer(150)
        barra.copiar()
        self.assertEqual(barra.aviso.cget("text"), "✓ Copiado")
        self.assertEqual(self.root.clipboard_get(), "[ 1   2 ]\n[ 3   4 ]")
        self.assertEqual(zoom.nivel, 150)  # copiar no cambia el zoom
        barra.boton_limpiar_resultados.invoke()
        self.assertEqual(texto.get("1.0", "end-1c"), "")
        self.assertEqual(zoom.nivel, 150)  # limpiar no cambia el zoom


class BienvenidaTests(_ConTk):
    def test_bienvenida_integrada_preferencia_y_reapertura(self):
        from core.ui.bienvenida import (
            GuiaBienvenida,
            abrir_bienvenida,
            mostrar_bienvenida_si_corresponde,
        )

        acciones = []
        guia = mostrar_bienvenida_si_corresponde(
            self.root,
            al_comenzar=lambda *_args: acciones.append("comenzar"),
            al_omitir=lambda: acciones.append("omitir"),
        )
        self.assertIsInstance(guia, GuiaBienvenida)
        self.assertIs(guia.master, self.root)
        self.assertIs(abrir_bienvenida(self.root), guia)
        guia.var_mostrar_inicio.set(False)
        guia._guardar_preferencia()
        guia.omitir()
        from core.ui import preparacion

        self.assertFalse(preparacion.mostrar_centro_al_iniciar())
        self.assertEqual(acciones, ["omitir"])
        self.assertIsNone(mostrar_bienvenida_si_corresponde(self.root))

        # El centro puede reabrirse desde Ayuda aunque no se muestre al inicio.
        guia = abrir_bienvenida(
            self.root, al_omitir=lambda: acciones.append("reabierta")
        )
        guia.var_mostrar_inicio.set(True)
        guia.omitir()
        self.assertTrue(preparacion.mostrar_centro_al_iniciar())
        self.assertEqual(acciones, ["omitir", "reabierta"])

    def test_preparacion_no_bloquea_salir_y_explorar_calculadora_no_avanza(self):
        from core.ui import preparacion
        from core.ui.dashboard import Dashboard

        preparacion.ruta_progreso().unlink()
        dashboard = Dashboard(self.root)
        dashboard.abrir_guia()
        guia = dashboard._bienvenida_dashboard
        self.assertTrue(guia._modo_preparacion)
        self.assertEqual(guia._boton_menu.cget("state"), "normal")
        self.assertEqual(guia._check_mostrar_inicio.cget("state"), "normal")
        guia._check_mostrar_inicio.toggle()
        self.assertFalse(preparacion.mostrar_centro_al_iniciar())
        self.assertIn("0/3 módulos completados", guia._pagina.winfo_children()[2].cget("text"))
        guia._mostrar_modulo("matriz")
        guia._abrir_modulo("matriz")
        vista = dashboard.ventana_activa
        self.assertEqual(preparacion.cantidad_completada(), 0)
        vista.volver()
        self.assertEqual(preparacion.cantidad_completada(), 0)
        self.assertEqual(
            dashboard._bienvenida_dashboard._modulo[0], "matriz"
        )
        dashboard._bienvenida_dashboard._mostrar_catalogo()
        dashboard._bienvenida_dashboard._boton_menu.invoke()
        self.assertIsNone(dashboard._bienvenida_dashboard)
        self.assertTrue(dashboard.contenido.winfo_manager())
        # Salir no cuenta como recorrido y la elección de inicio se respeta.
        self.assertEqual(preparacion.cantidad_completada(), 0)
        self.assertFalse(preparacion.mostrar_centro_al_iniciar())
        dashboard.desregistrar_fuentes()

    def test_preparacion_se_completa_al_terminar_el_tercer_recorrido(self):
        from core.ui import preparacion
        from core.ui.dashboard import Dashboard

        preparacion.ruta_progreso().unlink()
        preparacion.registrar_modulo_completado("matriz")
        preparacion.registrar_modulo_completado("numerica")
        dashboard = Dashboard(self.root)
        dashboard.abrir_guia()
        guia = dashboard._bienvenida_dashboard
        guia._mostrar_modulo("metodos")
        guia._operacion_var.set("Método de Bisección")
        guia._actualizar_boton_tutorial()
        guia.comenzar()
        tarjeta = next(
            item for item in dashboard.tarjetas
            if item["text"] == "Métodos Numéricos"
        )
        tarjeta["button"].invoke()
        vista = dashboard.ventana_activa
        vista._selector_ejemplo.set("Ej. 1")
        vista._selector_ejemplo._command("Ej. 1")
        dashboard.recorrido_siguiente()
        panel = vista._paneles["Método de Bisección"]
        panel.resolver()
        dashboard.recorrido_siguiente()
        dashboard.recorrido_siguiente()
        panel.boton_copiar.invoke()
        self.assertEqual(preparacion.cantidad_completada(), 2)
        self.assertEqual(dashboard._recorrido_estado, "zoom")
        panel.boton_zoom_mas.invoke()
        self.assertEqual(preparacion.cantidad_completada(), 3)
        self.assertFalse(preparacion.requiere_preparacion())
        self.assertEqual(
            vista.panel_recorrido._botones_fin["menu"].cget("state"),
            "normal",
        )
        vista.panel_recorrido._botones_fin["usar"].invoke()
        with mock.patch(
            "core.ui.navegacion.messagebox.askyesno", return_value=True
        ):
            vista.volver()
        dashboard.desregistrar_fuentes()

    def test_anterior_y_salir_en_preparacion_regresan_a_la_ficha(self):
        from core.ui import preparacion
        from core.ui.dashboard import Dashboard

        preparacion.ruta_progreso().unlink()
        dashboard = Dashboard(self.root)
        dashboard.abrir_guia()
        guia = dashboard._bienvenida_dashboard
        guia._mostrar_modulo("matriz")
        guia._operacion_var.set("Resolver sistema (Método Escalonado)")
        guia._actualizar_boton_tutorial()
        guia.comenzar()
        tarjeta = next(
            item for item in dashboard.tarjetas
            if item["text"] == "Operaciones Básicas de Matrices"
        )
        tarjeta["button"].invoke()
        dashboard.recorrido_anterior()
        self.assertFalse(dashboard._recorrido_activo)
        self.assertIsNotNone(dashboard._bienvenida_dashboard)
        self.assertEqual(
            dashboard._bienvenida_dashboard._modulo[0], "matriz"
        )

        guia = dashboard._bienvenida_dashboard
        guia._operacion_var.set("Resolver sistema (Método Escalonado)")
        guia._actualizar_boton_tutorial()
        guia.comenzar()
        tarjeta["button"].invoke()
        vista = dashboard.ventana_activa
        dashboard.salir_recorrido()
        self.assertFalse(dashboard._recorrido_activo)
        self.assertEqual(self.root.state(), "withdrawn")
        self.assertEqual(dashboard._ficha_retorno, "matriz")
        vista.volver()
        self.assertIsNotNone(dashboard._bienvenida_dashboard)
        self.assertEqual(
            dashboard._bienvenida_dashboard._modulo[0], "matriz"
        )
        self.assertTrue(preparacion.requiere_preparacion())
        dashboard._bienvenida_dashboard.destroy()
        dashboard._bienvenida_dashboard = None
        dashboard.desregistrar_fuentes()

    def test_ir_a_calculadora_abre_el_modulo_seleccionado(self):
        from core.ui.dashboard import Dashboard

        dashboard = Dashboard(self.root)
        dashboard.abrir_matrices = mock.Mock()
        dashboard.abrir_vectores = mock.Mock()
        dashboard.iniciar_recorrido = mock.Mock()
        dashboard.abrir_guia()
        guia = dashboard._bienvenida_dashboard

        guia._abrir_modulo("matriz")

        dashboard.abrir_matrices.assert_called_once_with()
        dashboard.abrir_vectores.assert_not_called()
        dashboard.iniciar_recorrido.assert_not_called()
        self.assertIsNone(dashboard._bienvenida_dashboard)
        self.assertEqual(dashboard.contenido.winfo_manager(), "pack")
        dashboard.desregistrar_fuentes()

    def test_centro_muestra_modulos_uniformes_y_tutorial_pendiente(self):
        from core.ui.bienvenida import GuiaBienvenida
        from core.ui.ctk_compat import ctk

        guia = GuiaBienvenida(self.root)
        self.assertEqual(len(guia._tarjetas), 8)
        guia._mostrar_modulo("vector")
        def recorrer(widget):
            for hijo in widget.winfo_children():
                yield hijo
                yield from recorrer(hijo)

        textos = [
            str(widget.cget("text"))
            for widget in recorrer(guia._pagina)
            if isinstance(widget, ctk.CTkLabel)
        ]
        self.assertTrue(any("Recorrido guiado pendiente" in texto for texto in textos))
        self.assertFalse(
            any(
                isinstance(widget, ctk.CTkButton)
                and widget.cget("text") == "Comenzar tutorial"
                for widget in recorrer(guia._pagina)
            )
        )
        guia.destroy()

    def test_centro_ofrece_solo_recorridos_disponibles_y_no_inicia_otros(self):
        from core.ui.bienvenida import GuiaBienvenida

        acciones = []
        for modulo, operacion in (
            ("matriz", "Resolver sistema (Método Escalonado)"),
            ("numerica", "Decimal → Binario"),
        ):
            guia = GuiaBienvenida(
                self.root,
                al_comenzar=lambda *args: acciones.append(args),
            )
            guia._mostrar_modulo(modulo)
            self.assertEqual(
                tuple(guia._selector_operacion.cget("values")),
                (operacion,),
            )
            guia._operacion_var.set(operacion)
            guia._actualizar_boton_tutorial()
            guia._boton_tutorial.invoke()
            self.assertEqual(acciones[-1], (modulo, operacion))

    def test_centro_selecciona_biseccion_sin_iniciarla_automaticamente(self):
        from core.ui.bienvenida import GuiaBienvenida

        acciones = []
        guia = GuiaBienvenida(
            self.root,
            al_comenzar=lambda *args: acciones.append(args),
        )
        guia._mostrar_modulo("metodos")
        self.assertEqual(guia._operacion_var.get(), "Selecciona una operación")
        self.assertEqual(guia._boton_tutorial.cget("state"), "disabled")
        guia._operacion_var.set("Método de Bisección")
        guia._actualizar_boton_tutorial()
        self.assertEqual(guia._boton_tutorial.cget("state"), "normal")
        self.assertEqual(acciones, [])
        guia.destroy()

    def test_centro_ajusta_columnas_y_carga_iconos_locales(self):
        from core.ui.bienvenida import GuiaBienvenida

        guia = GuiaBienvenida(self.root)
        self.root.geometry("620x700")
        self.root.update()
        guia._reorganizar_tarjetas(580)
        self.assertEqual(guia._columnas, 1)
        self.assertEqual(len(guia._imagenes), 8)
        guia.destroy()

    def test_fichas_cargan_capturas_de_los_tres_recorridos(self):
        from core.ui.bienvenida import GuiaBienvenida

        guia = GuiaBienvenida(self.root)
        capturas_por_modulo = {
            "matriz": {"TutoMatrices2.png", "TutoMatrices3.png"},
            "numerica": {"TutoNumericos2.png", "TutoNumericos3.png"},
            "metodos": {"TutoIcon2.png"},
        }
        for modulo, esperadas in capturas_por_modulo.items():
            guia._mostrar_modulo(modulo)
            cargadas = {
                clave[0]
                for clave, imagen in guia._imagenes.items()
                if clave[0] in esperadas and imagen is not None
            }
            self.assertEqual(cargadas, esperadas, modulo)
        guia.destroy()

    def test_centro_cancela_ajuste_pendiente_al_cerrarse(self):
        from core.ui.bienvenida import GuiaBienvenida

        guia = GuiaBienvenida(self.root)
        guia._al_redimensionar_scroll(None)
        pendiente = guia._ajuste_pendiente
        eventos = self.root.tk.splitlist(self.root.tk.call("after", "info"))
        self.assertIn(pendiente, eventos)

        guia.destroy()

        eventos = self.root.tk.splitlist(self.root.tk.call("after", "info"))
        self.assertNotIn(pendiente, eventos)

    def test_recorrido_completo_usa_calculo_copia_zoom_y_volver_reales(self):
        from core.ui.dashboard import Dashboard

        dashboard = Dashboard(self.root)
        dashboard.iniciar_recorrido()
        self.assertEqual(dashboard._recorrido_estado, "tarjeta")
        tarjeta = next(
            item for item in dashboard.tarjetas
            if item["text"] == "Métodos Numéricos"
        )
        tarjeta["button"].invoke()
        vista = dashboard.ventana_activa
        tarjeta["button"].invoke()
        self.assertIs(dashboard.ventana_activa, vista)
        self.assertEqual(dashboard._recorrido_estado, "ejemplo")
        self.assertIs(vista.master_dashboard, self.root)
        self.assertIsNotNone(vista.panel_recorrido)
        self.root.geometry("1100x700+-4000+-4000")
        self.root.update()
        self.assertGreater(vista.panel_recorrido.descripcion.cget("wraplength"), 0)

        vista._selector_ejemplo.set("Ej. 1")
        vista._selector_ejemplo._command("Ej. 1")
        self.assertEqual(dashboard._recorrido_estado, "campos")
        dashboard.recorrido_siguiente()
        self.assertEqual(dashboard._recorrido_estado, "calcular")

        panel = vista._paneles["Método de Bisección"]
        panel.entradas["b"].delete(0, "end")
        panel.entradas["b"].insert(0, "2")
        panel.resolver()
        self.assertEqual(dashboard._recorrido_estado, "calcular")
        self.assertIn("ERROR:", panel.texto_salida.get("1.0", "end"))

        panel.entradas["b"].delete(0, "end")
        panel.entradas["b"].insert(0, "3")
        panel.resolver()
        self.assertEqual(dashboard._recorrido_estado, "resultado")
        dashboard.recorrido_siguiente()
        self.assertEqual(dashboard._recorrido_estado, "copiar")
        panel.boton_copiar.invoke()
        self.assertEqual(dashboard._recorrido_estado, "zoom")
        panel.controles_zoom.boton_mas.invoke()
        self.assertEqual(dashboard._recorrido_estado, "fin")
        self.assertFalse(dashboard._recorrido_activo)
        self.assertEqual(
            vista.panel_recorrido.titulo.cget("text"),
            "¿Qué quieres hacer ahora?",
        )
        salida_antes = panel.texto_salida.get("1.0", "end-1c")
        vista.panel_recorrido._botones_fin["usar"].invoke()
        self.assertIs(dashboard.ventana_activa, vista)
        self.assertIsNone(vista.panel_recorrido)
        self.assertEqual(panel.texto_salida.get("1.0", "end-1c"), salida_antes)
        with mock.patch(
            "core.ui.navegacion.messagebox.askyesno", return_value=True
        ):
            vista.volver()
        self.assertIsNone(dashboard.ventana_activa)
        self.assertEqual(self.root.state(), "normal")
        dashboard.salir_recorrido()
        self.assertIsNone(dashboard._recorrido_panel)
        dashboard.desregistrar_fuentes()

    def test_recorrido_matrices_usa_la_vista_y_solucion_reales(self):
        from core.ui import preparacion
        from core.ui.dashboard import Dashboard

        preparacion.ruta_progreso().unlink()
        dashboard = Dashboard(self.root)
        dashboard.abrir_guia()
        guia = dashboard._bienvenida_dashboard
        guia._mostrar_modulo("matriz")
        guia._operacion_var.set("Resolver sistema (Método Escalonado)")
        guia._actualizar_boton_tutorial()
        guia.comenzar()
        tarjeta = next(
            item for item in dashboard.tarjetas
            if item["text"] == "Operaciones Básicas de Matrices"
        )
        tarjeta["button"].invoke()
        vista = dashboard.ventana_activa
        self.assertEqual(dashboard._recorrido_estado, "ejemplo")
        vista._barra_navegacion.boton_cargar_ejemplo.invoke()
        self.assertEqual(dashboard._recorrido_estado, "campos")
        dashboard.recorrido_siguiente()
        self.assertEqual(dashboard._recorrido_estado, "calcular")

        vista.matriz_entries[0][0].delete(0, "end")
        vista.matriz_entries[0][0].insert(0, "inválido")
        vista.accion_resolver()
        self.assertEqual(dashboard._recorrido_estado, "calcular")

        with mock.patch(
            "core.ui.navegacion.messagebox.askyesno", return_value=True
        ):
            vista._barra_navegacion.boton_cargar_ejemplo.invoke()
        self.assertEqual(dashboard._recorrido_estado, "campos")
        dashboard.recorrido_siguiente()
        vista.accion_resolver()
        self.assertEqual(dashboard._recorrido_estado, "resultado")
        salida = vista.txt_resultados.get("1.0", "end-1c")
        self.assertIn("x1 = 2", salida)
        self.assertIn("x2 = 3", salida)
        self.assertIn("x3 = -1", salida)

        dashboard.recorrido_siguiente()
        self.assertEqual(dashboard._recorrido_estado, "copiar")
        vista.contenedor_resultados.barra.boton_copiar.invoke()
        self.assertEqual(dashboard._recorrido_estado, "zoom")
        vista.controles_zoom.boton_mas.invoke()
        self.assertEqual(dashboard._recorrido_estado, "fin")
        self.assertEqual(preparacion.cantidad_completada(), 1)
        self.assertEqual(
            vista.panel_recorrido._botones_fin["menu"].cget("state"),
            "normal",
        )
        self.assertIn(
            "El resultado permanece disponible",
            vista.panel_recorrido.descripcion.cget("text"),
        )
        vista.panel_recorrido._botones_fin["usar"].invoke()
        self.assertIsNone(vista.panel_recorrido)
        self.assertEqual(vista.txt_resultados.get("1.0", "end-1c"), salida)
        with mock.patch(
            "core.ui.navegacion.messagebox.askyesno", return_value=True
        ):
            vista.volver()
        self.assertEqual(preparacion.cantidad_completada(), 1)
        self.assertEqual(
            dashboard._bienvenida_dashboard._modulo[0], "matriz"
        )
        dashboard._bienvenida_dashboard.destroy()
        dashboard._bienvenida_dashboard = None
        dashboard.desregistrar_fuentes()

    def test_recorrido_numerico_usa_la_conversion_y_salida_reales(self):
        from core.ui.dashboard import Dashboard

        dashboard = Dashboard(self.root)
        dashboard._comenzar_tutorial_desde_centro(
            "numerica", "Decimal → Binario"
        )
        tarjeta = next(
            item for item in dashboard.tarjetas
            if item["text"] == "Sistemas numéricos"
        )
        tarjeta["button"].invoke()
        vista = dashboard.ventana_activa
        self.assertEqual(dashboard._recorrido_estado, "ejemplo")
        vista._barra_navegacion.boton_cargar_ejemplo.invoke()
        self.assertEqual(dashboard._recorrido_estado, "campos")
        dashboard.recorrido_siguiente()
        self.assertEqual(dashboard._recorrido_estado, "calcular")

        vista.entry_decimal.delete(0, "end")
        vista.entry_decimal.insert(0, "inválido")
        vista.ejecutar_decimal_a_base()
        self.assertEqual(dashboard._recorrido_estado, "calcular")

        with mock.patch(
            "core.ui.navegacion.messagebox.askyesno", return_value=True
        ):
            vista._barra_navegacion.boton_cargar_ejemplo.invoke()
        self.assertEqual(dashboard._recorrido_estado, "campos")
        dashboard.recorrido_siguiente()
        vista.ejecutar_decimal_a_base()
        self.assertEqual(dashboard._recorrido_estado, "resultado")
        salida = vista.texto_resultado.get("1.0", "end-1c")
        self.assertIn("101101.11", salida)

        dashboard.recorrido_siguiente()
        vista.contenedor_resultado.barra.boton_copiar.invoke()
        self.assertEqual(dashboard._recorrido_estado, "zoom")
        vista.controles_zoom.boton_mas.invoke()
        self.assertEqual(dashboard._recorrido_estado, "fin")
        vista.panel_recorrido._botones_fin["usar"].invoke()
        self.assertIsNone(vista.panel_recorrido)
        self.assertEqual(vista.texto_resultado.get("1.0", "end-1c"), salida)
        with mock.patch(
            "core.ui.navegacion.messagebox.askyesno", return_value=True
        ):
            vista.volver()
        dashboard.desregistrar_fuentes()

    def test_calculadora_abierta_desde_ficha_regresa_a_esa_ficha(self):
        from core.ui.dashboard import Dashboard

        dashboard = Dashboard(self.root)
        dashboard.abrir_guia()
        dashboard._bienvenida_dashboard._mostrar_modulo("matriz")
        dashboard._bienvenida_dashboard._abrir_modulo("matriz")
        vista = dashboard.ventana_activa
        vista.volver()
        self.assertIsNotNone(dashboard._bienvenida_dashboard)
        self.assertEqual(
            dashboard._bienvenida_dashboard._modulo[0], "matriz"
        )
        dashboard._bienvenida_dashboard.omitir()
        dashboard.desregistrar_fuentes()

    def test_ayuda_reabre_la_bienvenida_integrada_y_permite_omitir(self):
        from core.ui.bienvenida import GuiaBienvenida
        from core.ui.dashboard import Dashboard

        volver = mock.Mock()
        dashboard = Dashboard(self.root, al_volver_inicio=volver)
        dashboard.abrir_guia()
        guia = dashboard._bienvenida_dashboard
        self.assertIsInstance(guia, GuiaBienvenida)
        self.assertIs(guia.master, self.root)
        self.assertEqual(dashboard.contenido.winfo_manager(), "")
        guia.omitir()
        self.assertIsNone(dashboard._bienvenida_dashboard)
        self.assertEqual(dashboard.contenido.winfo_manager(), "pack")
        self.assertFalse(dashboard._recorrido_activo)

        dashboard.abrir_guia()
        centro = dashboard._bienvenida_dashboard
        centro._mostrar_modulo("metodos")
        centro._operacion_var.set("Método de Bisección")
        centro._actualizar_boton_tutorial()
        centro.comenzar()
        self.assertTrue(dashboard._recorrido_activo)
        dashboard.volver_al_inicio()
        volver.assert_not_called()
        dashboard.salir_recorrido()
        self.assertFalse(dashboard._recorrido_activo)
        dashboard.desregistrar_fuentes()

    def test_anterior_y_cierre_x_restauran_el_dashboard(self):
        from core.ui.dashboard import Dashboard

        class Audio:
            musica_habilitada = True
            efectos_habilitados = True

            def __init__(self):
                self.detenciones = 0
                self.inicios = 0

            def registrar_control_sonido(self, *_argumentos):
                pass

            def detener_musica_lobby(self):
                self.detenciones += 1

            def iniciar_musica_lobby(self):
                self.inicios += 1

        audio = Audio()
        dashboard = Dashboard(self.root, audio)
        dashboard.iniciar_recorrido()
        dashboard.abrir_metodos_numericos()
        self.assertEqual(audio.detenciones, 1)
        dashboard.recorrido_anterior()
        self.assertTrue(self.root.winfo_exists())
        self.assertEqual(self.root.state(), "normal")
        self.assertEqual(dashboard._recorrido_estado, "tarjeta")
        self.assertIsNone(dashboard.ventana_activa)
        self.assertEqual(audio.inicios, 1)

        dashboard.abrir_metodos_numericos()
        vista = dashboard.ventana_activa
        self.assertEqual(audio.detenciones, 2)
        vista.volver()
        self.assertFalse(dashboard._recorrido_activo)
        self.assertEqual(self.root.state(), "normal")
        self.assertIsNone(dashboard._recorrido_panel)
        self.assertEqual(audio.inicios, 2)
        dashboard.desregistrar_fuentes()


class InicioAjustesTests(_ConTk):
    def test_controles_bajados_logo_y_credito_del_profesor_reposicionados(self):
        from core.ui.vista_inicio import VistaInicio

        class Audio:
            musica_habilitada = True
            efectos_habilitados = True
            volumen_musica = 0.5
            volumen_efectos = 0.45

            def iniciar_musica_lobby(self):
                pass

            def establecer_musica_habilitada(self, _habilitada):
                pass

            def establecer_efectos_habilitados(self, _habilitados):
                pass

            def establecer_volumen_musica(self, _volumen):
                pass

            def establecer_volumen_efectos(self, _volumen):
                pass

            def reproducir_efecto(self, _nombre):
                pass

        self.root.geometry("980x780+-4000+-4000")
        self.root.update()
        vista = VistaInicio(self.root, Audio(), lambda: None)
        self.root.update()
        ancho = vista.contenido.winfo_width()
        alto = vista.contenido.winfo_height()
        vista._reorganizar_contenido(ancho, alto)

        musica = vista.controles_audio["musica"]
        barra_musica = vista.controles_volumen["musica"]
        self.assertGreater(musica["x"], ancho / 2)
        self.assertAlmostEqual(musica["y"], int(alto * 0.10))
        self.assertEqual(barra_musica["y"], musica["y"] + 27)
        self.assertAlmostEqual(
            vista.contenido.coords(vista.logo_uam_item)[1], alto * 0.815, delta=1
        )
        self.assertAlmostEqual(
            vista.contenido.coords(vista.profesor_item)[0],
            vista.contenido.coords(vista.logo_uam_item)[0],
            delta=1,
        )
        self.assertGreater(
            vista.contenido.coords(vista.profesor_item)[1],
            vista.contenido.coords(vista.logo_uam_item)[1],
        )
        self.assertIn(
            "Argüello Martinez",
            vista.contenido.itemcget(vista.profesor_nombre_item, "text"),
        )
        self.assertAlmostEqual(
            vista.contenido.coords(vista.profesor_nombre_item)[0],
            vista.contenido.coords(vista.facultad_item)[0],
            delta=1,
        )
        self.assertEqual(
            vista.contenido.itemcget(vista.profesor_fondo_item, "fill"),
            "#c8c8c8",
        )
        self.assertEqual(
            vista.contenido.itemcget(vista.profesor_fondo_item, "outline"),
            "#fe0000",
        )
        self.assertGreater(
            vista.contenido.coords(vista.profesor_nombre_item)[0],
            vista.contenido.coords(vista.profesor_item)[0],
        )
        self.assertGreater(
            vista.contenido.coords(vista.profesor_item)[1],
            vista.contenido.coords(vista.facultad_item)[1],
        )
        self.assertGreaterEqual(vista.profesor_photo.width(), 64)
        vista.frame.destroy()


class AudioPreferenciasTests(unittest.TestCase):
    def test_volumen_configurable_se_aplica_a_musica_y_efectos(self):
        from core.ui.audio_manager import AudioManager

        audio = AudioManager.__new__(AudioManager)
        audio.disponible = True
        audio._pygame = mock.Mock()
        sonido = mock.Mock()
        audio._efectos = {"calcular": sonido}

        audio.establecer_volumen_musica(0.3)
        audio.establecer_volumen_efectos(0.4)

        audio._pygame.mixer.music.set_volume.assert_called_once_with(0.3)
        sonido.set_volume.assert_called_once_with(0.4)
        self.assertEqual(audio.volumen_musica, 0.3)
        self.assertEqual(audio.volumen_efectos, 0.4)

    def test_efectos_se_cargan_al_45_por_ciento_de_volumen(self):
        from core.ui.audio_manager import AudioManager

        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "CalcularAct.mp3"
            ruta.touch()
            sonido = mock.Mock()
            audio = AudioManager.__new__(AudioManager)
            audio.carpeta_audio = Path(directorio)
            audio._pygame = mock.Mock()
            audio._pygame.mixer.Sound.return_value = sonido
            audio._efectos = {}
            audio.volumen_efectos = 0.45

            audio._cargar_efectos()

        sonido.set_volume.assert_called_once_with(0.45)
        self.assertIs(audio._efectos["calcular"], sonido)

    def test_efectos_silenciados_no_se_reproducen(self):
        from core.ui.audio_manager import AudioManager

        audio = AudioManager.__new__(AudioManager)
        audio.disponible = True
        audio.efectos_habilitados = True
        sonido = mock.Mock()
        audio._efectos = {"calcular": sonido}
        audio._ultimo_hover = 0.0
        audio.reproducir_efecto("calcular")
        audio.establecer_efectos_habilitados(False)
        audio.reproducir_efecto("calcular")
        self.assertEqual(sonido.play.call_count, 1)


if __name__ == "__main__":
    unittest.main()
