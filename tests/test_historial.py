"""Historial de ejercicios: base SQLite, guardado automático y carga por módulo."""

import sqlite3
import unittest
from contextlib import closing
from unittest import mock

from core import historial
from core.ui import preferencias
import test_ux_navegacion as _base

MODULO = "Sistemas de Ecuaciones"


def _datos(*valores, **otros):
    return {"operacion": "Sistema (Ax = b)", "A": [list(valores)], **otros}


class _Activo:
    """Activa el guardado solo durante la prueba."""

    def setUp(self):
        super().setUp()
        historial.activar()
        self.addCleanup(historial.activar, False)


class BaseHistorialTests(_Activo, _base._ConfigTemporal):
    def _guardar(self, datos, resultado="x = 1", modulo=MODULO):
        return historial.guardar(modulo, "Gauss-Jordan · 1×2", datos, resultado)

    def test_guardar_listar_y_borrar(self):
        self.assertTrue(self._guardar(_datos("1", "2")))
        (ejercicio,) = historial.listar(MODULO)
        self.assertEqual(ejercicio["datos"], _datos("1", "2"))
        self.assertEqual(ejercicio["resultado"], "x = 1")
        self.assertTrue(historial.borrar(ejercicio["id"]))
        self.assertFalse(historial.borrar(ejercicio["id"]))
        self.assertEqual(historial.listar(), [])

    def test_el_repetido_no_se_duplica_y_sube_al_principio(self):
        self._guardar(_datos("0.5", "2", formato="Fracciones"))
        self._guardar(_datos("7", "8"))
        # Mismos valores escritos de otra forma y con otro formato de salida.
        self._guardar(_datos(" 1/2", "2.0", formato="Decimales"), "nuevo")
        ejercicios = historial.listar(MODULO)
        self.assertEqual(len(ejercicios), 2)
        self.assertEqual(ejercicios[0]["resultado"], "nuevo")
        self.assertEqual(ejercicios[0]["datos"]["formato"], "Decimales")

    def test_al_resolver_de_nuevo_conserva_el_nombre(self):
        historial.guardar(MODULO, "Ej. 12 · Gauss-Jordan", _datos("1"), "x = 1")
        self._guardar(_datos("1"), "x = 2")
        (ejercicio,) = historial.listar(MODULO)
        self.assertEqual(ejercicio["tipo"], "Ej. 12 · Gauss-Jordan")
        self.assertEqual(ejercicio["resultado"], "x = 2")

    def test_son_distintos_si_cambia_dato_metodo_o_modulo(self):
        base = _datos("1", "2", metodo="Gauss-Jordan")
        for datos, modulo in (
            (base, MODULO),
            (_datos("1", "3", metodo="Gauss-Jordan"), MODULO),
            (_datos("1", "2", metodo="Regla de Cramer"), MODULO),
            (base, "Determinantes"),
        ):
            self._guardar(datos, modulo=modulo)
        self.assertEqual(historial.contar(), 4)
        self.assertEqual(historial.contar(MODULO), 3)

    def test_huella_resiste_textos_que_no_son_numeros_normales(self):
        valores = ("1/0", "1e999999999", "x^2 - 1", "", "−3", "9" * 500, "1.5/2")
        huellas = {historial.calcular_huella(MODULO, _datos(v)) for v in valores}
        self.assertEqual(len(huellas), len(valores))
        self.assertEqual(
            historial.calcular_huella(MODULO, _datos("−3")),
            historial.calcular_huella(MODULO, _datos("-3")),
        )

    def test_limite_por_modulo_borra_los_mas_viejos(self):
        self._guardar(_datos("99"), modulo="Determinantes")
        with mock.patch.object(historial, "MAXIMO_POR_MODULO", 3):
            for numero in range(5):
                self._guardar(_datos(str(numero)))
        guardados = [e["datos"]["A"][0][0] for e in historial.listar(MODULO)]
        self.assertEqual(guardados, ["4", "3", "2"])
        self.assertEqual(historial.contar("Determinantes"), 1)

    def test_listar_por_partes_y_borrar_todo_de_un_modulo(self):
        for numero in range(35):
            self._guardar(_datos(str(numero)))
        self._guardar(_datos("1"), modulo="Determinantes")
        self.assertEqual(len(historial.listar(MODULO)), 30)
        self.assertEqual(len(historial.listar(MODULO, 60)), 35)
        self.assertTrue(historial.borrar_todo(MODULO))
        self.assertEqual(historial.contar(), 1)

    def test_archivo_danado_se_aparta_y_se_sigue_guardando(self):
        ruta = historial.ruta_base()
        ruta.write_bytes(b"esto no es sqlite" * 200)
        with self.assertLogs("heyalgb.historial", level="WARNING"):
            self.assertTrue(self._guardar(_datos("1")))
        self.assertEqual(historial.contar(), 1)
        self.assertEqual(len(list(ruta.parent.glob("historial-danado-*.db"))), 1)

    def test_base_bloqueada_o_mas_nueva_no_lanza_errores(self):
        self._guardar(_datos("1"))
        with closing(sqlite3.connect(historial.ruta_base())) as conexion:
            conexion.execute("BEGIN EXCLUSIVE")
            with self.assertLogs("heyalgb.historial", level="WARNING"):
                self.assertFalse(self._guardar(_datos("2")))
            conexion.rollback()
            conexion.execute("PRAGMA user_version = 99")
        with self.assertLogs("heyalgb.historial", level="WARNING"):
            self.assertFalse(self._guardar(_datos("2")))
            self.assertEqual(historial.listar(), [])
        self.assertTrue(historial.ruta_base().exists())

    def test_guardado_se_puede_desactivar_y_por_defecto_no_escribe(self):
        self.assertTrue(historial.guardado_habilitado())
        preferencias.guardar(historial_habilitado=False)
        self.assertFalse(historial.guardado_habilitado())
        preferencias.guardar(historial_habilitado=True)
        historial.activar(False)  # Pruebas y vistas sueltas.
        self.assertFalse(historial.guardado_habilitado())


