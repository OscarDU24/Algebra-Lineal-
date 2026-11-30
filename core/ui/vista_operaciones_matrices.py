"""Interfaz para combinar matrices rectangulares de igual dimensión."""

from core.lineal import conversiones as conv
from core.matriciales import operacionesMatriciales as operaciones
from core.matriciales import visualizacionMatriciales as visualizacion
from core.ui.ctk_compat import ctk
from core.ui.navegacion import instalar_navegacion, marcar_error_campo
from core.ui.tema import (
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_menu_desplegable,
    estilo_panel_contenedor,
)
from core.ui.zoom_resultados import crear_consola_resultados, escribir_consola


class VistaOperacionesMatrices(ctk.CTkToplevel):
    """Calcula sumas, restas y combinaciones lineales de matrices."""

    OPERACIONES = ("Suma", "Resta", "Combinación lineal")
    MAX_MATRICES = 10

    def __init__(self, master):
        super().__init__(master)
        self.master_matriz = master
        self.configure(fg_color=FONDO_CALCULADORA)
        self.title("Operaciones Básicas de Matrices")
        self.geometry("1080x800")
        self.minsize(680, 520)
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self.entradas_matrices = []
        self.entradas_coeficientes = []
        self.crear_interfaz()
        self.generar_matrices()
        instalar_navegacion(
            self,
            "operaciones_matrices",
            texto_volver="← Volver a Operaciones Básicas",
        )

    def al_cerrar(self):
        if self.master_matriz is not None and self.master_matriz.winfo_exists():
            self.master_matriz._ventana_operaciones_matrices = None
            self.master_matriz.deiconify()
        self.destroy()

    def crear_interfaz(self):
        self.contenido = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.contenido.pack(fill="both", expand=True)

        encabezado = ctk.CTkFrame(self.contenido, **estilo_panel_contenedor())
        encabezado.pack(fill="x", padx=15, pady=(15, 8))
        ctk.CTkLabel(
            encabezado,
            text="Operaciones entre matrices",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 22, "bold"),
        ).pack(side="left", padx=12, pady=10)
        ctk.CTkLabel(
            encabezado,
            text="Suma · Resta · Combinación lineal",
            text_color=TEXTO_CLARO,
            font=("Consolas", 12),
        ).pack(side="right", padx=12)

        controles = ctk.CTkFrame(self.contenido, **estilo_panel_contenedor())
        controles.pack(fill="x", padx=15, pady=6)
        dimensiones = ctk.CTkFrame(controles, fg_color="transparent")
        dimensiones.pack(fill="x", padx=6, pady=(4, 0))
        self._crear_control_entero(dimensiones, "Filas:", "entrada_filas", "2")
        self._crear_control_entero(dimensiones, "Columnas:", "entrada_columnas", "3")
        self._crear_control_entero(
            dimensiones, "Matrices (2–10):", "entrada_cantidad", "2"
        )

        opciones = ctk.CTkFrame(controles, fg_color="transparent")
        opciones.pack(fill="x", padx=6, pady=(0, 4))
        ctk.CTkLabel(
            opciones, text="Operación:", text_color=TEXTO_CLARO
        ).pack(side="left", padx=(4, 4))
        self.menu_operacion = ctk.CTkComboBox(
            opciones,
            values=list(self.OPERACIONES),
            width=190,
            command=self._al_cambiar_operacion,
            **estilo_menu_desplegable(),
        )
        self.menu_operacion.set(self.OPERACIONES[0])
        self.menu_operacion.pack(side="left", padx=5, pady=6)
        ctk.CTkLabel(
            opciones, text="Formato:", text_color=TEXTO_CLARO
        ).pack(side="left", padx=(10, 4))
        self.menu_formato = ctk.CTkComboBox(
            opciones,
            values=["Fracciones", "Decimales"],
            width=130,
            **estilo_menu_desplegable(),
        )
        self.menu_formato.set("Fracciones")
        self.menu_formato.pack(side="left", padx=5, pady=6)
        ctk.CTkButton(
            opciones,
            text="Generar matrices",
            **estilo_boton_secundario(),
            command=self.generar_matrices,
        ).pack(side="right", padx=7, pady=6)

        self.area_matrices = ctk.CTkFrame(self.contenido, **estilo_panel_contenedor())
        self.area_matrices.pack(fill="x", padx=15, pady=6)
        self._actualizar_coeficientes()

        acciones = ctk.CTkFrame(self.contenido, fg_color="transparent")
        acciones.pack(fill="x", padx=15, pady=4)
        ctk.CTkButton(
            acciones,
            text="Limpiar entradas",
            **estilo_boton_secundario(),
            command=self.limpiar_entradas,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            acciones,
            text="Calcular",
            **estilo_boton_principal(),
            command=self.calcular,
        ).pack(side="left")

        self.contenedor_resultado, self.texto_resultado, self.zoom_resultado = (
            crear_consola_resultados(
                self.contenido, tamano=12, height=180
            )
        )
        self.contenedor_resultado.pack(
            fill="x", padx=15, pady=(4, 12)
        )
        escribir_consola(
            self.texto_resultado,
            "Genere las matrices, escriba sus elementos y elija una operación.",
        )

    def _crear_control_entero(self, contenedor, etiqueta, atributo, valor_inicial):
        ctk.CTkLabel(
            contenedor, text=etiqueta, text_color=TEXTO_CLARO
        ).pack(side="left", padx=(10, 4))
        entrada = ctk.CTkEntry(contenedor, width=58, justify="center")
        entrada.insert(0, valor_inicial)
        entrada.pack(side="left", padx=4, pady=8)
        setattr(self, atributo, entrada)

    def _al_cambiar_operacion(self, _operacion):
        self._actualizar_coeficientes()

    def _actualizar_coeficientes(self):
        if not hasattr(self, "entradas_coeficientes"):
            return
        operacion = self.menu_operacion.get()
        for indice, entrada in enumerate(self.entradas_coeficientes):
            if operacion == "Combinación lineal":
                entrada.configure(state="normal")
                continue
            coeficiente = 1 if operacion == "Suma" or indice == 0 else -1
            entrada.configure(state="normal")
            entrada.delete(0, "end")
            entrada.insert(0, str(coeficiente))
            entrada.configure(state="disabled")

    def _leer_configuracion(self):
        try:
            filas = int(self.entrada_filas.get().strip())
            columnas = int(self.entrada_columnas.get().strip())
            cantidad = int(self.entrada_cantidad.get().strip())
        except ValueError as error:
            raise ValueError(
                "Filas, columnas y cantidad de matrices deben ser enteros."
            ) from error
        if filas <= 0 or columnas <= 0:
            raise ValueError("Las dimensiones deben ser números enteros positivos.")
        if not 2 <= cantidad <= self.MAX_MATRICES:
            raise ValueError("La cantidad de matrices debe estar entre 2 y 10.")
        return filas, columnas, cantidad

    def generar_matrices(self):
        try:
            filas, columnas, cantidad = self._leer_configuracion()
        except ValueError as error:
            escribir_consola(self.texto_resultado, f"ERROR: {error}")
            return False

        valores_anteriores = [
            [[entrada.get() for entrada in fila] for fila in matriz]
            for matriz in self.entradas_matrices
        ]
        coeficientes_anteriores = [
            entrada.get() for entrada in self.entradas_coeficientes
        ]
        for widget in self.area_matrices.winfo_children():
            widget.destroy()
        self.entradas_matrices = []
        self.entradas_coeficientes = []

        for indice_matriz in range(cantidad):
            nombre = chr(ord("A") + indice_matriz)
            panel = ctk.CTkFrame(self.area_matrices, **estilo_panel_contenedor())
            panel.pack(fill="x", padx=8, pady=6)
            encabezado = ctk.CTkFrame(panel, fg_color="transparent")
            encabezado.pack(fill="x", padx=8, pady=(6, 2))
            ctk.CTkLabel(
                encabezado,
                text=f"Matriz {nombre} ({filas} × {columnas})",
                text_color=TEXTO_CLARO,
                font=("Segoe UI", 14, "bold"),
            ).pack(side="left")
            ctk.CTkLabel(
                encabezado, text="Coeficiente:", text_color=TEXTO_CLARO
            ).pack(side="left", padx=(18, 4))
            coeficiente = ctk.CTkEntry(encabezado, width=75, justify="center")
            if indice_matriz < len(coeficientes_anteriores):
                coeficiente.insert(0, coeficientes_anteriores[indice_matriz])
            else:
                coeficiente.insert(0, "1")
            coeficiente.pack(side="left")
            self.entradas_coeficientes.append(coeficiente)

            cuadrilla = ctk.CTkFrame(panel, fg_color="transparent")
            cuadrilla.pack(anchor="w", padx=6, pady=(2, 8))
            matriz_anterior = (
                valores_anteriores[indice_matriz]
                if indice_matriz < len(valores_anteriores)
                else []
            )
            entradas = []
            for fila in range(filas):
                entradas_fila = []
                for columna in range(columnas):
                    entrada = ctk.CTkEntry(cuadrilla, width=72, justify="center")
                    entrada.grid(row=fila, column=columna, padx=2, pady=2)
                    if fila < len(matriz_anterior) and columna < len(matriz_anterior[fila]):
                        entrada.insert(0, matriz_anterior[fila][columna])
                    entradas_fila.append(entrada)
                entradas.append(entradas_fila)
            self.entradas_matrices.append(entradas)

        self._actualizar_coeficientes()
        return True

    def _leer_matrices(self):
        matrices = []
        for indice_matriz, entradas in enumerate(self.entradas_matrices):
            nombre = chr(ord("A") + indice_matriz)
            matriz = []
            for indice_fila, entradas_fila in enumerate(entradas):
                fila = []
                for indice_columna, entrada in enumerate(entradas_fila):
                    valor = conv.convertir_a_racional(entrada.get())
                    if valor is None:
                        marcar_error_campo(entrada)
                        raise ValueError(
                            f"{nombre}[{indice_fila + 1},{indice_columna + 1}] "
                            "debe contener un número válido."
                        )
                    fila.append(valor)
                matriz.append(fila)
            matrices.append(matriz)
        return matrices

    def _leer_coeficientes(self):
        coeficientes = []
        for indice, entrada in enumerate(self.entradas_coeficientes):
            valor = conv.convertir_a_racional(entrada.get())
            if valor is None:
                marcar_error_campo(entrada)
                nombre = chr(ord("A") + indice)
                raise ValueError(f"El coeficiente de {nombre} debe ser numérico.")
            coeficientes.append(valor)
        return coeficientes

    def _expresion_operacion(self, coeficientes):
        terminos = []
        for indice, coeficiente in enumerate(coeficientes):
            if coeficiente == 0:
                continue
            nombre = chr(ord("A") + indice)
            magnitud = abs(coeficiente)
            factor = "" if magnitud == 1 else f"{magnitud}·"
            termino = f"{factor}{nombre}"
            if not terminos:
                terminos.append(f"-{termino}" if coeficiente < 0 else termino)
            else:
                signo = "−" if coeficiente < 0 else "+"
                terminos.append(f"{signo} {termino}")
        return " ".join(terminos) if terminos else "0"

    def calcular(self):
        try:
            matrices = self._leer_matrices()
            coeficientes = self._leer_coeficientes()
            resultado = operaciones.combinar_matrices_elemento_a_elemento(
                matrices, coeficientes
            )
        except ValueError as error:
            escribir_consola(self.texto_resultado, f"ERROR: {error}")
            return False

        formato = "Fracciones" if self.menu_formato.get() == "Fracciones" else "Decimales"
        lineas = [
            "OPERACIONES CON MATRICES RECTANGULARES",
            f"Operación: {self._expresion_operacion(coeficientes)}",
            "Se combinan los elementos que ocupan la misma posición.",
            "",
        ]
        for indice, matriz in enumerate(matrices):
            nombre = chr(ord("A") + indice)
            lineas.extend(
                [
                    f"Matriz {nombre}:",
                    visualizacion.matriz_a_string(matriz, formato),
                    "",
                ]
            )
        lineas.extend(
            [
                f"Resultado ({self._expresion_operacion(coeficientes)}):",
                visualizacion.matriz_a_string(resultado, formato),
            ]
        )
        escribir_consola(self.texto_resultado, "\n".join(lineas))
        return True

    def limpiar_entradas(self):
        for matriz in self.entradas_matrices:
            for fila in matriz:
                for entrada in fila:
                    entrada.delete(0, "end")
        escribir_consola(self.texto_resultado, "Campos limpios.")
