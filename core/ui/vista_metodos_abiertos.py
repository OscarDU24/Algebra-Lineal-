"""Interfaz unificada para los métodos abiertos de Newton y Secante."""

from tkinter import TclError

from core.metodos_numericos.biseccion import _crear_funcion
from core.metodos_numericos import metodo_secante
from core.metodos_numericos import newton_raphson
from core.ui.audio_manager import reproducir_sonido_error
from core.ui.ctk_compat import ctk
from core.ui.historial_ui import guarda_en_historial
from core.ui.zoom_resultados import crear_consola_resultados, escribir_consola
from core.ui.teclado_matematico import abrir_teclado_matematico, cerrar_teclado_matematico
from core.ui.tema import (
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_panel_contenedor,
)


class VistaMetodosAbiertos(ctk.CTkFrame):
    """Agrupa Newton-Raphson y Secante en un único panel."""

    def __init__(self, master):
        super().__init__(master)
        self.configure(fg_color=FONDO_CALCULADORA)
        self._reporte_academico = None
        self._rango_grafica = (-10.0, 10.0)
        self.funcion_var = ctk.StringVar(value="x³ - x - 2")
        self.metodo_var = ctk.StringVar(value="newton")
        self.destino_grafica_var = ctk.StringVar(value="x0")
        self._ventana_grafica = None
        self._crear_interfaz()

    def _crear_interfaz(self):
        encabezado = ctk.CTkFrame(self, **estilo_panel_contenedor())
        encabezado.pack(fill="x", padx=15, pady=(12, 6))
        ctk.CTkLabel(
            encabezado,
            text="Métodos Abiertos",
            font=("Segoe UI", 22, "bold"),
            text_color=TEXTO_CLARO,
        ).pack(anchor="w", padx=12, pady=(8, 2))
        ctk.CTkLabel(
            encabezado,
            text=(
                "Seleccione Newton-Raphson o Secante. Ambos métodos aproximan "
                "raíces usando valores iniciales y no requieren un intervalo cerrado."
            ),
            text_color=TEXTO_CLARO,
            wraplength=950,
        ).pack(anchor="w", padx=12, pady=(0, 8))

        selector_metodo = ctk.CTkFrame(self, **estilo_panel_contenedor())
        selector_metodo.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            selector_metodo,
            text="Método:",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=(12, 8), pady=8)
        ctk.CTkRadioButton(
            selector_metodo,
            text="Newton-Raphson",
            variable=self.metodo_var,
            value="newton",
            command=self._cambiar_metodo,
        ).pack(side="left", padx=8, pady=8)
        ctk.CTkRadioButton(
            selector_metodo,
            text="Secante",
            variable=self.metodo_var,
            value="secante",
            command=self._cambiar_metodo,
        ).pack(side="left", padx=8, pady=8)

        entradas = ctk.CTkFrame(self, **estilo_panel_contenedor())
        entradas.pack(fill="x", padx=15, pady=5)
        for columna, peso in enumerate((3, 1, 1, 1, 1)):
            entradas.grid_columnconfigure(columna, weight=peso)

        campos = (
            ("Función f(x)", "funcion", 260, None),
            ("x0", "x0", 110, "1.5"),
            ("x1", "x1", 110, "2"),
            ("Tolerancia", "tolerancia", 130, "1e-8"),
            ("Máx. iteraciones", "max_iteraciones", 120, "50"),
        )
        self.entradas = {}
        self.etiquetas_entrada = {}
        for columna, (etiqueta, clave, ancho, valor_inicial) in enumerate(campos):
            etiqueta_widget = ctk.CTkLabel(
                entradas,
                text=etiqueta,
                text_color=TEXTO_CLARO,
            )
            etiqueta_widget.grid(row=0, column=columna, padx=7, pady=(8, 3), sticky="w")
            opciones = {"width": ancho, "font": ("Consolas", 12)}
            if clave == "funcion":
                opciones["textvariable"] = self.funcion_var
            campo = ctk.CTkEntry(entradas, **opciones)
            campo.grid(row=1, column=columna, padx=7, pady=(0, 9), sticky="ew")
            if clave != "funcion":
                campo.insert(0, valor_inicial)
            self.entradas[clave] = campo
            self.etiquetas_entrada[clave] = etiqueta_widget

        acciones = ctk.CTkFrame(self, fg_color="transparent")
        self.acciones = acciones
        acciones.pack(fill="x", padx=15, pady=4)
        ctk.CTkButton(
            acciones,
            text="Teclado f(x)",
            command=lambda: abrir_teclado_matematico(self, self.entradas["funcion"]),
            **estilo_boton_secundario(),
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            acciones,
            text="Explorar gráfica",
            command=self.abrir_grafica,
            **estilo_boton_secundario(),
        ).pack(side="left", padx=(0, 8))
        self.selector_destino_grafica = ctk.CTkFrame(
            acciones,
            fg_color="transparent",
        )
        ctk.CTkLabel(
            self.selector_destino_grafica,
            text="Usar el punto en:",
            text_color=TEXTO_CLARO,
        ).pack(side="left", padx=(0, 4))
        for clave in ("x0", "x1"):
            ctk.CTkRadioButton(
                self.selector_destino_grafica,
                text=clave,
                variable=self.destino_grafica_var,
                value=clave,
            ).pack(side="left", padx=4)
        ctk.CTkButton(
            acciones,
            text="Resolver",
            command=self.resolver,
            **estilo_boton_principal(),
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            acciones,
            text="Borrar",
            command=self.borrar,
            **estilo_boton_secundario(),
        ).pack(side="left")
        self.boton_forzar = ctk.CTkButton(
            acciones,
            text="Forzar cálculo",
            command=lambda: self.resolver(forzar=True),
            **estilo_boton_secundario(),
        )
        salida = ctk.CTkFrame(self, **estilo_panel_contenedor())
        salida.pack(fill="both", expand=True, padx=15, pady=(4, 12))
        ctk.CTkLabel(
            salida,
            text="Salida · iteraciones y criterio de paro",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=10, pady=(6, 2))
        contenedor_salida, self.texto_salida, self.zoom_salida = (
            crear_consola_resultados(
                salida,
                tamano=11,
                formateador_copia=self._formatear_reporte_copiado,
            )
        )
        contenedor_salida.pack(fill="both", expand=True, padx=8, pady=(0, 7))
        self._mostrar(
            "Newton-Raphson utiliza x0 y calcula la derivada numéricamente "
            "mediante diferencia finita central."
        )
        self._cambiar_metodo()

    def abrir_grafica(self):
        if self._ventana_grafica is not None:
            try:
                if self._ventana_grafica.winfo_exists():
                    self._ventana_grafica.lift()
                    self._ventana_grafica.focus_force()
                    return
            except TclError:
                self._ventana_grafica = None

        from core.ui.vista_grafica_biseccion import VistaGraficaBiseccion

        self._ventana_grafica = VistaGraficaBiseccion(
            self.winfo_toplevel(),
            self.funcion_var,
            on_x_selected=self._actualizar_x_desde_grafica,
            on_range_updated=self._actualizar_rango_grafica,
            mostrar_marcas_raices=True,
            mostrar_estado_actualizacion=False,
        )

    def _actualizar_x_desde_grafica(self, valor):
        destino = self.destino_grafica_var.get()
        entrada = self.entradas[destino]
        entrada.delete(0, "end")
        entrada.insert(0, f"{valor:.12g}")

    def _actualizar_rango_grafica(self, rango):
        self._rango_grafica = rango

    def _cambiar_metodo(self):
        es_secante = self.metodo_var.get() == "secante"
        if es_secante:
            self.etiquetas_entrada["x1"].grid()
            self.entradas["x1"].grid()
            self.selector_destino_grafica.pack(side="left", padx=(0, 8))
        else:
            self.etiquetas_entrada["x1"].grid_remove()
            self.entradas["x1"].grid_remove()
            self.selector_destino_grafica.pack_forget()
            # Newton solo usa x0: un clic en la gráfica no debe escribir en el
            # campo x1, que está oculto.
            self.destino_grafica_var.set("x0")
            self.boton_forzar.pack_forget()
        self._mostrar(
            "Secante utiliza dos aproximaciones iniciales x0 y x1."
            if es_secante
            else (
                "Newton-Raphson utiliza x0 y calcula la derivada "
                "numéricamente mediante diferencia finita central."
            )
        )

    @guarda_en_historial
    def resolver(self, forzar=False):
        self.boton_forzar.pack_forget()
        try:
            if self.metodo_var.get() == "secante":
                resultado = metodo_secante.resolver_secante(
                    self.funcion_var.get(),
                    self.entradas["x0"].get(),
                    self.entradas["x1"].get(),
                    self.entradas["tolerancia"].get(),
                    self.entradas["max_iteraciones"].get(),
                )
            else:
                resultado = newton_raphson.resolver_newton_raphson(
                    self.funcion_var.get(),
                    self.entradas["x0"].get(),
                    self.entradas["tolerancia"].get(),
                    self.entradas["max_iteraciones"].get(),
                    rango_analizado=self._rango_grafica,
                    forzar=forzar,
                )
        except (ValueError, ArithmeticError, OverflowError) as error:
            self._mostrar(f"ERROR: {error}")
            return

        if (
            self.metodo_var.get() == "newton"
            and resultado["detencion_preventiva"]
        ):
            x_minimo, x_maximo = resultado["rango_analizado"]
            self.boton_forzar.pack(side="left", padx=(8, 0))
            criterio = self._criterio_parada_visible(resultado)
            tabla = newton_raphson.formatear_tabla(resultado)
            formula = "x_(n+1) = x_n - f(x_n) / f'(x_n)."
            datos = (
                f"f(x) = {self.funcion_var.get()}; x0 = "
                f"{self.entradas['x0'].get()}; tolerancia = "
                f"{self.entradas['tolerancia'].get()}; máximo de iteraciones = "
                f"{self.entradas['max_iteraciones'].get()}."
            )
            reporte = self._crear_reporte_academico(
                "Newton-Raphson",
                datos,
                formula,
                criterio,
                tabla,
                None,
                None,
            )
            self._mostrar(
                f"{resultado['estado']} "
                f"[{x_minimo:g}, {x_maximo:g}]. "
                "El muestreo no demuestra que no existan raíces reales fuera "
                "de este rango y puede omitir raíces tangenciales o muy cercanas. "
                "Amplíe el rango en la gráfica o pulse «Forzar cálculo» para "
                "intentar Newton-Raphson con el x0 actual. Iteraciones: 0.\n"
                f"Fórmula iterativa: {formula}\n"
                f"Criterio de parada: {criterio}\n\n{tabla}",
                reporte,
            )
            return

        if self.metodo_var.get() == "secante":
            self._mostrar_resultado_secante(resultado)
            return

        if resultado["procedimiento_derivada"]:
            derivada_info = [
                f"Derivada calculada: {resultado['metodo_derivada']}",
                resultado["formula_derivada"],
                (
                    "h = "
                    f"{resultado['paso_relativo_derivada']:.0e} · "
                    "max(1, |x_n|)"
                ),
                "",
                "Procedimiento de derivación en cada iteración:",
                self._formatear_procedimiento_derivada(
                    resultado["procedimiento_derivada"]
                ),
            ]
        else:
            derivada_info = [
                "Derivada calculada: no requerida; x0 ya satisface la tolerancia."
            ]
        formula = "x_(n+1) = x_n - f(x_n) / f'(x_n)."
        criterio = self._criterio_parada_visible(resultado)
        aproximacion = resultado["raiz"]
        residuo = self._residuo_final(resultado, self.funcion_var.get())
        salida = [
            f"Fórmula iterativa: {formula}",
            f"Criterio de parada: {criterio}",
            *(
                [
                    "Aviso: cálculo forzado; el preanálisis no detectó raíces "
                    "candidatas en el rango visualizado."
                ]
                if resultado["forzado"]
                else []
            ),
            *derivada_info,
            "",
            f"Estado: {resultado['estado']}",
            f"Convergió: {'Sí' if resultado['convergio'] else 'No'}",
            f"Iteraciones realizadas: {resultado['iteraciones']}",
        ]
        if resultado["convergio"] and resultado["raiz"] is not None:
            salida.append(f"Raíz aproximada: {resultado['raiz']:.12g}")
        elif resultado["raiz"] is not None:
            salida.append(
                "Última aproximación (no convergida): "
                f"{resultado['raiz']:.12g}"
            )
        salida.append(
            "|f(x)| (residuo final): "
            + ("No disponible" if residuo is None else f"{residuo:.10e}")
        )
        salida.extend(
            [
                f"Tolerancia: {resultado['tolerancia']:.6g}",
                "",
                newton_raphson.formatear_tabla(resultado),
            ]
        )
        datos = (
            f"f(x) = {self.funcion_var.get()}; x0 = "
            f"{self.entradas['x0'].get()}; tolerancia = "
            f"{self.entradas['tolerancia'].get()}; máximo de iteraciones = "
            f"{self.entradas['max_iteraciones'].get()}."
        )
        reporte = self._crear_reporte_academico(
            "Newton-Raphson",
            datos,
            formula,
            criterio,
            newton_raphson.formatear_tabla(resultado),
            aproximacion,
            residuo,
        )
        self._mostrar("\n".join(salida), reporte)

    def _mostrar_resultado_secante(self, resultado):
        formula = (
            "x_(n+1) = x_n - f(x_n)·(x_n - x_(n-1)) / "
            "(f(x_n) - f(x_(n-1)))."
        )
        criterio = self._criterio_parada_visible(resultado)
        aproximacion = resultado["raiz"]
        residuo = self._residuo_final(resultado, self.funcion_var.get())
        procedimiento = []
        for indice, paso in enumerate(
            resultado["procedimiento_secante"],
            start=1,
        ):
            procedimiento.extend(
                [
                    (
                        f"Iteración {indice}: x_(n-1) = "
                        f"{paso['x_anterior']:.12g}, "
                        f"x_n = {paso['x_actual']:.12g}"
                    ),
                    (
                        f"  f(x_(n-1)) = {paso['f_anterior']:.12g}, "
                        f"f(x_n) = {paso['f_actual']:.12g}"
                    ),
                    (
                        "  x_(n+1) = x_n - f(x_n)(x_n - x_(n-1)) / "
                        "(f(x_n) - f(x_(n-1)))"
                    ),
                    (
                        f"  x_(n+1) = {paso['x_actual']:.12g} - "
                        f"({paso['numerador']:.12g} / "
                        f"{paso['denominador']:.12g}) = "
                        f"{paso['x_siguiente']:.12g}"
                    ),
                    (
                        f"  |Δx| = {paso['delta_x']:.12g}; "
                        f"|f(x_(n+1))| = {paso['residuo']:.12g}"
                    ),
                ]
            )
        salida = [
            f"Estado: {resultado['estado']}",
            f"Convergió: {'Sí' if resultado['convergio'] else 'No'}",
            f"Iteraciones realizadas: {resultado['iteraciones']}",
        ]
        if resultado["convergio"] and resultado["raiz"] is not None:
            salida.append(f"Raíz aproximada: {resultado['raiz']:.12g}")
        elif resultado["raiz"] is not None:
            salida.append(
                "Última aproximación (no convergida): "
                f"{resultado['raiz']:.12g}"
            )
        salida.extend(
            [
                f"Tolerancia: {resultado['tolerancia']:.6g}",
                f"Criterio de parada: {criterio}",
                (
                    "|f(x)| (residuo final): "
                    + ("No disponible" if residuo is None else f"{residuo:.10e}")
                ),
                "",
                f"Fórmula iterativa: {formula}",
                "Procedimiento de la secante:",
                "\n".join(procedimiento) if procedimiento else "No se requirieron iteraciones.",
                "",
                metodo_secante.formatear_tabla(resultado),
            ]
        )
        datos = (
            f"f(x) = {self.funcion_var.get()}; x0 = "
            f"{self.entradas['x0'].get()}; x1 = "
            f"{self.entradas['x1'].get()}; tolerancia = "
            f"{self.entradas['tolerancia'].get()}; máximo de iteraciones = "
            f"{self.entradas['max_iteraciones'].get()}."
        )
        reporte = self._crear_reporte_academico(
            "Secante",
            datos,
            formula,
            criterio,
            metodo_secante.formatear_tabla(resultado),
            aproximacion,
            residuo,
        )
        self._mostrar("\n".join(salida), reporte)

    @staticmethod
    def _criterio_parada_visible(resultado):
        estado = resultado["estado"]
        tolerancia = resultado["tolerancia"]
        if estado == "Raíz exacta en x0":
            return "Raíz exacta en x0: |f(x0)| = 0."
        if estado == "Tolerancia por residuo alcanzada en x0":
            return f"Residuo inicial |f(x0)| ≤ tolerancia ({tolerancia:.10g})."
        if estado in ("Raíz aproximada en x0", "Raíz aproximada en x1"):
            punto = estado.rsplit(" ", 1)[-1]
            return (
                f"Residuo inicial |f({punto})| ≤ tolerancia "
                f"({tolerancia:.10g})."
            )
        if estado == "Tolerancia por residuo alcanzada":
            return (
                f"Residuo |f(x_(n+1))| ≤ tolerancia ({tolerancia:.10g}) "
                "y se verificó un cambio de signo local."
            )
        if "Residuo menor que la tolerancia" in estado:
            return (
                f"Residuo |f(x_(n+1))| ≤ tolerancia ({tolerancia:.10g}), "
                "pero no se verificó un cambio de signo local; no se declara "
                "convergencia."
            )
        if estado == "Tolerancia por cambio entre aproximaciones alcanzada":
            return (
                f"Cambio entre aproximaciones |x_(n+1) - x_n| ≤ "
                f"tolerancia ({tolerancia:.10g})."
            )
        if estado.startswith("Detención preventiva"):
            return (
                "Detención preventiva antes de iterar: el muestreo gráfico "
                "no detectó cruces ni ceros; esto no demuestra que no existan raíces."
            )
        if estado.startswith("Estancamiento"):
            return "Estancamiento: la aproximación dejó de cambiar."
        return (
            f"No se alcanzó la tolerancia; detenido por: {estado}."
        )

    @staticmethod
    def _residuo_final(resultado, funcion):
        aproximacion = resultado["raiz"]
        if aproximacion is None:
            return None
        if resultado["tabla"]:
            return abs(resultado["tabla"][-1][-1])
        return abs(_crear_funcion(funcion)(aproximacion))

    @staticmethod
    def _crear_reporte_academico(
        metodo,
        datos,
        formula,
        criterio,
        tabla,
        aproximacion,
        residuo,
    ):
        aproximacion_texto = (
            "No determinada"
            if aproximacion is None
            else f"x ≈ {aproximacion:.12g}"
        )
        residuo_texto = (
            "No disponible" if residuo is None else f"{residuo:.10e}"
        )
        return "\n".join(
            [
                f"Método seleccionado: {metodo}",
                "Justificación de elección e intervalo/valores iniciales: "
                "[Completar por el estudiante]",
                f"Datos iniciales: {datos}",
                f"Fórmula iterativa: {formula}",
                f"Criterio de parada: {criterio}",
                f"Tabla de iteraciones:\n{tabla}",
                (
                    f"Aproximación final: {aproximacion_texto} | "
                    f"Residuo |f(x)|: {residuo_texto}"
                ),
            ]
        )

    @staticmethod
    def _formatear_procedimiento_derivada(procedimientos):
        lineas = []
        for indice, detalle in enumerate(procedimientos, start=1):
            lineas.extend(
                [
                    (
                        f"Iteración {indice}: x_n = "
                        f"{detalle['x']:.12g}"
                    ),
                    (
                        f"  h = {newton_raphson.PASO_RELATIVO_DERIVADA:.0e} "
                        f"· max(1, |{detalle['x']:.12g}|) = "
                        f"{detalle['h']:.12g}"
                    ),
                    (
                        f"  x_n + h = {detalle['x_mas_h']:.12g}; "
                        f"f(x_n + h) = {detalle['f_mas_h']:.12g}"
                    ),
                    (
                        f"  x_n - h = {detalle['x_menos_h']:.12g}; "
                        f"f(x_n - h) = {detalle['f_menos_h']:.12g}"
                    ),
                    (
                        "  f'(x_n) ≈ "
                        f"({detalle['f_mas_h']:.12g} - "
                        f"({detalle['f_menos_h']:.12g})) / "
                        f"(2 · {detalle['h']:.12g})"
                    ),
                    (
                        f"  f'(x_n) ≈ {detalle['diferencia_funcion']:.12g} / "
                        f"{detalle['divisor']:.12g} = "
                        f"{detalle['derivada']:.12g}"
                    ),
                ]
            )
        return "\n".join(lineas)

    def borrar(self):
        for clave in ("x0", "x1", "tolerancia", "max_iteraciones"):
            self.entradas[clave].delete(0, "end")
        self.funcion_var.set("x³ - x - 2")
        self.entradas["x0"].insert(0, "1.5")
        self.entradas["x1"].insert(0, "2")
        self.entradas["tolerancia"].insert(0, "1e-8")
        self.entradas["max_iteraciones"].insert(0, "50")
        self._mostrar("Campos reiniciados con el caso guía de Newton-Raphson.")

    def al_ocultar(self):
        cerrar_teclado_matematico(self)
        if self._ventana_grafica is not None:
            try:
                if self._ventana_grafica.winfo_exists():
                    self._ventana_grafica.al_cerrar()
            except TclError:
                pass
            self._ventana_grafica = None

    def _formatear_reporte_copiado(self, texto):
        return self._reporte_academico if self._reporte_academico is not None else texto

    def _mostrar(self, texto, reporte=None):
        self._reporte_academico = reporte
        if texto.startswith("ERROR:"):
            reproducir_sonido_error(self, texto)
        escribir_consola(self.texto_salida, texto)