class ModulosHistorialTests(_Activo, _base._ConTk):
    def _abrir(self, clase, *argumentos):
        self.root.withdraw()
        vista = clase(*(argumentos or (self.root,)))
        vista.geometry("+-4000+-4000")
        self.root.update()
        return vista

    def _ciclo(self, vista, calcular, vaciar, resultado, tipo=None):
        """Resolver → guardar → vaciar → cargar (sin calcular) → resolver igual."""
        from core.ui.historial_modulos import adaptador_de
        from core.ui.historial_ui import cargar_ejercicio

        adaptador = adaptador_de(vista)
        calcular()
        ejercicios = historial.listar(adaptador.modulo)
        self.assertTrue(ejercicios, "no se guardó")
        ejercicio = ejercicios[0]
        cantidad = len(ejercicios)
        self.assertIn(resultado, ejercicio["resultado"])
        if tipo is not None:
            self.assertEqual(ejercicio["tipo"], tipo)
        operacion = ejercicio["datos"]["operacion"]
        consola = adaptador.consola(vista, operacion)
        salida = consola.get("1.0", "end-1c")
        vaciar()
        with mock.patch("core.ui.historial_ui.messagebox.askyesno", return_value=True):
            self.assertTrue(cargar_ejercicio(vista, ejercicio))
        # Cargar llena los mismos datos y no resuelve ni guarda.
        consola = adaptador.consola(vista, operacion)
        self.assertTrue(
            consola.get("1.0", "end").startswith("Ejercicio cargado del historial")
        )
        self.assertEqual(adaptador.leer(vista, operacion), ejercicio["datos"])
        self.assertEqual(historial.listar(adaptador.modulo)[0]["fecha"], ejercicio["fecha"])
        calcular()
        self.assertEqual(consola.get("1.0", "end-1c"), salida)
        self.assertEqual(historial.contar(adaptador.modulo), cantidad)
        return ejercicio

    @staticmethod
    def _poner(entradas, valores):
        from core.ui.navegacion import rellenar

        rellenar(entradas, valores)

    @staticmethod
    def _campo(entrada, valor):
        from core.ui.navegacion import escribir_campo

        escribir_campo(entrada, valor)

    def test_sistemas(self):
        from core.ui.vista_sistemas import VistaSistemas

        v = self._abrir(VistaSistemas)

        def llenar(A, b, metodo="Gauss-Jordan"):
            self._campo(v.entry_filas, str(len(A)))
            self._campo(v.entry_columnas, str(len(A[0])))
            v.generar_cuadricula()
            self._poner(v.entries_A, A)
            self._poner([v.entries_b], [b])
            v.selector_metodo_sistema.set(metodo)

        def vaciar():
            llenar([["9"] * 4] * 4, ["9"] * 4)
            v.selector_formato.set("Decimales")

        llenar([["1", "2"], ["3", "4"]], ["5", "6"], "Regla de Cramer")
        self._ciclo(v, v.ejecutar_calculo, vaciar, "x = -4, y = 9/2", "Regla de Cramer · 2×2")
        llenar([["1", "2"], ["2", "4"]], ["1", "2"])
        self._ciclo(v, v.ejecutar_calculo, vaciar, "Infinitas soluciones · variables libres: y")
        llenar([["1", "2"], ["2", "4"]], ["1", "3"], "Factorización LU")
        self._ciclo(v, v.ejecutar_calculo, vaciar, "Sin solución")
        v.modo_actual.set("Independencia Lineal")
        v.cambiar_modo("Independencia Lineal")
        self._poner(v.entries_A, [["1", "2"], ["2", "4"]])

        def otro_modo():
            v.modo_actual.set("Sistema (Ax = b)")
            v.cambiar_modo("Sistema (Ax = b)")

        self._ciclo(v, v.ejecutar_calculo, otro_modo, "dependientes", "Independencia · 2 vectores")
        # Un error no se guarda.
        antes = historial.contar()
        v.generar_cuadricula()
        v.ejecutar_calculo()
        self.assertEqual(historial.contar(), antes)
        v.al_cerrar()

    def test_matrices(self):
        from core.ui.vista_matriz import VistaMatriz

        v = self._abrir(VistaMatriz)

        def llenar(metodo, matriz, variables, con_b=False):
            v.opcion_metodo.set(metodo)
            v.al_cambiar_metodo(metodo)
            v.incluir_b_variable.set(con_b)
            self._campo(v.entry_m, str(len(matriz)))
            self._campo(v.entry_n, str(variables))
            v.generar_cuadricula_matriz()
            self._poner(v.matriz_entries, matriz)

        def vaciar():
            llenar("Gauss", [["9"] * 5] * 4, 4)

        for metodo in ("Método Escalonado", "Gauss", "Gauss-Jordan"):
            llenar(metodo, [["1", "2", "5"], ["3", "4", "6"]], 2)
            self._ciclo(v, v.accion_resolver, vaciar, "x1 = -4, x2 = 9/2", f"{metodo} · 2×2")
        pura = "Matriz pura (A⁻¹)"
        llenar(pura, [["1", "2"], ["3", "4"]], 2)
        self._ciclo(v, v.accion_resolver, vaciar, "det(A) = -2", "Inversa · 2×2")
        llenar(pura, [["1", "2", "5"], ["3", "4", "6"]], 2, True)
        self._ciclo(v, v.accion_resolver, vaciar, "x1 = -4, x2 = 9/2", "Ax = b con A⁻¹ · 2×2")
        llenar(pura, [["1", "2"], ["2", "4"]], 2)
        self._ciclo(v, v.accion_resolver, vaciar, "no tiene inversa")
        v.al_cerrar()

    def test_operaciones_entre_matrices(self):
        from core.ui.vista_operaciones_matrices import VistaOperacionesMatrices

        v = self._abrir(VistaOperacionesMatrices)

        def llenar(operacion, usar, coeficientes=()):
            self._campo(v.entrada_filas, "1")
            self._campo(v.entrada_columnas, "2")
            self._campo(v.entrada_cantidad, "3")
            v.menu_operacion.set(operacion)
            v.generar_matrices()
            for variable in v.variables_uso:
                variable.set(True)
            v._actualizar_coeficientes()
            for matriz, valores in zip(v.entradas_matrices, ("12", "34", "56")):
                self._poner(matriz, [list(valores)])
            for entrada, valor in zip(v.entradas_coeficientes, coeficientes):
                self._campo(entrada, valor)
            for nombre, variable in zip("ABC", v.variables_uso):
                variable.set(nombre in usar)
            v._actualizar_coeficientes()

        def vaciar():
            llenar("Suma", "B")
            self._campo(v.entrada_filas, "4")
            v.generar_matrices()

        llenar("Resta", "AC")
        self._ciclo(v, v.calcular, vaciar, "[ -4 -4 ]", "Resta · A - C")
        llenar("Combinación lineal", "AB", ("2", "-1", "7"))
        self._ciclo(v, v.calcular, vaciar, "[ -1 0 ]", "Combinación · 2A - B")
        v.al_cerrar()

    def test_determinantes(self):
        from core.ui.vista_determinantes import VistaDeterminantes

        v = self._abrir(VistaDeterminantes)

        def llenar(matriz, metodo):
            self._campo(v.entrada_orden, str(len(matriz)))
            v.generar_matriz()
            self._poner(v.entradas_matriz, matriz)
            v.menu_metodo.set(metodo)

        matriz = [["2", "-1", "0"], ["1", "3", "2"], ["0", "1", "4"]]
        for metodo in ("Automático", "Regla de Sarrus", "Cofactores", "LU / Triangulación"):
            with self.subTest(metodo=metodo):
                llenar(matriz, metodo)
                self._ciclo(
                    v, v.calcular, lambda: llenar([["9"] * 5] * 5, "Cofactores"),
                    "det(A) = 24", f"{metodo} · 3×3",
                )
        v.al_cerrar()

    def test_vectores(self):
        from core.ui.vista_vector import VistaVector

        v = self._abrir(VistaVector)
        filas2 = [["1", "2"], ["3", "4"]]
        casos = (
            ("Suma", "R2"), ("Resta", "R2"), ("Producto punto", "R2"),
            ("Multiplicación por escalar", "R2"), ("Magnitud de u", "R2"),
            ("Normalizar v", "R2"), ("Ángulo entre u y v", "R2"),
            ("Proyección de u sobre v", "R2"), ("Distancia entre u y v", "R2"),
            ("Combinación lineal", "2 vectores"), ("Independencia lineal", "2 vectores"),
            ("Vectores a matriz", "R2"), ("Descomponer matriz en vectores", "2×2"),
            ("Matriz a ecuación vectorial", "2×2"), ("Sistema a ecuación vectorial", "2×2"),
        )
        for operacion, detalle in casos:
            with self.subTest(operacion=operacion):
                self._campo(v.entry_dimension, "2")
                self._campo(v.entry_dimension_secundaria, "2")
                v.opcion_operacion.set(operacion)
                v.cambiar_operacion(operacion)
                self._poner(v.vector_entries, filas2)
                self._poner(v.matriz_entries, filas2)
                self._poner([v.vector_b_entries], [["5", "6"]])
                self._campo(v.entry_escalar, "3")

                def vaciar():
                    self._campo(v.entry_dimension, "4")
                    v.opcion_operacion.set("Magnitud de u")
                    v.cambiar_operacion("Magnitud de u")

                ejercicio = self._ciclo(
                    v, v.accion_calcular, vaciar, "", f"{operacion} · {detalle}"
                )
                self.assertTrue(ejercicio["resultado"])
        v.al_cerrar()

    def test_ecuaciones_matriciales(self):
        from core.ui.vista_matricial import VistaMatricial

        v = self._abrir(VistaMatricial)
        operaciones = (
            "A × u", "A(u + v)", "A(u + v + ...)", "u + v", "c(u)", "A(cu)",
            "A(u + v) = Au + Av", "A(cu) = c(Au)", "Mostrar columnas de A",
            "Sistema a ecuación vectorial", "Transpuesta de A",
            "Matriz por escalar (cA)", "Inversa de una Matriz", "Resolver Ax = b",
        )

        def preparar(operacion, n="2", cantidad="2"):
            for entrada in (v.entry_filas, v.entry_columnas, v.entry_dimension_vector):
                self._campo(entrada, n)
            self._campo(v.entry_cantidad_vectores, cantidad)
            v.menu_operacion.set(operacion)
            v.cambiar_operacion(operacion)
            v.generar_datos()

        def vaciar():
            preparar("u + v", "4")

        for operacion in operaciones:
            with self.subTest(operacion=operacion):
                preparar(operacion)
                self._poner(v.matriz_entries, [["1", "2"], ["3", "4"]])
                self._poner(v.vector_entries, [["1", "2"], ["3", "4"]])
                self._poner([v.vector_b_entries], [["5", "6"]])
                self._campo(v.entry_escalar, "3")
                ejercicio = self._ciclo(v, v.accion_calcular, vaciar, "")
                self.assertTrue(ejercicio["resultado"])
        nombre = "Ej. 57 · matrices 2×4"
        with mock.patch("core.ui.navegacion.messagebox.askyesno", return_value=True):
            v.seleccionar_ejemplo(nombre)
        self._ciclo(v, v.accion_calcular, vaciar, "[", "Banco · 2A + B, A - 3B")
        # La combinación se guarda al calcular con los escalares, no antes.
        antes = historial.contar()
        preparar("Combinación lineal")
        self._poner(v.vector_entries, [["1", "2"], ["3", "4"]])
        v.accion_calcular()
        self.assertEqual(historial.contar(), antes)
        dialogo = [h for h in v.winfo_children() if h.winfo_class() == "Toplevel"][-1]
        from core.ui.ctk_compat import ctk

        for hijo, valor in zip(
            [h for h in dialogo.winfo_children() if isinstance(h, ctk.CTkEntry)], ("2", "3")
        ):
            self._campo(hijo, valor)
        next(h for h in dialogo.winfo_children() if isinstance(h, ctk.CTkButton)).invoke()
        self.assertEqual(historial.contar(), antes + 1)
        self.assertEqual(historial.listar()[0]["datos"]["escalares"], ["2", "3"])
        v.al_cerrar()

    def test_limites_y_sistemas_numericos(self):
        from core.ui.vista_limites import VistaLimites
        from core.ui.vista_numerica import VistaSistemasNumericos

        v = self._abrir(VistaLimites)
        self._campo(v.entry_fx, "abs(x)/x")
        self._campo(v.entry_c, "0")
        v.direccion_var.set("derecha")

        def vaciar():
            self._campo(v.entry_fx, "x")
            self._campo(v.entry_c, "7")
            v.direccion_var.set("bilateral")

        self._ciclo(v, v.ejecutar_calculo, vaciar, "≈ 1", "x → 0⁺ · abs(x)/x")
        antes = historial.contar()
        self._campo(v.entry_fx, "log(")
        v.ejecutar_calculo()
        self.assertEqual(historial.contar(), antes)
        v.al_cerrar()

        v = self._abrir(VistaSistemasNumericos)
        self._campo(v.entry_decimal, "45.75")
        v.selector_destino.set("Binario")
        self._ciclo(
            v, v.ejecutar_decimal_a_base, lambda: v.selector_destino.set("Octal"),
            "101101.11", "Decimal → Binario · 45.75",
        )
        self._campo(v.entry_origen, "1F")
        v.selector_origen.set("Hexadecimal")
        self._ciclo(
            v, v.ejecutar_base_a_decimal, lambda: self._campo(v.entry_origen, ""),
            "31", "Hexadecimal → Decimal · 1F",
        )
        self._campo(v.entry_numero_romano, "1994")
        v.selector_modo_romano.set("Arábigo → Romano")
        self._ciclo(
            v, v.ejecutar_conversion_romana, lambda: self._campo(v.entry_numero_romano, ""),
            "MCMXCIV", "Arábigo → Romano · 1994",
        )
        v.al_cerrar()

    def test_metodos_numericos(self):
        from core.ui.vista_metodos_numericos import VistaMetodosNumericos

        v = self._abrir(VistaMetodosNumericos)

        def preparar(panel, metodo=None, **campos):
            v.cambiar_operacion(panel)
            p = v._paneles[panel]
            if metodo:
                p.metodo_var.set(metodo)
                p._cambiar_metodo()
            p.funcion_var.set("x^3 - x - 2")
            for clave, valor in campos.items():
                self._campo(p.entradas[clave], valor)
            return p

        def vaciar_de(p):
            def vaciar():
                p.funcion_var.set("x")
                for entrada in p.entradas.values():
                    self._campo(entrada, "9")
                v.cambiar_operacion("Análisis de Errores")
            return vaciar

        raiz = "x ≈ 1.52"
        for panel, metodo, nombre, campos in (
            ("Método de Bisección", None, "Bisección", dict(a="1", b="2", tolerancia="1e-6")),
            ("Método Regula Falsi", None, "Regula Falsi",
             dict(a="1", b="2", tolerancia="1e-5", max_iteraciones="100")),
            ("Métodos Abiertos", "newton", "Newton-Raphson",
             dict(x0="1.5", tolerancia="1e-8", max_iteraciones="50")),
            ("Métodos Abiertos", "secante", "Secante",
             dict(x0="1", x1="2", tolerancia="1e-8", max_iteraciones="50")),
        ):
            with self.subTest(nombre=nombre):
                p = preparar(panel, metodo, **campos)
                self._ciclo(v, p.resolver, vaciar_de(p), raiz, f"{nombre} · x^3 - x - 2")
        p = preparar(
            "Métodos Abiertos", "newton", x0="1", tolerancia="1e-8", max_iteraciones="50"
        )
        antes = historial.contar()
        p.funcion_var.set("x^2 + 1")  # Detención preventiva: no es un cálculo.
        p.resolver()
        self.assertEqual(historial.contar(), antes)

        v.cambiar_operacion("Análisis de Errores")
        e = v._paneles["Análisis de Errores"]

        def cambiar():
            for nombre in ("aproximado", "exacto", "funcion", "x", "delta_x", "valor", "k"):
                self._campo(getattr(e, f"campo_{nombre}"), "9")
            e.entrada_matriz.delete("1.0", "end")

        for calcular, tipo, resultado in (
            (e.calcular_errores, "Errores", "Error absoluto"),
            (e.calcular_propagacion, "Propagación · x^2", "Δy"),
            (e.calcular_redondeo, "Truncamiento y redondeo", "3.141"),
            (e.calcular_verificacion, "Comparar inversas · 2×2", "condición: 3"),
        ):
            with self.subTest(tipo=tipo):
                self._campo(e.campo_aproximado, "3.14")
                self._campo(e.campo_exacto, "3.14159265")
                self._campo(e.campo_funcion, "x^2")
                self._campo(e.campo_x, "2")
                self._campo(e.campo_delta_x, "0.01")
                self._campo(e.campo_valor, "3.14159265")
                self._campo(e.campo_k, "3")
                e.entrada_matriz.delete("1.0", "end")
                e.entrada_matriz.insert("1.0", "2 1\n1 2")
                self._ciclo(v, calcular, cambiar, resultado, tipo)
        v.al_cerrar()

    def test_intercambio_flujo_y_particiones(self):
        from core.ui.particiones_gui import VistaParticiones
        from core.ui.vista_flujo_red import VistaFlujoRed
        from core.ui.vista_intercambio import VistaIntercambio

        v = self._abrir(VistaIntercambio)

        def intercambio(modelo, n="2"):
            self._campo(v.entry_dimension, n)
            v.menu_modelo.set(modelo)
            v.generar_datos()

        for modelo in ("Modelo abierto", "Modelo cerrado"):
            with self.subTest(modelo=modelo):
                intercambio(modelo)
                self._poner(v.matriz_entries, [["0.2", "0.1"], ["0.3", "0.4"]])
                self._poner([v.demanda_entries], [["10", "20"]])
                self._poner([v.consumo_entries], [["0.1", "0.1"]])
                self._poner([v.ingreso_entries], [["0.2", "0.1"]])
                self._ciclo(
                    v, v.calcular, lambda: intercambio("Modelo abierto", "3"),
                    "X = [", f"{modelo} · 2 sectores",
                )
        v.al_cerrar()

        v = self._abrir(VistaFlujoRed)
        self._poner([v.balance_entries], [["-5", "0", "5"]])

        def otra_red():
            self._campo(v.entry_nodos, "2")
            self._campo(v.entry_ramas, "4")
            v.generar_datos()

        self._ciclo(v, v.calcular, otra_red, "soluciones", "3 nodos · 3 ramas")
        v.al_cerrar()

        v = self._abrir(VistaParticiones)

        def particiones(operacion, valores):
            v.menu_operacion.set(operacion)
            self._campo(v.entrada_cantidad, "2")
            v.generar_datos()
            for nombre in "AB":
                if nombre in v.entradas:
                    self._poner(v.entradas[nombre], valores)

        for operacion in VistaParticiones.OPERACIONES:
            with self.subTest(operacion=operacion):
                particiones(operacion, [["1", "2"], ["0", "4"]])
                self._campo(v.controles["B"]["coeficiente"], "3")
                self._ciclo(
                    v, v.calcular, lambda: particiones("Suma por bloques", [["9"] * 2] * 2), "["
                )
        v.al_cerrar()


