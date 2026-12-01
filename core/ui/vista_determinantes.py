"""Interfaz de HeyAlgb para el cálculo de determinantes."""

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
from core.determinantes import operaciones_determinantes as op_det
from core.lineal.solucion import invertir_matriz_gauss_jordan, multiplicar_matrices
from core.ui.tema import (
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_menu_desplegable,
    estilo_panel_contenedor,
)


class VistaDeterminantes(ctk.CTkToplevel):
    """Ventana secundaria para calcular determinantes."""

    def __init__(self, master):
        super().__init__(master)
        self.master_dashboard = master
        self.master_dashboard.withdraw()
        self.configure(fg_color=FONDO_CALCULADORA)
        self.title("Determinantes y Factorización LU")
        self.geometry("1080x800")
        self.minsize(820, 650)
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self.entradas_matriz = []
        self.crear_interfaz()
        self.generar_matriz()
        instalar_navegacion(self, "determinantes", al_cargar_ejemplo=self.cargar_ejemplo)

    def cargar_ejemplo(self):
        """Carga una matriz 3×3 (det = 24); no ejecuta el cálculo."""
        ejemplo = [["2", "-1", "0"], ["1", "3", "2"], ["0", "1", "4"]]
        actuales = [e.get() for fila in self.entradas_matriz for e in fila]
        if not confirmar_reemplazo(self, actuales, [v for fila in ejemplo for v in fila]):
            return False
        escribir_campo(self.entrada_orden, "3")
        self.generar_matriz()
        rellenar(self.entradas_matriz, ejemplo)
        self.actualizar_eficiencia()
        self.mostrar_resultado("Ejemplo cargado: matriz 3×3. Elija el método y pulse «Calcular».")
        return True

    def al_cerrar(self):
        if self.master_dashboard is not None:
            self.master_dashboard.deiconify()
        self.destroy()

    def crear_interfaz(self):
        self.contenido = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
        )
        self.contenido.pack(fill="both", expand=True)

        encabezado = ctk.CTkFrame(self.contenido, **estilo_panel_contenedor())
        encabezado.pack(fill="x", padx=15, pady=(15, 8))
        ctk.CTkLabel(
            encabezado,
            text="Calculadora de Determinantes",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 22, "bold"),
        ).pack(side="left", padx=12, pady=10)
        ctk.CTkLabel(
            encabezado,
            text="Aritmética racional · Sarrus · Cofactores · LU",
            text_color=TEXTO_CLARO,
            font=("Consolas", 12),
        ).pack(side="right", padx=12)

        controles = ctk.CTkFrame(self.contenido, **estilo_panel_contenedor())
        controles.pack(fill="x", padx=15, pady=6)
        ctk.CTkLabel(controles, text="Orden n:", text_color=TEXTO_CLARO).pack(
            side="left", padx=(10, 4)
        )
        self.entrada_orden = ctk.CTkEntry(controles, width=65, justify="center")
        self.entrada_orden.insert(0, "3")
        self.entrada_orden.pack(side="left", padx=4, pady=8)
        ctk.CTkButton(
            controles,
            text="Generar matriz",
            **estilo_boton_secundario(),
            command=self.generar_matriz,
        ).pack(side="left", padx=7)
        ctk.CTkButton(
            controles,
            text="Limpiar entradas",
            **estilo_boton_secundario(),
            command=self.limpiar,
        ).pack(side="left", padx=4)
        self.menu_formato = ctk.CTkComboBox(
            controles,
            values=["Fracciones", "Decimales"],
            width=140,
            **estilo_menu_desplegable(),
        )
        self.menu_formato.set("Fracciones")
        self.menu_formato.pack(side="right", padx=10)

        self.area_datos = ctk.CTkFrame(
            self.contenido, **estilo_panel_contenedor()
        )
        self.area_datos.pack(fill="x", padx=15, pady=6)
        ctk.CTkLabel(
            self.area_datos,
            text="Matriz A",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).pack(fill="x", padx=8, pady=(6, 0))
        self.contenedor_matriz = ctk.CTkFrame(
            self.area_datos, fg_color="transparent"
        )
        self.contenedor_matriz.pack(fill="x", expand=True)

        self.panel_eficiencia = ctk.CTkFrame(
            self.contenido, **estilo_panel_contenedor()
        )
        self.panel_eficiencia.pack(fill="x", padx=15, pady=6)
        ctk.CTkLabel(
            self.panel_eficiencia,
            text="Evaluación previa de eficiencia",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=10, pady=(6, 0))
        contenedor_eficiencia, self.texto_eficiencia, self.zoom_eficiencia = (
            crear_consola_resultados(
                self.panel_eficiencia, tamano=12, wrap="word", height=82
            )
        )
        contenedor_eficiencia.pack(fill="x", padx=8, pady=6)

        self.panel_resultado = ctk.CTkFrame(
            self.contenido, **estilo_panel_contenedor()
        )
        self.panel_resultado.pack(fill="x", padx=15, pady=(6, 14))
        ctk.CTkLabel(
            self.panel_resultado,
            text="Operación y procedimiento",
            text_color=TEXTO_CLARO,
        ).pack(anchor="w", padx=10, pady=(7, 0))
        acciones = ctk.CTkFrame(self.panel_resultado, fg_color="transparent")
        acciones.pack(fill="x", padx=8, pady=6)
        self.menu_metodo = ctk.CTkComboBox(
            acciones,
            values=[
                "Automático",
                "Regla de Sarrus",
                "Cofactores",
                "LU / Triangulación",
            ],
            width=190,
            **estilo_menu_desplegable(),
        )
        self.menu_metodo.set("Automático")
        self.menu_metodo.pack(side="left", padx=(0, 8))
        self.btn_calcular = ctk.CTkButton(
            acciones,
            text="Calcular",
            **estilo_boton_principal(),
            command=self.calcular,
        )
        self.btn_calcular.pack(side="left")
        contenedor_resultado, self.texto_resultado, self.zoom_resultado = (
            crear_consola_resultados(self.panel_resultado, tamano=12, height=140)
        )
        contenedor_resultado.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.mostrar_resultado("Genere la matriz, ingrese sus valores y presione «Calcular».")

    def generar_matriz(self):
        try:
            orden = int(self.entrada_orden.get().strip())
            if orden <= 0:
                raise ValueError
        except ValueError:
            self.mostrar_resultado("ERROR: el orden debe ser un entero positivo.")
            return

        for widget in self.contenedor_matriz.winfo_children():
            widget.destroy()
        self.entradas_matriz = []

        self.frame_matriz = ctk.CTkFrame(
            self.contenedor_matriz, fg_color="transparent"
        )
        self.frame_matriz.pack(anchor="n", pady=(8, 12))
        ctk.CTkLabel(
            self.frame_matriz, text="Matriz A (determinante)", text_color=TEXTO_CLARO
        ).grid(row=0, column=0, columnspan=orden, pady=(0, 5))
        for fila in range(orden):
            entradas_fila = []
            for columna in range(orden):
                entrada = ctk.CTkEntry(
                    self.frame_matriz, width=72, justify="center"
                )
                entrada.grid(row=fila + 1, column=columna, padx=3, pady=3)
                entrada.bind("<KeyRelease>", self.actualizar_eficiencia)
                entradas_fila.append(entrada)
            self.entradas_matriz.append(entradas_fila)

        self._actualizar_metodos(orden)
        self.actualizar_eficiencia()
        self.mostrar_resultado("Ingrese los valores de A y elija la operación.")

    def _actualizar_metodos(self, orden):
        metodos = ["Automático", "Cofactores", "LU / Triangulación"]
        if orden in (3, 4):
            metodos.insert(1, "Regla de Sarrus")
        self.menu_metodo.configure(values=metodos)
        if self.menu_metodo.get() not in metodos:
            self.menu_metodo.set("Automático")

    def _leer_matriz(self):
        if not self.entradas_matriz:
            raise ValueError("Primero genere la matriz.")
        matriz = []
        for indice_fila, entradas in enumerate(self.entradas_matriz):
            fila = []
            for indice_columna, entrada in enumerate(entradas):
                texto = entrada.get().strip()
                if not texto:
                    raise ValueError(
                        f"La celda A[{indice_fila + 1},{indice_columna + 1}] está vacía."
                    )
                try:
                    fila.append(op_det.convertir_entrada(texto))
                except ValueError as error:
                    raise ValueError(
                        f"A[{indice_fila + 1},{indice_columna + 1}]: {error}"
                    ) from error
            matriz.append(fila)
        return matriz

    def actualizar_eficiencia(self, _evento=None):
        try:
            matriz = self._leer_matriz()
        except ValueError:
            texto = (
                "Complete la matriz cuadrada con valores numéricos para ver la "
                "recomendación antes de calcular."
            )
            if len(self.entradas_matriz) > 4:
                texto += (
                    "\nADVERTENCIA: Regla de Sarrus no soportada para matrices "
                    "de orden mayor que 4."
                )
            self._escribir_eficiencia(
                texto
            )
            return
        analisis, metodo = op_det.analizar_eficiencia_determinante(matriz)
        texto = f"{analisis}\nMétodo sugerido: {metodo}"
        if len(matriz) > 4:
            texto += (
                "\nADVERTENCIA: Regla de Sarrus no soportada para matrices "
                "de orden mayor que 4."
            )
        self._escribir_eficiencia(texto)

    @guarda_en_historial
    def calcular(self):
        try:
            matriz = self._leer_matriz()
            formato = self.menu_formato.get()
            metodo = self.menu_metodo.get()
            if metodo == "Automático":
                metodo = (
                    "Automático directo"
                    if len(matriz) <= 3
                    else "LU / Triangulación"
                )
            if metodo == "Regla de Sarrus":
                texto = op_det.determinante_sarrus_a_string(matriz, formato)
            elif metodo == "Cofactores":
                texto = op_det.determinante_cofactores_a_string(matriz, formato)
            elif metodo == "LU / Triangulación":
                texto = op_det.determinante_lu_a_string(matriz, formato)
            else:
                texto = op_det.determinante_directo_a_string(matriz, formato)
            determinante = op_det.determinante_lu_valor(matriz)
            if determinante == 0:
                texto += (
                    "\n\nMATRIZ INVERSA:\n"
                    "A es singular porque det(A) = 0; no existe A⁻¹."
                )
            else:
                inversa = invertir_matriz_gauss_jordan(matriz)
                producto = multiplicar_matrices(matriz, inversa)
                identidad = [
                    [int(fila == columna) for columna in range(len(matriz))]
                    for fila in range(len(matriz))
                ]
                texto += (
                    "\n\nMATRIZ INVERSA A⁻¹:\n"
                    + op_det.matriz_a_string(inversa, formato)
                    + "\n\nCOMPROBACIÓN A · A⁻¹ = I:\n"
                    + op_det.matriz_a_string(producto, formato)
                    + (
                        "\nLa comprobación coincide con la matriz identidad."
                        if producto == identidad
                        else "\nERROR: el producto no coincide con la matriz identidad."
                    )
                )
            self.mostrar_resultado(texto)
        except ValueError as error:
            self.mostrar_resultado(f"ERROR: {error}")

    def limpiar(self):
        for entradas in self.entradas_matriz:
            for entrada in entradas:
                entrada.delete(0, "end")
        self.actualizar_eficiencia()
        self.mostrar_resultado("Campos limpios.")

    def _escribir_eficiencia(self, texto):
        escribir_consola(self.texto_eficiencia, texto)

    def mostrar_resultado(self, texto):
        reproducir_sonido_error(self, texto)
        escribir_consola(self.texto_resultado, texto)
