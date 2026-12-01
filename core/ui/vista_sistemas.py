# ============================================================
# VISTA - SISTEMAS DE ECUACIONES E INDEPENDENCIA LINEAL
# ============================================================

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
from core.lineal.conversiones import normalizar_signo_menos
# Importamos la lógica pura (ajusta la ruta si es necesario)
from core.sistemas import operaciones_sistemas as op_sis
from core.ui.tema import (
    ACENTO,
    FONDO_CALCULADORA,
    FONDO_TERMINO_INDEPENDIENTE,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_menu_desplegable,
    estilo_panel_contenedor,
    TEXTO_CLARO,
)

class VistaSistemas(ctk.CTkToplevel):

    def __init__(self, master=None):
        super().__init__(master)
        self.configure(fg_color=FONDO_CALCULADORA)

        self.master_dashboard = master
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        
        self.title("Sistemas Lineales e Independencia Lineal")
        self.geometry("1100x800")

        # Variables de control
        self.modo_actual = ctk.StringVar(value="Sistema (Ax = b)")
        self.entries_A = []
        self.entries_b = []
        # Último sistema resuelto: permite cambiar de formato sin recalcular
        # con datos que el usuario haya editado después.
        self._ultimo_sistema = None

        # Interfaz
        self.crear_frame_superior()
        self.crear_frame_central()
        self.crear_frame_inferior()
        
        # Generar cuadrícula inicial
        self.generar_cuadricula()
        instalar_navegacion(self, "sistemas", al_cargar_ejemplo=self.cargar_ejemplo)

    def cargar_ejemplo(self):
        """Carga x + 2y = 5, 3x + 4y = 6 (A y b); no ejecuta el cálculo."""
        matriz = [["1", "2"], ["3", "4"]]
        vector_b = ["5", "6"]
        actuales = [e.get() for fila in self.entries_A for e in fila] + [e.get() for e in self.entries_b]
        es_sistema = self.modo_actual.get() == "Sistema (Ax = b)"
        ejemplo = [v for fila in matriz for v in fila] + (vector_b if es_sistema else [])
        if not confirmar_reemplazo(self, actuales, ejemplo):
            return False
        escribir_campo(self.entry_filas, "2")
        escribir_campo(self.entry_columnas, "2")
        self.generar_cuadricula()
        rellenar(self.entries_A, matriz)
        if es_sistema:
            rellenar([[e] for e in self.entries_b], [[v] for v in vector_b])
        self.actualizar_previsualizacion()
        self.mostrar_resultado(
            "Ejemplo cargado: x + 2y = 5, 3x + 4y = 6. Pulse «Calcular y Analizar»."
        )
        return True

    def limpiar_entradas(self):
        for entrada in [e for fila in self.entries_A for e in fila] + list(self.entries_b):
            entrada.delete(0, "end")
        self.actualizar_previsualizacion()

    def al_cerrar(self):
        if self.master_dashboard is not None:
            self.master_dashboard.deiconify()
        self.destroy()

    # ========================================================
    # FRAME SUPERIOR (CONFIGURACIÓN)
    # ========================================================
    def crear_frame_superior(self):
        self.frame_superior = ctk.CTkFrame(self, **estilo_panel_contenedor())
        self.frame_superior.pack(fill="x", padx=15, pady=15)

        titulo = ctk.CTkLabel(
            self.frame_superior,
            text="Sistemas e Independencia Lineal",
            font=("Arial", 24, "bold")
        )
        titulo.pack(pady=10)

        # Selector de Modo
        self.selector_modo = ctk.CTkSegmentedButton(
            self.frame_superior,
            values=["Sistema (Ax = b)", "Independencia Lineal"],
            variable=self.modo_actual,
            command=self.cambiar_modo
        )
        self.selector_modo.pack(pady=10)

        self.frame_metodo_sistema = ctk.CTkFrame(
            self.frame_superior, fg_color="transparent"
        )
        ctk.CTkLabel(
            self.frame_metodo_sistema,
            text="Método de resolución:",
            text_color=TEXTO_CLARO,
        ).pack(side="left", padx=(0, 8))
        self.selector_metodo_sistema = ctk.CTkComboBox(
            self.frame_metodo_sistema,
            values=["Gauss-Jordan", "Factorización LU", "Regla de Cramer"],
            width=210,
            **estilo_menu_desplegable(),
        )
        self.selector_metodo_sistema.set("Gauss-Jordan")
        self.selector_metodo_sistema.pack(side="left")
        self.frame_metodo_sistema.pack(pady=(0, 8))

        # Controles de dimensiones
        frame_datos = ctk.CTkFrame(self.frame_superior, fg_color="transparent")
        frame_datos.pack(pady=5)

        ctk.CTkLabel(frame_datos, text="Ecuaciones / Dimensión (Filas):").grid(row=0, column=0, padx=5)
        self.entry_filas = ctk.CTkEntry(frame_datos, width=80)
        self.entry_filas.insert(0, "3")
        self.entry_filas.grid(row=0, column=1, padx=5)

        ctk.CTkLabel(frame_datos, text="Variables / Vectores (Columnas):").grid(row=0, column=2, padx=5)
        self.entry_columnas = ctk.CTkEntry(frame_datos, width=80)
        self.entry_columnas.insert(0, "3")
        self.entry_columnas.grid(row=0, column=3, padx=5)

        boton_generar = ctk.CTkButton(frame_datos, text="Generar Cuadrícula", command=self.generar_cuadricula)
        boton_generar.grid(row=0, column=4, padx=15)

    # ========================================================
    # FRAME CENTRAL (ENTRADAS DINÁMICAS)
    # ========================================================
    def crear_frame_central(self):
        self.frame_central = ctk.CTkFrame(self, **estilo_panel_contenedor())
        self.frame_central.pack(fill="both", expand=True, padx=15, pady=5)

        self.frame_entradas = ctk.CTkScrollableFrame(
            self.frame_central,
            label_text="Datos de la Matriz",
            **estilo_panel_contenedor()
        )
        self.frame_entradas.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.frame_previsualizacion = ctk.CTkFrame(
            self.frame_central,
            width=390,
            **estilo_panel_contenedor()
        )
        self.frame_previsualizacion.pack(side="right", fill="both", padx=(8, 0))
        self.frame_previsualizacion.pack_propagate(False)

        ctk.CTkLabel(
            self.frame_previsualizacion,
            text="Vista previa del sistema",
            font=("Consolas", 14, "bold"),
        ).pack(pady=(10, 4))

        self.txt_previsualizacion = ctk.CTkTextbox(
            self.frame_previsualizacion,
            font=("Consolas", 13),
            **estilo_consola_resultado(),
        )
        self.txt_previsualizacion.pack(fill="both", expand=True, padx=8, pady=8)
        self._escribir_previsualizacion("Genere la cuadrícula y complete sus valores.")

    def cambiar_modo(self, value):
        self.mostrar_resultado(f"Modo cambiado a: {value}\nPor favor, genera la cuadrícula nuevamente.")
        es_sistema = value == "Sistema (Ax = b)"
        # La independencia lineal no muestra valores que dependan del formato.
        self.selector_formato.configure(state="normal" if es_sistema else "disabled")
        if es_sistema:
            self.frame_metodo_sistema.pack(pady=(0, 8), before=self.frame_superior.winfo_children()[-1])
        else:
            self.frame_metodo_sistema.pack_forget()
        self.generar_cuadricula()

    def generar_cuadricula(self):
        try:
            filas = int(self.entry_filas.get())
            columnas = int(self.entry_columnas.get())
            if filas <= 0 or columnas <= 0:
                raise ValueError
        except ValueError as error:
            mensaje = str(error)
            if "invalid literal for int()" in mensaje or not mensaje:
                mensaje = "Las dimensiones deben ser enteros positivos."
            print(f"VALIDACIÓN: {mensaje}")
            self.mostrar_resultado("Error: Las dimensiones deben ser números enteros positivos.")
            return

        # Limpiar frame central
        for widget in self.frame_entradas.winfo_children():
            widget.destroy()

        self.entries_A = []
        self.entries_b = []
        modo = self.modo_actual.get()

        # Generar etiquetas de columnas
        for j in range(columnas):
            etiqueta_texto = (
                op_sis.nombre_variable(j)
                if modo == "Sistema (Ax = b)"
                else f"v{j+1}"
            )
            ctk.CTkLabel(self.frame_entradas, text=etiqueta_texto, font=("Arial", 12, "bold")).grid(row=0, column=j, padx=5, pady=5)
        
        if modo == "Sistema (Ax = b)":
            ctk.CTkLabel(self.frame_entradas, text="|", font=("Arial", 16, "bold")).grid(row=0, column=columnas, padx=5, pady=5)
            ctk.CTkLabel(self.frame_entradas, text="b", font=("Arial", 12, "bold")).grid(row=0, column=columnas+1, padx=5, pady=5)

        # Generar cajas de texto
        for i in range(filas):
            fila_entries = []
            for j in range(columnas):
                entry = ctk.CTkEntry(self.frame_entradas, width=60, justify="center")
                entry.grid(row=i+1, column=j, padx=5, pady=5)
                entry.bind("<KeyRelease>", lambda event: self.actualizar_previsualizacion())
                fila_entries.append(entry)
            self.entries_A.append(fila_entries)

            if modo == "Sistema (Ax = b)":
                # Divisor visual
                ctk.CTkLabel(self.frame_entradas, text="|", font=("Arial", 16)).grid(row=i+1, column=columnas, padx=5, pady=5)
                # Término independiente
                entry_b = ctk.CTkEntry(self.frame_entradas, width=60, justify="center")
                entry_b.configure(fg_color=FONDO_TERMINO_INDEPENDIENTE)
                entry_b.grid(row=i+1, column=columnas+1, padx=5, pady=5)
                entry_b.bind("<KeyRelease>", lambda event: self.actualizar_previsualizacion())
                self.entries_b.append(entry_b)

        self.actualizar_previsualizacion()

    def actualizar_previsualizacion(self):
        """Muestra las ecuaciones actuales sin exigir datos completos."""
        if not hasattr(self, "txt_previsualizacion"):
            return

        lineas = []
        for indice, fila_entries in enumerate(self.entries_A):
            terminos = []
            for columna, entry in enumerate(fila_entries):
                coeficiente = entry.get().strip() or "_"
                variable = op_sis.nombre_variable(columna)
                valor = op_sis.convertir_a_fraccion(coeficiente)
                negativo = valor is not None and valor < 0
                magnitud = coeficiente
                if valor is not None:
                    magnitud = normalizar_signo_menos(coeficiente).lstrip("+-")
                    if abs(valor) == 1:
                        magnitud = ""
                if terminos:
                    signo = "- " if negativo else "+ "
                else:
                    signo = "-" if negativo else ""
                terminos.append(f"{signo}{magnitud}{variable}")

            valor_b = "_"
            if indice < len(self.entries_b):
                valor_b = self.entries_b[indice].get().strip() or "_"
            lineas.append("  " + " ".join(terminos) + f" = {valor_b}")

        if not lineas:
            texto = "Genere la cuadrícula y complete sus valores."
        else:
            texto = "┌" + lineas[0][1:] + "\n"
            if len(lineas) > 2:
                texto += "│" + "\n│".join(linea[1:] for linea in lineas[1:-1]) + "\n"
            if len(lineas) > 1:
                texto += "└" + lineas[-1][1:]
        self._escribir_previsualizacion(texto)

    def _escribir_previsualizacion(self, texto):
        self.txt_previsualizacion.configure(state="normal")
        self.txt_previsualizacion.delete("1.0", "end")
        self.txt_previsualizacion.insert("1.0", texto)
        self.txt_previsualizacion.configure(state="disabled")

    # ========================================================
    # FRAME INFERIOR (CONSOLA)
    # ========================================================
    def crear_frame_inferior(self):
        self.frame_inferior = ctk.CTkFrame(self, **estilo_panel_contenedor())
        self.frame_inferior.pack(fill="x", padx=15, pady=15)

        botones_frame = ctk.CTkFrame(self.frame_inferior, fg_color="transparent")
        botones_frame.pack(pady=5)

        boton_calcular = ctk.CTkButton(botones_frame, text="Calcular y Analizar", **estilo_boton_principal(), command=self.ejecutar_calculo)
        boton_calcular.grid(row=0, column=0, padx=10)

        boton_limpiar = ctk.CTkButton(botones_frame, text="Limpiar entradas", **estilo_boton_secundario(), command=self.limpiar_entradas)
        boton_limpiar.grid(row=0, column=1, padx=10)

        ctk.CTkLabel(
            botones_frame, text="Mostrar resultados en:", text_color=TEXTO_CLARO
        ).grid(row=0, column=2, padx=(16, 6))
        self.selector_formato = ctk.CTkSegmentedButton(
            botones_frame,
            values=list(op_sis.FORMATOS_RESULTADO),
            command=self.cambiar_formato,
            selected_color=ACENTO,
            selected_hover_color="#b30000",
            text_color=TEXTO_CLARO,
        )
        self.selector_formato.set(op_sis.FORMATOS_RESULTADO[0])
        self.selector_formato.grid(row=0, column=3)

        contenedor_resultado, self.texto_resultado, self.zoom_resultado = (
            crear_consola_resultados(self.frame_inferior, tamano=14, height=200)
        )
        contenedor_resultado.pack(fill="both", padx=10, pady=10)

    # ========================================================
    # EJECUCIÓN LÓGICA
    # ========================================================
    @guarda_en_historial
    def ejecutar_calculo(self):
        try:
            # Extraer matriz A
            matriz_A = []
            for fila_entries in self.entries_A:
                fila = []
                for entry in fila_entries:
                    val = op_sis.convertir_a_fraccion(entry.get())
                    if val is None:
                        raise ValueError("Se encontraron valores no válidos en la matriz.")
                    fila.append(val)
                matriz_A.append(fila)

            modo = self.modo_actual.get()

            if modo == "Sistema (Ax = b)":
                vector_b = []
                for entry in self.entries_b:
                    val = op_sis.convertir_a_fraccion(entry.get())
                    if val is None:
                        raise ValueError("Se encontraron valores no válidos en el vector b.")
                    vector_b.append(val)
                
                metodo_seleccionado = self.selector_metodo_sistema.get()
                metodo = {
                    "Factorización LU": "lu",
                    "Regla de Cramer": "cramer",
                }.get(metodo_seleccionado, "gauss_jordan")
                sistema = (matriz_A, vector_b, metodo)
                self.mostrar_resultado(self._texto_sistema(sistema))
                self._ultimo_sistema = sistema

            else:
                # Modo Independencia Lineal
                resultado = op_sis.evaluar_independencia(matriz_A)
                self.mostrar_resultado(resultado)

        except Exception as e:
            self.mostrar_resultado(f"Error durante el cálculo:\n{str(e)}")

    def _texto_sistema(self, sistema):
        matriz_A, vector_b, metodo = sistema
        return op_sis.resolver_sistema_detallado_a_string(
            matriz_A,
            vector_b,
            metodo=metodo,
            formato=self.selector_formato.get(),
        )

    def cambiar_formato(self, _formato=None):
        """Vuelve a mostrar el último sistema en el formato elegido."""
        if self._ultimo_sistema is None:
            return
        if not self.texto_resultado.get("1.0", "end-1c").strip():
            return  # El usuario limpió los resultados.
        posicion = self.texto_resultado.yview()[0]
        escribir_consola(
            self.texto_resultado, self._texto_sistema(self._ultimo_sistema)
        )
        # Ambos formatos tienen las mismas líneas: se conserva la lectura.
        self.texto_resultado.update_idletasks()
        self.texto_resultado.yview_moveto(posicion)

    def mostrar_resultado(self, texto):
        self._ultimo_sistema = None
        reproducir_sonido_error(self, texto)
        escribir_consola(self.texto_resultado, texto)

# ============================================================
# PRUEBA INDEPENDIENTE
# ============================================================
if __name__ == "__main__":
    app = ctk.CTk()
    app.withdraw()
    ventana = VistaSistemas(app)
    app.mainloop()