class VentanaHistorialTests(_Activo, _base._ConTk):
    def _sistemas(self):
        from core.ui.vista_sistemas import VistaSistemas

        self.root.withdraw()
        v = VistaSistemas(self.root)
        v.geometry("+-4000+-4000")
        self.root.update()
        return v

    def _abrir_historial(self, vista):
        vista._barra_navegacion.boton_historial.invoke()
        ventana = vista._ventana_historial
        ventana.geometry("+-4000+-4000")
        self.root.update()
        return ventana

    def _resolver(self, v, valor):
        from core.ui.navegacion import rellenar

        v.cargar_ejemplo()
        rellenar([v.entries_b], [[valor, "6"]])
        v.ejecutar_calculo()

    def test_cada_ventana_de_calculo_tiene_su_adaptador(self):
        import importlib
        import inspect

        from core.ui.historial_modulos import ADAPTADORES

        modulos = [
            "sistemas", "matriz", "operaciones_matrices", "determinantes", "vector",
            "matricial", "limites", "numerica", "metodos_numericos", "intercambio",
            "flujo_red",
        ]
        clases = {}
        for nombre in [f"vista_{m}" for m in modulos] + ["particiones_gui"]:
            modulo = importlib.import_module(f"core.ui.{nombre}")
            if "instalar_navegacion(" in inspect.getsource(modulo):
                clases.update(inspect.getmembers(modulo, inspect.isclass))
        self.assertEqual(set(ADAPTADORES) - set(clases), set())
        nombres = [a.modulo for a in ADAPTADORES.values()]
        self.assertEqual(len(set(nombres)), len(nombres))

    def test_lista_ver_mas_borrar_e_interruptor(self):
        from core.ui.historial_modulos import ADAPTADORES

        v = self._sistemas()
        h = self._abrir_historial(v)
        self.assertEqual(h.boton_borrar_todo.cget("state"), "disabled")
        self.assertEqual(h.boton_mas.cget("state"), "disabled")
        for numero in range(32):
            historial.guardar(MODULO, f"t{numero}", _datos(str(numero)), "r")
        historial.guardar("Determinantes", "otro", _datos("1"), "r")
        h.actualizar()
        self.assertEqual(h.etiqueta_cantidad.cget("text"), "Mostrando 30 de 32")
        h.boton_mas.invoke()
        self.assertEqual(h.etiqueta_cantidad.cget("text"), "Mostrando 32 de 32")
        self.assertEqual(h.boton_mas.cget("state"), "disabled")
        h.borrar(historial.listar(MODULO)[0])
        self.assertEqual(historial.contar(MODULO), 31)
        h.menu_filtro.set("Todos los módulos")
        h._al_cambiar_filtro()
        self.assertEqual(h.etiqueta_cantidad.cget("text"), "Mostrando 30 de 32")
        h.menu_filtro.set("Este módulo")
        h._al_cambiar_filtro()
        with mock.patch("core.ui.historial_ui.messagebox.askyesno", return_value=False):
            h.borrar_todo()
        self.assertEqual(historial.contar(MODULO), 31)
        with mock.patch("core.ui.historial_ui.messagebox.askyesno", return_value=True):
            h.borrar_todo()
        self.assertEqual(historial.contar(MODULO), 0)
        self.assertEqual(historial.contar("Determinantes"), 1)
        h.interruptor.toggle()
        self.assertFalse(preferencias.cargar()["historial_habilitado"])
        h.cerrar()
        self._resolver(v, "5")
        self.assertEqual(historial.contar(MODULO), 0)
        self.assertIn("SOLUCIÓN ÚNICA", v.texto_resultado.get("1.0", "end"))
        v.al_cerrar()

    def test_cargar_pregunta_solo_si_se_perderian_datos(self):
        from core.ui.navegacion import rellenar

        v = self._sistemas()
        with mock.patch("core.ui.navegacion.messagebox.askyesno", return_value=True):
            self._resolver(v, "5")
            self._resolver(v, "7")
        viejo = historial.listar(MODULO)[1]
        with mock.patch("core.ui.historial_ui.messagebox.askyesno") as preguntar:
            # Lo que está en pantalla ya se guardó: no se pierde.
            h = self._abrir_historial(v)
            self.assertTrue(h.cargar(viejo))
            preguntar.assert_not_called()
            self.assertEqual(v.entries_b[0].get(), "5")
            self.assertFalse(h.winfo_exists())
            self.assertFalse(v._guardia_cambios.modificada)
            rellenar([v.entries_b], [["123", "456"]])
            preguntar.return_value = False
            h = self._abrir_historial(v)
            self.assertFalse(h.cargar(viejo))
            preguntar.assert_called_once()
            self.assertEqual(v.entries_b[0].get(), "123")
            h.cerrar()
        v.al_cerrar()

    def test_valores_iniciales_no_preguntan(self):
        from core.ui.historial_ui import cargar_ejercicio
        from core.ui.vista_metodos_numericos import VistaMetodosNumericos

        self.root.withdraw()
        v = VistaMetodosNumericos(self.root)
        v.geometry("+-4000+-4000")
        datos = {"operacion": "Secante", "funcion": "x-1", "x0": "0", "x1": "3",
                 "tolerancia": "1e-3", "max_iteraciones": "9"}
        with mock.patch("core.ui.historial_ui.messagebox.askyesno") as preguntar:
            self.assertTrue(cargar_ejercicio(v, {"tipo": "Secante", "datos": datos}))
            preguntar.assert_not_called()
            v._paneles["Métodos Abiertos"].funcion_var.set("cos(x)")
            preguntar.return_value = False
            self.assertFalse(cargar_ejercicio(v, {"tipo": "Secante", "datos": datos}))
            preguntar.assert_called_once()
        v.al_cerrar()

    def test_registro_ilegible_avisa_y_no_rompe(self):
        from core.ui.historial_ui import cargar_ejercicio

        v = self._sistemas()
        with mock.patch("core.ui.historial_ui.messagebox.showerror") as avisar:
            with self.assertLogs("heyalgb.historial", level="ERROR"):
                self.assertFalse(
                    cargar_ejercicio(v, {"id": 1, "tipo": "t", "datos": {"operacion": "?"}})
                )
            avisar.assert_called_once()
        v.al_cerrar()

    def test_un_fallo_al_guardar_no_afecta_el_calculo(self):
        v = self._sistemas()
        with mock.patch("core.ui.historial_ui.historial.guardar", side_effect=RuntimeError):
            with self.assertLogs("heyalgb.historial", level="ERROR"):
                self._resolver(v, "5")
        self.assertIn("SOLUCIÓN ÚNICA", v.texto_resultado.get("1.0", "end"))
        v.al_cerrar()

    def test_durante_el_recorrido_no_guarda_ni_abre(self):
        from core.ui.historial_ui import abrir_historial

        v = self._sistemas()
        v._recorrido = mock.Mock()
        self._resolver(v, "5")
        self.assertEqual(historial.contar(), 0)
        with mock.patch("core.ui.historial_ui.messagebox.showinfo") as avisar:
            self.assertIsNone(abrir_historial(v))
            avisar.assert_called_once()
        v._recorrido = None
        v.al_cerrar()

    def test_ventana_modal_recupera_el_control(self):
        from core.ui.particiones_gui import VistaParticiones

        self.root.withdraw()
        v = VistaParticiones(self.root)
        v.geometry("+-4000+-4000")
        self.root.update()
        h = self._abrir_historial(v)
        self.root.after(200, self.root.quit)
        self.root.mainloop()
        self.assertIs(v.grab_current(), h)
        h.cerrar()
        self.assertIs(v.grab_current(), v)
        v.al_cerrar()

    def test_cargar_desde_otro_modulo_abre_el_correcto(self):
        from core.ui.dashboard import Dashboard
        from core.ui.vista_determinantes import VistaDeterminantes
        from core.ui.vista_flujo_red import VistaFlujoRed

        dashboard = Dashboard(self.root)
        self.root.update()
        historial.guardar(
            "Determinantes", "LU · 2×2",
            {"operacion": "Cofactores", "matriz": [["1", "2"], ["3", "4"]],
             "formato": "Decimales"}, "det(A) = -2",
        )
        historial.guardar(
            "Flujo de Red", "2 nodos · 1 ramas",
            {"operacion": "Flujo de Red", "ramas": [["1", "2"]],
             "balances": ["5", "-5"], "formato": "Decimales"}, "f1 = 5",
        )
        flujo, determinante = historial.listar()
        dashboard.abrir_sistemas()
        h = self._abrir_historial(dashboard.ventana_activa)
        self.assertTrue(h.cargar(determinante))
        vista = dashboard.ventana_activa
        self.assertIsInstance(vista, VistaDeterminantes)
        self.assertEqual(vista.entradas_matriz[1][0].get(), "3")
        h = self._abrir_historial(vista)
        self.assertTrue(h.cargar(flujo))
        matricial = dashboard.ventana_activa
        red = next(x for x in matricial.winfo_children() if isinstance(x, VistaFlujoRed))
        self.assertEqual(red.ramas_entries[0][1].get(), "2")
        # Y de una ventana secundaria de vuelta a un módulo principal.
        h = self._abrir_historial(red)
        self.assertTrue(h.cargar(determinante))
        self.assertIsInstance(dashboard.ventana_activa, VistaDeterminantes)
        dashboard.ventana_activa.al_cerrar()


if __name__ == "__main__":
    unittest.main()
