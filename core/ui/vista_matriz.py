import tkinter as tk

from core.ui.ctk_compat import ctk
from core.ui.historial_ui import guarda_en_historial
from core.ui.audio_manager import reproducir_sonido_error
from core.ui.zoom_resultados import crear_consola_resultados, escribir_consola
from core.ui.navegacion import (
    confirmar_reemplazo,
    escribir_campo,
    instalar_navegacion,
    marcar_error_campo,
    rellenar,
)
from prettytable import PrettyTable, HRuleStyle, VRuleStyle

from core.determinantes.operaciones_determinantes import (
    determinante_lu_a_string,
    determinante_lu_valor,
)
from core.lineal import conversiones as conv
from core.lineal.solucion import (
    enrutar_resolucion_matricial,
    multiplicar_matrices,
)
from core.lineal.verificacion import verificar_solucion
from core.lineal.visualizacion import imprimir_sistema_ecuaciones
from core.ui.tema import (
    FONDO_BOTON,
    FONDO_CALCULADORA,
    FONDO_TERMINAL,
    FONDO_TERMINO_INDEPENDIENTE,
    FUENTE_CONTROLES,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_menu_desplegable,
    estilo_panel_contenedor,
)


def _formatear_resultado_matriz_singular(reporte_determinante):
    return "\n".join([
        "DETERMINANTE Y EXISTENCIA DE LA INVERSA",
        reporte_determinante,
        "Conclusión: det(A) = 0; A es singular y no existe A⁻¹.",
    ])


ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class VistaMatriz(ctk.CTkToplevel):

    EJEMPLOS = {
        "Ejemplo inicial · sistema 3×3": {
            "matriz": (
                ("2", "1", "-1", "8"),
                ("-3", "-1", "2", "-11"),
                ("-2", "1", "2", "-3"),
            ),
            "descripcion": "Sistema 3×3 con solución única (2, 3, -1).",
        },
        "Ej. 11 · sistema 5×5": {
            "matriz": (
                ("0", "2", "-3", "1", "4", "-18"),
                ("3", "0", "2", "-4", "1", "6"),
                ("-2", "5", "0", "3", "-2", "-2"),
                ("4", "-1", "3", "0", "-3", "24"),
                ("1", "-3", "-2", "5", "0", "4"),
            ),
            "descripcion": "Sistema lineal de cinco ecuaciones y cinco incógnitas.",
        },
        "Ej. 50 · producción (3×4)": {
            "matriz": (
                ("2", "1", "-1", "3", "8"),
                ("1", "-2", "2", "1", "-1"),
                ("3", "1", "1", "-2", "5"),
            ),
            "descripcion": "Tres restricciones y cuatro incógnitas.",
        },
        "Ej. 51 · distribución (5×4)": {
            "matriz": (
                ("1", "1", "1", "1", "10"),
                ("2", "-1", "1", "2", "7"),
                ("1", "2", "-1", "1", "4"),
                ("3", "1", "2", "3", "17"),
                ("2", "3", "1", "3", "14"),
            ),
            "descripcion": "Cinco restricciones y cuatro incógnitas.",
        },
        "Ej. 52 · materiales (4×5)": {
            "matriz": (
                ("1", "2", "-1", "1", "1", "6"),
                ("2", "-1", "1", "3", "-1", "2"),
                ("3", "1", "2", "-1", "2", "9"),
                ("1", "3", "1", "2", "1", "8"),
            ),
            "descripcion": "Cuatro restricciones y cinco incógnitas.",
        },
        "Ej. 53 · personal (6×4)": {
            "matriz": (
                ("1", "1", "1", "1", "12"),
                ("2", "-1", "1", "1", "8"),
                ("1", "2", "-1", "1", "5"),
                ("3", "1", "2", "2", "21"),
                ("2", "1", "1", "3", "18"),
                ("1", "-1", "1", "-1", "1"),
            ),
            "descripcion": "Seis restricciones y cuatro incógnitas.",
        },
        "Ej. 54 · mezcla (3×5)": {
            "matriz": (
                ("1", "1", "1", "1", "1", "20"),
                ("2", "-1", "3", "1", "-2", "4"),
                ("1", "3", "-1", "2", "1", "11"),
            ),
            "descripcion": "Tres restricciones y cinco incógnitas.",
        },
    }

    def __init__(self, master, recorrido=None):
        super().__init__(master)
        
        self.master_dashboard = master
        self._recorrido = recorrido
        self._ventana_operaciones_matrices = None
        self.panel_recorrido = None
        self._resaltados_recorrido = {}

        self.title("Resolver Sistemas de Ecuaciones Lineales")
        self.geometry("1340x780" if recorrido is not None else "980x780")
        
        # Asegurar foco en la ventana secundaria
        self.lift()
        self.focus_force()
        
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)

        self.matriz_entries = []
        self.modo_matriz_pura = False
        # El checkbox solo afecta al modo inversa: permite usar b para resolver Ax=b.
        self.incluir_b_variable = ctk.BooleanVar(value=False)

        self._contenedor_principal = self
        if recorrido is not None:
            from core.ui.bienvenida import PanelRecorrido

            self.panel_recorrido = PanelRecorrido(
                self,
                anterior=recorrido.anterior,
                salir=recorrido.salir,
                siguiente=recorrido.siguiente,
            )
            self.panel_recorrido.pack(
                side="right", fill="y", padx=(0, 12), pady=(8, 12)
            )
            self._contenedor_principal = ctk.CTkFrame(
                self, fg_color="transparent"
            )
            self._contenedor_principal.pack(
                side="left", fill="both", expand=True
            )

        self.crear_frame_superior()
        self.crear_frame_central()
        self.crear_frame_inferior()

        self.generar_cuadricula_matriz()
        self._barra_navegacion = instalar_navegacion(
            self,
            "matriz",
            al_cargar_ejemplo=self.cargar_ejemplo,
            opciones_ejemplo=self.EJEMPLOS,
            al_seleccionar_ejemplo=self.seleccionar_ejemplo,
        )
        if self._recorrido is not None:
            self._activar_recorrido()

    def cargar_ejemplo(self):
        """Carga un sistema 3×3 de ejemplo; no ejecuta el cálculo."""
        ejemplo = [["2", "1", "-1", "8"], ["-3", "-1", "2", "-11"], ["-2", "1", "2", "-3"]]
        modo_inversa = self.opcion_metodo.get() == "Matriz pura (A⁻¹)"
        if modo_inversa and not self.incluir_b_variable.get():
            ejemplo = [fila[:3] for fila in ejemplo]
        actuales = [entrada.get() for fila in self.matriz_entries for entrada in fila]
        if not confirmar_reemplazo(self, actuales, [v for fila in ejemplo for v in fila]):
            return False
        escribir_campo(self.entry_m, "3")
        escribir_campo(self.entry_n, "3")
        self.generar_cuadricula_matriz()
        rellenar(self.matriz_entries, ejemplo)
        self.actualizar_previsualizacion()
        self._escribir_en_visor(
            "Ejemplo cargado: 2x + y − z = 8, −3x − y + 2z = −11, −2x + y + 2z = −3.\n"
            "Elija el método y pulse el botón de cálculo."
        )
        if self._recorrido is not None:
            self._recorrido.ejemplo_cargado()
        return True

    def seleccionar_ejemplo(self, nombre):
        """Carga un ejercicio lineal del banco sin ejecutar la eliminación."""
        try:
            ejemplo = self.EJEMPLOS[nombre]
        except KeyError as error:
            raise ValueError(f"Ejemplo de matrices no reconocido: {nombre}") from error

        matriz = ejemplo["matriz"]
        actuales = [
            entrada.get()
            for fila in self.matriz_entries
            for entrada in fila
        ]
        nuevos = [valor for fila in matriz for valor in fila]
        if not confirmar_reemplazo(self, actuales, nuevos):
            return False

        filas = len(matriz)
        variables = len(matriz[0]) - 1
        escribir_campo(self.entry_m, str(filas))
        escribir_campo(self.entry_n, str(variables))
        if self.modo_matriz_pura:
            self.opcion_metodo.set("Método Escalonado")
            self.al_cambiar_metodo("Método Escalonado")
        else:
            self.opcion_metodo.set("Método Escalonado")
        self.opcion_numform.set("Fracciones")
        self.generar_cuadricula_matriz()
        for entradas, valores in zip(self.matriz_entries, matriz):
            for entrada, valor in zip(entradas, valores):
                escribir_campo(entrada, valor)
        self.actualizar_previsualizacion()
        self._escribir_en_visor(
            f"{nombre} cargado: {ejemplo['descripcion']} "
            "Elija el método y pulse «Resolver Sistema»."
        )
        return True

    def al_cerrar(self):
        """Muestra el Dashboard nuevamente antes de destruir esta ventana."""
        self.master_dashboard.deiconify()
        self.destroy()

    def abrir_operaciones_matrices(self):
        if (
            self._ventana_operaciones_matrices is not None
            and self._ventana_operaciones_matrices.winfo_exists()
        ):
            self._ventana_operaciones_matrices.lift()
            self._ventana_operaciones_matrices.focus_force()
            return self._ventana_operaciones_matrices

        from core.ui.vista_operaciones_matrices import VistaOperacionesMatrices

        ventana = VistaOperacionesMatrices(self)
        self._ventana_operaciones_matrices = ventana
        self.withdraw()
        return ventana

    def crear_frame_superior(self):
        """Frame de controles iniciales: dimensiones, generación y reinicio."""
        self.frame_sup = ctk.CTkFrame(
            self._contenedor_principal, **estilo_panel_contenedor()
        )
        self.frame_sup.pack(pady=10, padx=20, fill="x")

        lbl_titulo = ctk.CTkLabel(self.frame_sup, text="Dimensiones:", text_color="#ffffff", font=ctk.CTkFont(size=14, weight="bold"))
        lbl_titulo.pack(side="left", padx=10, pady=10)

        lbl_m = ctk.CTkLabel(self.frame_sup, text="Filas (m):", text_color="#ffffff")
        lbl_m.pack(side="left", padx=(10, 2))

        self.entry_m = ctk.CTkEntry(self.frame_sup, width=50)
        self.entry_m.insert(0, "3")
        self.entry_m.pack(side="left", padx=5)

        self.lbl_n = ctk.CTkLabel(self.frame_sup, text="Variables (n):", text_color="#ffffff")
        self.lbl_n.pack(side="left", padx=(10, 2))

        self.entry_n = ctk.CTkEntry(self.frame_sup, width=50)
        self.entry_n.insert(0, "3")
        self.entry_n.pack(side="left", padx=5)

        self.btn_generar = ctk.CTkButton(
            self.frame_sup,
            text="Generar Matriz",
            **estilo_boton_secundario(),
            command=self.generar_cuadricula_matriz,
        )
        self.btn_generar.pack(side="left", padx=15)

        self.btn_limpiar = ctk.CTkButton(
            self.frame_sup,
            text="Limpiar entradas",
            **estilo_boton_secundario(),
            command=self.limpiar_entradas,
        )
        self.btn_limpiar.pack(side="left", padx=5)

        self.btn_operaciones_matrices = ctk.CTkButton(
            self.frame_sup,
            text="Sumar/restar matrices",
            **estilo_boton_secundario(),
            command=self.abrir_operaciones_matrices,
        )
        self.btn_operaciones_matrices.pack(side="left", padx=8)

    def crear_frame_central(self):
        """Frame dinámico con barra de desplazamiento para la matriz aumentada."""
        self.frame_central = ctk.CTkFrame(
            self._contenedor_principal, **estilo_panel_contenedor()
        )
        self.frame_central.pack(pady=10, padx=20, fill="both", expand=True)
        self.frame_centro = ctk.CTkScrollableFrame(
            self.frame_central,
            label_text="Matriz editable [A | b]",
            width=520,
            **estilo_panel_contenedor()
        )
        self.frame_centro.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.frame_previsualizacion = ctk.CTkFrame(
            self.frame_central, width=330, **estilo_panel_contenedor()
        )
        self.frame_previsualizacion.pack(side="right", fill="both", padx=(8, 0))
        self.frame_previsualizacion.pack_propagate(False)
        ctk.CTkLabel(
            self.frame_previsualizacion,
            text="Vista previa de la matriz",
            font=(FUENTE_CONTROLES, 14, "bold"),
            text_color="#ffffff",
        ).pack(pady=(10, 4))
        self.txt_previsualizacion = ctk.CTkTextbox(
            self.frame_previsualizacion,
            height=120,
            font=("Consolas", 12),
            **estilo_consola_resultado(),
        )
        self.txt_previsualizacion.pack(fill="both", expand=True, padx=8, pady=8)
        self._escribir_previsualizacion("Genere la matriz y complete sus valores.")

    def crear_frame_inferior(self):
        """Frame de controles de cálculo y visor de resultados."""
        self.frame_inf = ctk.CTkFrame(
            self._contenedor_principal, **estilo_panel_contenedor()
        )
        self.frame_inf.pack(pady=10, padx=20, fill="both", expand=True)

        subframe_acciones = ctk.CTkFrame(self.frame_inf, fg_color="transparent")
        subframe_acciones.pack(fill="x", pady=5, padx=10)

        self.opcion_metodo = ctk.CTkComboBox(
            subframe_acciones,
            values=[
                "Método Escalonado",
                "Gauss",
                "Gauss-Jordan",
                "Matriz pura (A⁻¹)"
            ],
            command=self.al_cambiar_metodo,
            **estilo_menu_desplegable()
        )
        self.opcion_metodo.set("Método Escalonado")
        self.opcion_metodo.pack(side="left", padx=(0, 10))

        self.checkbox_incluir_b = ctk.CTkCheckBox(
            subframe_acciones,
            text="Incluir términos independientes (b)",
            variable=self.incluir_b_variable,
            command=self.al_cambiar_inclusion_b,
            text_color=TEXTO_CLARO,
            fg_color="#fe0000",
            hover_color="#b30000",
        )

        self.opcion_numform = ctk.CTkComboBox(subframe_acciones, values=["Fracciones", "Decimales"], **estilo_menu_desplegable())
        self.opcion_numform.set("Fracciones")
        self.opcion_numform.pack(side="left", padx=(0, 10))

        self.btn_resolver = ctk.CTkButton(
            subframe_acciones,
            text="Resolver Sistema",
            **estilo_boton_principal(),
            command=self.accion_resolver
        )
        self.btn_resolver.pack(side="left")

        contenedor_resultados, self.txt_resultados, self.zoom_resultados = (
            crear_consola_resultados(
                self.frame_inf,
                tamano=12,
                height=110,
                al_copiar=(
                    self._recorrido.copia_completada
                    if self._recorrido is not None
                    else None
                ),
            )
        )
        contenedor_resultados.pack(pady=10, padx=10, fill="both", expand=True)
        self.contenedor_resultados = contenedor_resultados
        self.controles_zoom = contenedor_resultados.controles_zoom
        self._escribir_en_visor("Ingrese los coeficientes en la matriz y presione 'Resolver Sistema'...")
        if self._recorrido is not None:
            self.zoom_resultados.agregar_observador(
                self._recorrido.zoom_cambiado
            )

    def _activar_recorrido(self):
        self._barra_navegacion.boton_ayuda.configure(state="disabled")
        self._barra_navegacion.boton_volver.configure(state="disabled")
        self._barra_navegacion.selector_ejemplo.configure(state="disabled")
        self.zoom_resultados.agregar_observador(self._actualizar_zoom_recorrido)
        self._aplicar_paso_recorrido(
            self._recorrido.estado,
            self._recorrido.definicion.contenido(
                self._recorrido.estado, self._recorrido
            ),
        )
        self._recorrido.vista_abierta(self)

    def _aplicar_paso_recorrido(self, estado, contenido):
        if self.panel_recorrido is None:
            return
        self.panel_recorrido.mostrar(
            contenido["paso"],
            contenido["total"],
            contenido["titulo"],
            contenido["descripcion"],
            anterior_habilitado=contenido["anterior"],
            siguiente_habilitado=contenido["siguiente"],
        )
        self._limpiar_resaltados_recorrido()
        widgets = {
            "ejemplo": self._barra_navegacion.boton_cargar_ejemplo,
            "campos": self.frame_central,
            "calcular": self.btn_resolver,
            "resultado": self.contenedor_resultados,
            "copiar": self.contenedor_resultados.barra.boton_copiar,
            "zoom": self.controles_zoom.boton_mas,
        }
        widget = widgets.get(estado)
        if widget is not None:
            self._resaltar_recorrido(widget, estado, True)

        self._barra_navegacion.boton_cargar_ejemplo.configure(
            state=(
                "normal"
                if estado in {"ejemplo", "campos", "calcular"}
                else "disabled"
            )
        )
        self._barra_navegacion.selector_ejemplo.configure(state="disabled")
        self.btn_generar.configure(state="disabled")
        self.btn_limpiar.configure(state="disabled")
        self.entry_m.configure(state="disabled")
        self.entry_n.configure(state="disabled")
        self.opcion_metodo.configure(state="disabled")
        self.opcion_numform.configure(state="disabled")
        self.btn_resolver.configure(
            state="normal" if estado == "calcular" else "disabled"
        )
        entradas_bloqueadas = estado in {"resultado", "copiar", "zoom"}
        for fila in self.matriz_entries:
            for entrada in fila:
                entrada.configure(
                    state="disabled" if entradas_bloqueadas else "normal"
                )
        self._actualizar_zoom_recorrido(self.zoom_resultados.nivel)

    def _actualizar_zoom_recorrido(self, nivel):
        habilitado = (
            self._recorrido is not None
            and self._recorrido.estado == "zoom"
        )
        self.controles_zoom.boton_mas.configure(
            state="normal" if habilitado and nivel < 200 else "disabled"
        )
        self.controles_zoom.boton_menos.configure(
            state="normal" if habilitado and nivel > 50 else "disabled"
        )
        self.controles_zoom.boton_nivel.configure(
            state="normal" if habilitado else "disabled"
        )

    def _resaltar_recorrido(self, widget, clave, activo):
        if activo:
            try:
                self._resaltados_recorrido[clave] = (
                    widget.cget("border_color"),
                    widget.cget("border_width"),
                )
                widget.configure(border_color="#fe0000", border_width=2)
            except (AttributeError, tk.TclError):
                return
        else:
            valores = self._resaltados_recorrido.pop(clave, None)
            if valores is not None:
                widget.configure(
                    border_color=valores[0], border_width=valores[1]
                )

    def _limpiar_resaltados_recorrido(self):
        widgets = {
            "ejemplo": self._barra_navegacion.boton_cargar_ejemplo,
            "campos": self.frame_central,
            "calcular": self.btn_resolver,
            "resultado": self.contenedor_resultados,
            "copiar": self.contenedor_resultados.barra.boton_copiar,
            "zoom": self.controles_zoom.boton_mas,
        }
        for clave, widget in widgets.items():
            self._resaltar_recorrido(widget, clave, False)

    def aplicar_paso_recorrido(self, estado, contenido):
        self._aplicar_paso_recorrido(estado, contenido)

    def desactivar_recorrido(self):
        if self._recorrido is None:
            return
        self._recorrido = None
        self._limpiar_resaltados_recorrido()
        self.panel_recorrido.destroy()
        self.panel_recorrido = None
        self._barra_navegacion.boton_ayuda.configure(state="normal")
        self._barra_navegacion.boton_volver.configure(state="normal")
        self._barra_navegacion.selector_ejemplo.configure(state="normal")
        self._barra_navegacion.boton_cargar_ejemplo.configure(state="normal")
        for control in (
            self.btn_generar,
            self.btn_limpiar,
            self.entry_m,
            self.entry_n,
            self.opcion_metodo,
            self.opcion_numform,
            self.btn_resolver,
        ):
            control.configure(state="normal")
        for fila in self.matriz_entries:
            for entrada in fila:
                entrada.configure(state="normal")
        self._actualizar_zoom_recorrido(self.zoom_resultados.nivel)

    def terminar_recorrido(self, usar, otro, menu):
        if self._recorrido is None:
            return
        self._recorrido = None
        self._limpiar_resaltados_recorrido()
        self._barra_navegacion.boton_ayuda.configure(state="normal")
        self._barra_navegacion.boton_volver.configure(state="normal")
        self._barra_navegacion.selector_ejemplo.configure(state="normal")
        self._barra_navegacion.boton_cargar_ejemplo.configure(state="normal")
        for control in (
            self.btn_generar,
            self.btn_limpiar,
            self.entry_m,
            self.entry_n,
            self.opcion_metodo,
            self.opcion_numform,
            self.btn_resolver,
        ):
            control.configure(state="normal")
        for fila in self.matriz_entries:
            for entrada in fila:
                entrada.configure(state="normal")
        self._actualizar_zoom_recorrido(self.zoom_resultados.nivel)
        self.panel_recorrido.mostrar_fin(usar=usar, otro=otro, menu=menu)

    def cerrar_panel_fin_recorrido(self):
        if self.panel_recorrido is not None:
            self.panel_recorrido.destroy()
            self.panel_recorrido = None

    def mostrar_fin_recorrido(self):
        if self.panel_recorrido is not None:
            self.panel_recorrido.mostrar_fin()

    def generar_cuadricula_matriz(self, valores_matriz=None):
        modo_matriz_pura = self.opcion_metodo.get() == "Matriz pura (A⁻¹)"
        # En modo sistema siempre existe TI; en modo inversa depende del checkbox.
        incluir_b = not modo_matriz_pura or self.incluir_b_variable.get()
        self.frame_centro.configure(
            label_text="Matriz editable [A | b]" if incluir_b else "Matriz de coeficientes A"
        )
        for widget in self.frame_centro.winfo_children():
            widget.destroy()

        self.matriz_entries.clear()

        try:
            m = int(self.entry_m.get())
            n = int(self.entry_n.get())
            if m <= 0 or n <= 0:
                raise ValueError
            if modo_matriz_pura and m != n:
                raise ValueError("El modo matriz pura requiere que A sea cuadrada (m = n).")
        except ValueError as error:
            mensaje = str(error)
            if "invalid literal for int()" in mensaje or not mensaje:
                mensaje = "Las dimensiones deben ser enteros positivos."
            print(f"VALIDACIÓN: {mensaje}")
            self._escribir_en_visor(f"ERROR: {mensaje}")
            return

        cantidad_columnas = n + 1 if incluir_b else n
        for i in range(m):
            fila_entries = []
            for j in range(cantidad_columnas):
                entry = ctk.CTkEntry(self.frame_centro, width=65, justify="center")
                entry.grid(row=i, column=j, padx=4, pady=4)
                entry.bind(
                    "<KeyRelease>",
                    lambda event: self.actualizar_previsualizacion()
                )
                if incluir_b and j == n:
                    entry.configure(
                        fg_color=FONDO_TERMINO_INDEPENDIENTE,
                        border_color="#ffffff"
                    )
                if valores_matriz and j < n and i < len(valores_matriz) and j < len(valores_matriz[i]):
                    valor_previo = valores_matriz[i][j]
                    if valor_previo:
                        entry.insert(0, valor_previo)
                fila_entries.append(entry)
            self.matriz_entries.append(fila_entries)
        self.actualizar_previsualizacion()

    def al_cambiar_metodo(self, metodo):
        modo_matriz_pura = metodo == "Matriz pura (A⁻¹)"
        if modo_matriz_pura == self.modo_matriz_pura:
            return

        self.modo_matriz_pura = modo_matriz_pura
        self.lbl_n.configure(
            text="Columnas (n):" if modo_matriz_pura else "Variables (n):"
        )
        if modo_matriz_pura:
            self.checkbox_incluir_b.pack(side="left", padx=(0, 10))
        else:
            self.checkbox_incluir_b.pack_forget()
            self.incluir_b_variable.set(False)
        self.btn_resolver.configure(
            text=(
                "Resolver Ax = b con A⁻¹"
                if modo_matriz_pura and self.incluir_b_variable.get()
                else "Calcular inversa"
                if modo_matriz_pura
                else "Resolver Sistema"
            )
        )
        self.generar_cuadricula_matriz()

    def al_cambiar_inclusion_b(self):
        try:
            cantidad_columnas_a = int(self.entry_n.get())
        except ValueError:
            incluia_b_antes = not self.incluir_b_variable.get()
            cantidad_columnas_a = max(
                (len(fila) - 1) if incluia_b_antes else len(fila)
                for fila in self.matriz_entries
            ) if self.matriz_entries else 0
        valores_matriz = [
            [entry.get() for entry in fila[:cantidad_columnas_a]]
            for fila in self.matriz_entries
        ]
        # Regenerar añade o quita la columna b sin perder los coeficientes ya ingresados.
        self.btn_resolver.configure(
            text=(
                "Resolver Ax = b con A⁻¹"
                if self.incluir_b_variable.get()
                else "Calcular inversa"
            )
        )
        self.generar_cuadricula_matriz(valores_matriz)

    def limpiar_entradas(self):
        for fila in self.matriz_entries:
            for entry in fila:
                entry.delete(0, "end")
        self.actualizar_previsualizacion()
        self._escribir_en_visor("Campos limpios. Ingrese un nuevo sistema.")

    def obtener_matriz_desde_gui(self):
        matriz = []
        for i, fila_entries in enumerate(self.matriz_entries):
            fila_vals = []
            for j, entry in enumerate(fila_entries):
                val_str = entry.get().strip()
                if not val_str:
                    marcar_error_campo(entry)
                    raise ValueError(f"La casilla en la fila {i + 1}, columna {j + 1} está vacía.")
                # Se lee como fracción exacta (1/3, 0.1, -2) para que todo el
                # procedimiento sea exacto; el formato elegido solo afecta la salida.
                val_num = conv.convertir_a_racional(val_str)
                if val_num is None:
                    marcar_error_campo(entry)
                    raise ValueError(f"El valor '{val_str}' en la fila {i + 1}, columna {j + 1} no es válido.")
                fila_vals.append(val_num)
            matriz.append(fila_vals)
        return matriz

    def actualizar_previsualizacion(self):
        """Muestra A sola o el sistema Ax=b según las entradas visibles."""
        if not self.matriz_entries:
            return

        incluir_b = (
            not self.modo_matriz_pura
            or self.incluir_b_variable.get()
        )
        try:
            cantidad_columnas_a = int(self.entry_n.get())
        except ValueError:
            cantidad_columnas_a = max(
                (len(fila) - 1) if incluir_b else len(fila)
                for fila in self.matriz_entries
            )
        lineas = ["Vista previa de Ax = b:" if incluir_b else "Matriz A:"]
        for fila_entries in self.matriz_entries:
            valores_a = [
                entry.get().strip() or "_"
                for entry in fila_entries[:cantidad_columnas_a]
            ]
            fila = "[ " + "   ".join(valores_a)
            if incluir_b and len(fila_entries) > cantidad_columnas_a:
                valor_b = fila_entries[cantidad_columnas_a].get().strip() or "_"
                fila += "   |   " + valor_b
            lineas.append(fila + " ]")

        self._escribir_previsualizacion("\n".join(lineas))

    def _escribir_previsualizacion(self, texto):
        self.txt_previsualizacion.configure(state="normal")
        self.txt_previsualizacion.delete("1.0", "end")
        self.txt_previsualizacion.insert("1.0", texto)
        self.txt_previsualizacion.configure(state="disabled")

    def _formatear_valor(self, valor, formato):
        """Formatea un número como fracción exacta o como decimal fiel."""
        if formato == "fr":
            return conv.convertir_a_fraccion(valor)
        return conv.formatear_decimal(valor)

    def _matriz_a_string(self, matriz, formato):
        table = PrettyTable()
        table.hrules = HRuleStyle.HEADER
        table.vrules = VRuleStyle.FRAME
        campos = [f"X{i + 1}" for i in range(len(matriz[0]) - 1)]
        campos.append("TI")
        table.field_names = campos

        for fila in matriz:
            str_fila = [self._formatear_valor(val, formato) for val in fila]
            table.add_row(str_fila)
        return str(table)

    def _matriz_cuadrada_a_string(self, matriz, formato):
        table = PrettyTable()
        table.hrules = HRuleStyle.HEADER
        table.vrules = VRuleStyle.FRAME
        table.field_names = [f"C{i + 1}" for i in range(len(matriz))]
        for fila in matriz:
            table.add_row([self._formatear_valor(valor, formato) for valor in fila])
        return str(table)

    def _matriz_aumentada_inversa_a_string(self, matriz, dimension, formato):
        table = PrettyTable()
        table.hrules = HRuleStyle.HEADER
        table.vrules = VRuleStyle.FRAME
        table.field_names = (
            [f"A{i + 1}" for i in range(dimension)]
            + ["|"]
            + [f"I{i + 1}" for i in range(dimension)]
        )
        for fila in matriz:
            table.add_row(
                [self._formatear_valor(valor, formato) for valor in fila[:dimension]]
                + ["|"]
                + [self._formatear_valor(valor, formato) for valor in fila[dimension:]]
            )
        return str(table)

    def _descripcion_paso_inversa(self, operacion, formato):
        tipo = operacion["tipo"]
        if tipo == "inicial":
            return "Matriz aumentada inicial [A | I]:"
        if tipo == "intercambio":
            return (
                f"F{operacion['fila'] + 1} ↔ "
                f"F{operacion['otra_fila'] + 1}"
            )
        if tipo == "normalizar":
            return (
                f"F{operacion['fila'] + 1} = F{operacion['fila'] + 1} / "
                f"({self._formatear_valor(operacion['pivote'], formato)})"
            )
        if tipo == "eliminar":
            return (
                f"F{operacion['fila'] + 1} = F{operacion['fila'] + 1} - "
                f"({self._formatear_valor(operacion['factor'], formato)}) * "
                f"F{operacion['fila_pivote'] + 1}"
            )
        return "Operación elemental de fila:"

    def mostrar_matriz_inversa(
        self,
        matriz_a,
        matriz_inversa,
        pasos,
        producto_verificacion,
        formato,
        determinante,
        reporte_determinante,
        vector_b=None,
        vector_solucion=None,
        producto_solucion=None
    ):
        dimension = len(matriz_a)
        salida = [
            "=========================================================",
            "          CÁLCULO DE LA MATRIZ INVERSA (A⁻¹)",
            "=========================================================",
            "",
            "DETERMINANTE Y EXISTENCIA DE LA INVERSA",
            reporte_determinante,
            (
                f"Como det(A) = {self._formatear_valor(determinante, formato)} ≠ 0, "
                "A es invertible y existe A⁻¹."
            ),
            "",
            "Matriz original A de coeficientes recibida con éxito.",
            "Procesando reducción por Gauss-Jordan en [A | I]...",
            "",
            "Matriz original A:",
            self._matriz_cuadrada_a_string(matriz_a, formato),
            "",
            "Pasos de reducción por Gauss-Jordan en [A | I]:",
        ]
        # La traza guarda la descripción estructurada y una copia de [A | I] tras cada operación.
        for operacion, matriz_paso in pasos:
            salida.append(self._descripcion_paso_inversa(operacion, formato))
            salida.append(
                self._matriz_aumentada_inversa_a_string(
                    matriz_paso,
                    dimension,
                    formato
                )
            )
            salida.append("")

        salida.extend([
            "Matriz Inversa Resultante:",
            self._matriz_cuadrada_a_string(matriz_inversa, formato),
        ])
        if vector_b is not None:
            # En el modo combinado, b se conserva aparte de A y se aplica x = A^-1 b.
            salida.extend([
                "",
                "Resolución del sistema Ax = b usando la inversa:",
                "b = [ " + ", ".join(
                    self._formatear_valor(valor, formato)
                    for valor in vector_b
                ) + " ]ᵀ",
                "x = A⁻¹ · b:"
            ])
            for indice, fila in enumerate(matriz_inversa):
                terminos = [
                    f"({self._formatear_valor(coeficiente, formato)})"
                    f"({self._formatear_valor(vector_b[columna], formato)})"
                    for columna, coeficiente in enumerate(fila)
                ]
                salida.append(
                    f"x{indice + 1} = " + " + ".join(terminos)
                    + f" = {self._formatear_valor(vector_solucion[indice], formato)}"
                )
            salida.extend([
                "",
                "Vector solución x = [x1, x2, ..., xn]ᵀ:",
                "[ " + ", ".join(
                    self._formatear_valor(valor, formato)
                    for valor in vector_solucion
                ) + " ]ᵀ",
                "Producto matricial A⁻¹ · b:",
                "\n".join(
                    f"| {self._formatear_valor(fila[0], formato)} |"
                    for fila in producto_solucion
                ),
            ])
        salida.extend([
            "",
            "Comprobación: A · A⁻¹ = Matriz Identidad (I)",
            self._matriz_cuadrada_a_string(producto_verificacion, formato),
        ])
        self._escribir_en_visor("\n".join(salida))

    def _escribir_en_visor(self, texto):
        reproducir_sonido_error(self, texto)
        escribir_consola(self.txt_resultados, texto)

    @guarda_en_historial
    def accion_resolver(self):
        metodo_gui = self.opcion_metodo.get()
        formato = "fr" if self.opcion_numform.get() == "Fracciones" else "dc"
        formato_fracciones = formato == "fr"

        if metodo_gui == "Matriz pura (A⁻¹)":
            try:
                filas = int(self.entry_m.get())
                variables = int(self.entry_n.get())
                if filas != variables:
                    raise ValueError(
                        "El modo matriz pura requiere que A sea cuadrada (m = n)."
                    )
            except ValueError as error:
                self._escribir_en_visor(f"ERROR: {error}")
                return

        try:
            matriz_original = self.obtener_matriz_desde_gui()
        except ValueError as e:
            self._escribir_en_visor(f"ERROR DE ENTRADA:\n{str(e)}")
            return

        m = len(matriz_original)
        if metodo_gui == "Matriz pura (A⁻¹)":
            try:
                incluir_b = self.incluir_b_variable.get()
                n = int(self.entry_n.get())
                # La cuadrícula puede ser [A] o [A | b]; separar ambos datos antes de invertir.
                matriz_a = [fila[:n] for fila in matriz_original]
                vector_b = [fila[n] for fila in matriz_original] if incluir_b else None
                determinante = determinante_lu_valor(matriz_a)
                formato_determinante = (
                    "Fracciones" if formato_fracciones else "Decimales"
                )
                reporte_determinante = determinante_lu_a_string(
                    matriz_a,
                    formato_determinante,
                )
                if determinante == 0:
                    self._escribir_en_visor(
                        _formatear_resultado_matriz_singular(
                            reporte_determinante
                        )
                    )
                    return
                # La inversión siempre recibe solo A; b se usa después en el producto A^-1 b.
                resultado = enrutar_resolucion_matricial(
                    matriz_a,
                    vector_b=None,
                    formato_fracciones=formato_fracciones
                )
                producto_solucion = None
                vector_solucion = None
                if vector_b is not None:
                    # Convertir b a matriz columna permite reutilizar el producto matricial general.
                    vector_b_columna = [[valor] for valor in vector_b]
                    producto_solucion = multiplicar_matrices(
                        resultado["matriz_inversa"],
                        vector_b_columna
                    )
                    vector_solucion = [fila[0] for fila in producto_solucion]
                # Comprobar numéricamente que A por su inversa aproxima la identidad.
                producto_verificacion = multiplicar_matrices(
                    matriz_a,
                    resultado["matriz_inversa"]
                )
                self.mostrar_matriz_inversa(
                    matriz_a,
                    resultado["matriz_inversa"],
                    resultado["pasos"],
                    producto_verificacion,
                    formato,
                    determinante,
                    reporte_determinante,
                    vector_b=vector_b,
                    vector_solucion=vector_solucion,
                    producto_solucion=producto_solucion
                )
            except ValueError as error:
                if "no se puede calcular su inversa" in str(error):
                    self._escribir_en_visor(
                        "Error: El sistema es singular (Determinante = 0), "
                        "por lo tanto la matriz A no tiene inversa"
                    )
                else:
                    self._escribir_en_visor(f"ERROR: {error}")
            return

        n = len(matriz_original[0]) - 1

        if metodo_gui == "Método Escalonado":
            modo = "escalonado"
        elif metodo_gui == "Gauss":
            modo = "gauss"
        else:
            modo = "gauss_jordan"

        matriz_a = [fila[:-1] for fila in matriz_original]
        vector_b = [fila[-1] for fila in matriz_original]
        resultado = enrutar_resolucion_matricial(
            matriz_a,
            vector_b=vector_b,
            formato_fracciones=formato_fracciones,
            metodo=modo,
            # Los pasos usan el mismo formato (fracción o decimal) que la tabla.
            formatear=lambda valor: self._formatear_valor(valor, formato),
        )
        matriz_resultado = resultado["matriz_resultado"]
        pasos = resultado["pasos"]
        columnas_pivote = resultado["pivotes"]
        clasificacion = resultado["clasificacion"]

        salida = []
        salida.append("=========================================================")
        salida.append(f"   PROCESO DE ELIMINACIÓN POR FILAS ({metodo_gui.upper()})")
        salida.append("=========================================================\n")

        for descripcion, matriz_paso in pasos[1:]:
            salida.append(f">> {descripcion}:")
            salida.append(self._matriz_a_string(matriz_paso, formato))
            salida.append("")

        if modo == "escalonado":
            salida.append("=========================================================")
            salida.append("   MATRIZ EN FORMA ESCALONADA")
            salida.append("=========================================================")
            salida.append(self._matriz_a_string(matriz_resultado, formato))
            salida.append("")
        elif modo == "gauss":
            salida.append("=========================================================")
            salida.append("   SISTEMA DE ECUACIONES EQUIVALENTE (GAUSS)")
            salida.append("=========================================================")
            salida.append(
                imprimir_sistema_ecuaciones(
                    matriz_resultado,
                    lambda valor: self._formatear_valor(valor, formato),
                )
            )
            salida.append("")
        elif modo == "gauss_jordan":
            salida.append("=========================================================")
            salida.append("   MATRIZ EN FORMA ESCALONADA REDUCIDA")
            salida.append("=========================================================")
            salida.append(self._matriz_a_string(matriz_resultado, formato))
            salida.append("")

        salida.append("=========================================================")
        salida.append("   ANÁLISIS DE PIVOTES Y CLASIFICACIÓN DEL SISTEMA")
        salida.append("=========================================================")

        cols_pivote_str = ", ".join([f"x{c + 1} (Columna {c + 1})" for c in columnas_pivote])
        salida.append(f"• Columnas Pivote: {cols_pivote_str if cols_pivote_str else 'Ninguna'}")

        todas_las_vars = set(range(n))
        vars_libres = todas_las_vars - set(columnas_pivote)

        if vars_libres:
            libres_str = ", ".join([f"x{c + 1}" for c in sorted(vars_libres)])
            salida.append(f"• Variables Libres: Sí ({libres_str})")
        else:
            salida.append("• Variables Libres: No")

        salida.append(f"• Clasificación: {clasificacion.upper()}\n")

        if clasificacion == "Sistema Consistente Determinado":
            if modo == "gauss_jordan":
                x = resultado["solucion"]
                salida.append("--- Solución leída directamente de la RREF ---")
            else:
                x = resultado["solucion"]
                pasadas_despeje = resultado["pasos_despeje"]
                salida.append("--- Sustitución Hacia Atrás Paso a Paso ---")
                for paso_txt in pasadas_despeje:
                    salida.append(f"{paso_txt}\n")

            salida.append("--- Solución Única Encontrada ---")
            for i in range(n):
                val_formateado = self._formatear_valor(x[i], formato)
                salida.append(f"  x{i + 1} = {val_formateado}")

            es_correcta = verificar_solucion(matriz_original, x)
            salida.append("\n--- Verificación en el sistema original ---")
            if es_correcta:
                salida.append("Comprobación exitosa: La solución satisface todas las ecuaciones.")
            else:
                salida.append("Advertencia: La solución no pudo ser verificada correctamente.")

        elif clasificacion == "Sistema Consistente Indeterminado":
            salida.append("--- Solución General (Infinitas Soluciones) ---")
            salida.append("El sistema posee infinitas soluciones en función de las variables libres.")
            salida.append(f"Variables dependientes (con pivote): {[f'x{c + 1}' for c in columnas_pivote]}")
            salida.append(f"Variables libres: {[f'x{c + 1}' for c in sorted(vars_libres)]}")
            parametrica = resultado["solucion_parametrica"]
            parametros = parametrica["variables_libres"]
            salida.append(f"Cantidad de variables libres: {len(parametros)}")
            if modo != "gauss_jordan":
                salida.append(
                    "Para leer la solución se completa la reducción "
                    "(forma escalonada reducida):"
                )
                salida.append(
                    self._matriz_a_string(resultado["matriz_rref"], formato)
                )
            salida.append("Representación paramétrica:")
            for indice, componente in enumerate(parametrica["componentes"]):
                terminos = []
                constante = componente["constante"]
                if constante != 0:
                    terminos.append(self._formatear_valor(constante, formato))
                for parametro in parametros:
                    coeficiente = componente["coeficientes"][parametro]
                    if coeficiente == 0:
                        continue
                    signo = "-" if coeficiente < 0 else "+"
                    magnitud = abs(coeficiente)
                    coeficiente_texto = (
                        ""
                        if magnitud == 1
                        else self._formatear_valor(magnitud, formato) + "·"
                    )
                    termino = f"{coeficiente_texto}t{parametro + 1}"
                    if terminos:
                        terminos.append(f" {signo} {termino}")
                    else:
                        terminos.append(
                            f"-{termino}" if signo == "-" else termino
                        )
                expresion = "".join(terminos) if terminos else "0"
                salida.append(f"  x{indice + 1} = {expresion}")

        else:
            salida.append("--- Sistema Inconsistente ---")
            salida.append("El sistema no tiene solución.")
            for indice, fila in enumerate(matriz_resultado):
                if all(abs(valor) <= 1e-9 for valor in fila[:-1]) and abs(
                    fila[-1]
                ) > 1e-9:
                    termino = self._formatear_valor(fila[-1], formato)
                    salida.append(
                        f"Contradicción en la fila {indice + 1}: 0 = {termino}."
                    )
                    break

        self._escribir_en_visor("\n".join(salida))
        if self._recorrido is not None:
            self._recorrido.calculo_completado(
                self.txt_resultados.get("1.0", "end-1c")
            )