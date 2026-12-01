"""Interfaz para particionar matrices y realizar operaciones por bloques."""

import csv
from fractions import Fraction
from tkinter import filedialog
from tkinter import TclError

from core.lineal.solucion import invertir_matriz_gauss_jordan
from core.matriciales import particiones_logica as logica
from core.matriciales import visualizacionMatriciales as vis
from core.ui.audio_manager import reproducir_sonido_error
from core.ui.zoom_resultados import crear_consola_resultados, escribir_consola
from core.ui.navegacion import (
    confirmar_reemplazo,
    escribir_campo,
    instalar_navegacion,
    marcar_error_campo,
    rellenar,
)
from core.ui.ctk_compat import ctk
from core.ui.historial_ui import guarda_en_historial
from core.lineal.conversiones import normalizar_signo_menos
from core.ui.tema import (
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_menu_desplegable,
    estilo_panel_contenedor,
)


class VistaParticiones(ctk.CTkToplevel):
    """Ventana modal secundaria para matrices particionadas en bloques 2 x 2."""

    OPERACIONES = (
        "Suma por bloques",
        "Resta por bloques",
        "Combinación lineal por bloques",
        "Multiplicación por bloques",
        "Inversa triangular superior",
    )
    MAX_MATRICES = 10

    def __init__(self, master):
        super().__init__(master)
        self.master_matricial = master
        self.master_matricial.withdraw()
        self.transient(master)
        self.configure(fg_color=FONDO_CALCULADORA)
        self.title("Matrices Particionadas y Operaciones por Bloques")
        self.geometry("1120x850")
        self.minsize(640, 480)
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self.nombres_matrices = tuple(
            chr(ord("A") + indice) for indice in range(self.MAX_MATRICES)
        )
        self.entradas = {}
        self.crear_interfaz()
        self.generar_datos()
        instalar_navegacion(
            self, "particiones", texto_volver="← Volver a Ecuaciones matriciales"
        )
        self.grab_set()

    def al_cerrar(self):
        try:
            self.grab_release()
        except TclError:
            pass
        self.master_matricial.deiconify()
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
            text="Matrices Particionadas",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 22, "bold"),
        ).pack(side="left", padx=12, pady=10)
        ctk.CTkLabel(
            encabezado,
            text="Ingrese una matriz y defina los cortes de sus bloques",
            text_color=TEXTO_CLARO,
            font=("Consolas", 12),
        ).pack(side="right", padx=12)

        opciones = ctk.CTkFrame(self.contenido, **estilo_panel_contenedor())
        opciones.pack(fill="x", padx=15, pady=6)
        ctk.CTkLabel(opciones, text="Operación:", text_color=TEXTO_CLARO).grid(
            row=0, column=0, padx=8, pady=8, sticky="w"
        )
        self.menu_operacion = ctk.CTkComboBox(
            opciones,
            values=list(self.OPERACIONES),
            width=220,
            command=self.cambiar_operacion,
            **estilo_menu_desplegable(),
        )
        self.menu_operacion.set(self.OPERACIONES[0])
        self.menu_operacion.grid(row=0, column=1, padx=5, pady=8, sticky="w")
        self.etiqueta_cantidad = ctk.CTkLabel(
            opciones, text="Cantidad (2–10):", text_color=TEXTO_CLARO
        )
        self.etiqueta_cantidad.grid(row=0, column=2, padx=(10, 4), pady=8)
        self.entrada_cantidad = ctk.CTkEntry(opciones, width=55, justify="center")
        self.entrada_cantidad.insert(0, "2")
        self.entrada_cantidad.grid(row=0, column=3, padx=4, pady=8)
        ctk.CTkLabel(opciones, text="Formato:", text_color=TEXTO_CLARO).grid(
            row=0, column=4, padx=(10, 4), pady=8
        )
        self.menu_formato = ctk.CTkComboBox(
            opciones,
            values=["Fracciones", "Decimales"],
            width=120,
            **estilo_menu_desplegable(),
        )
        self.menu_formato.set("Fracciones")
        self.menu_formato.grid(row=0, column=5, padx=5, pady=8, sticky="w")
        ctk.CTkButton(
            opciones,
            text="Generar editores",
            **estilo_boton_secundario(),
            command=self.generar_datos,
        ).grid(row=0, column=6, padx=8, pady=8)

        self.configuracion = ctk.CTkFrame(
            self.contenido, **estilo_panel_contenedor()
        )
        self.configuracion.pack(fill="x", padx=15, pady=4)
        ctk.CTkLabel(
            self.configuracion,
            text="Dimensiones, particiones y coeficientes",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).grid(row=0, column=0, columnspan=2, padx=8, pady=(8, 2), sticky="w")
        self.configuracion.grid_columnconfigure(0, weight=1)
        self.configuracion.grid_columnconfigure(1, weight=1)
        self.controles = {}
        for indice, nombre in enumerate(self.nombres_matrices):
            self._crear_controles_matriz(nombre, indice)

        self.area_matrices = ctk.CTkFrame(
            self.contenido, **estilo_panel_contenedor()
        )
        self.area_matrices.pack(fill="x", padx=15, pady=6)
        ctk.CTkLabel(
            self.area_matrices,
            text="Matrices de entrada",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=8, pady=(8, 2))
        self.editores = {}
        for nombre in self.nombres_matrices:
            self.editores[nombre] = ctk.CTkFrame(
                self.area_matrices, **estilo_panel_contenedor()
            )
        self.editor_a = self.editores["A"]
        self.editor_b = self.editores["B"]

        self.acciones = ctk.CTkFrame(self.contenido, fg_color="transparent")
        self.acciones.pack(fill="x", padx=15, pady=4)
        ctk.CTkButton(
            self.acciones,
            text="Calcular",
            **estilo_boton_principal(),
            command=self.calcular,
        ).pack(side="left")

        self.contenedor_resultado, self.texto_resultado, self.zoom_resultado = (
            crear_consola_resultados(
                self.contenido, tamano=12, height=105
            )
        )
        self.contenedor_resultado.pack(
            fill="both", expand=True, padx=15, pady=(4, 10)
        )
        self.cambiar_operacion(self.OPERACIONES[0])
        self._layout_compacto = None
        self.bind("<Configure>", self._ajustar_disposicion, add="+")

    def _ajustar_disposicion(self, evento):
        if evento.widget is not self:
            return
        compacto = evento.height < 760
        if compacto == self._layout_compacto:
            return
        self._layout_compacto = compacto

        self.area_matrices.pack_forget()
        self.acciones.pack_forget()
        self.contenedor_resultado.pack_forget()
        if compacto:
            self.acciones.pack(fill="x", padx=15, pady=4)
            self.contenedor_resultado.pack(
                fill="both",
                padx=15,
                pady=(4, 10),
            )
            self.area_matrices.pack(fill="both", expand=True, padx=15, pady=6)
        else:
            self.area_matrices.pack(fill="both", expand=True, padx=15, pady=6)
            self.acciones.pack(fill="x", padx=15, pady=4)
            self.contenedor_resultado.pack(
                fill="both", padx=15, pady=(4, 10)
            )

    def _crear_controles_matriz(self, nombre, indice):
        panel = ctk.CTkFrame(self.configuracion, **estilo_panel_contenedor())
        panel.grid(
            row=indice // 2 + 1,
            column=indice % 2,
            sticky="ew",
            padx=4,
            pady=4,
        )
        ctk.CTkLabel(
            panel, text=f"Configuración de matriz {nombre}", text_color=TEXTO_CLARO
        ).grid(row=0, column=0, columnspan=4, padx=6, pady=(6, 2), sticky="w")

        campos = (
            ("Filas", "filas", "2"),
            ("Columnas", "columnas", "2"),
            ("Corte horizontal", "corte_fila", "1"),
            ("Corte vertical", "corte_columna", "1"),
        )
        controles = {}
        for indice, (etiqueta, clave, valor_inicial) in enumerate(campos):
            fila = indice // 2 + 1
            col = (indice % 2) * 2
            ctk.CTkLabel(panel, text=etiqueta, text_color=TEXTO_CLARO).grid(
                row=fila, column=col, padx=(6, 3), pady=4, sticky="w"
            )
            entrada = ctk.CTkEntry(panel, width=58, justify="center")
            entrada.insert(0, valor_inicial)
            entrada.grid(row=fila, column=col + 1, padx=(2, 6), pady=4)
            controles[clave] = entrada

        etiqueta_coeficiente = ctk.CTkLabel(
            panel, text="Coeficiente:", text_color=TEXTO_CLARO
        )
        etiqueta_coeficiente.grid(row=4, column=0, padx=(6, 3), pady=(2, 6), sticky="w")
        entrada_coeficiente = ctk.CTkEntry(panel, width=72, justify="center")
        entrada_coeficiente.insert(0, "1")
        entrada_coeficiente.grid(row=4, column=1, padx=2, pady=(2, 6), sticky="w")
        boton_cargar = ctk.CTkButton(
            panel,
            text=f"Cargar CSV en {nombre}",
            **estilo_boton_secundario(),
            command=lambda etiqueta=nombre: self.cargar_csv(etiqueta),
        )
        boton_cargar.grid(row=4, column=2, columnspan=2, padx=6, pady=(2, 6))
        controles["panel"] = panel
        controles["coeficiente"] = entrada_coeficiente
        controles["etiqueta_coeficiente"] = etiqueta_coeficiente
        self.controles[nombre] = controles

    def _leer_configuracion(self, nombre):
        controles = self.controles[nombre]
        try:
            filas = int(controles["filas"].get().strip())
            columnas = int(controles["columnas"].get().strip())
            corte_fila = int(controles["corte_fila"].get().strip())
            corte_columna = int(controles["corte_columna"].get().strip())
        except ValueError as error:
            raise ValueError(
                f"Dimensiones y cortes de {nombre} deben ser enteros."
            ) from error
        if filas <= 0 or columnas <= 0:
            raise ValueError(f"Las dimensiones de {nombre} deben ser positivas.")
        return filas, columnas, corte_fila, corte_columna

    def _cantidad_requerida(self, operacion=None):
        operacion = operacion or self.menu_operacion.get()
        if operacion == "Inversa triangular superior":
            return 1
        try:
            cantidad = int(self.entrada_cantidad.get().strip())
        except ValueError as error:
            raise ValueError("La cantidad de matrices debe ser un entero entre 2 y 10.") from error
        if not 2 <= cantidad <= self.MAX_MATRICES:
            raise ValueError("La cantidad de matrices debe estar entre 2 y 10.")
        return cantidad

    def generar_datos(self):
        self.cambiar_operacion(self.menu_operacion.get())
        try:
            nombres = self.nombres_matrices[:self._cantidad_requerida()]
            configuraciones = {}
            for nombre in nombres:
                filas, columnas, corte_fila, corte_columna = (
                    self._leer_configuracion(nombre)
                )
                logica._validar_cortes(
                    filas, columnas, corte_fila, corte_columna
                )
                configuraciones[nombre] = (filas, columnas)
        except ValueError as error:
            self.mostrar_resultado(f"ERROR: {error}")
            return

        nombres_activos = set(nombres)
        for nombre, editor in self.editores.items():
            if nombre in nombres_activos:
                filas, columnas = configuraciones[nombre]
                self._crear_editor(nombre, filas, columnas)
                editor.pack(fill="x", padx=8, pady=8)
            else:
                editor.pack_forget()
        self.mostrar_resultado(
            "Introduzca las matrices y verifique los cortes de cada partición."
        )

    def _crear_editor(self, nombre, filas, columnas, valores=None):
        panel = self.editores[nombre]
        entradas_anteriores = self.entradas.get(nombre, [])
        if valores is None and len(entradas_anteriores) == filas and all(
            len(fila) == columnas for fila in entradas_anteriores
        ):
            valores = [[entrada.get() for entrada in fila] for fila in entradas_anteriores]
        for widget in panel.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            panel,
            text=f"Matriz {nombre}  [{filas} × {columnas}]",
            text_color=TEXTO_CLARO,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=8, pady=(6, 2))
        cuadrilla = ctk.CTkFrame(panel, fg_color="transparent")
        cuadrilla.pack(anchor="w", padx=6, pady=(0, 8))
        entradas = []
        for fila in range(filas):
            entradas_fila = []
            for columna in range(columnas):
                entrada = ctk.CTkEntry(cuadrilla, width=72, justify="center")
                entrada.grid(row=fila, column=columna, padx=2, pady=2)
                if valores is not None:
                    entrada.insert(0, str(valores[fila][columna]))
                entradas_fila.append(entrada)
            entradas.append(entradas_fila)
        self.entradas[nombre] = entradas

    def _establecer_control(self, nombre, clave, valor):
        entrada = self.controles[nombre][clave]
        entrada.delete(0, "end")
        entrada.insert(0, str(valor))

    def cargar_csv(self, nombre):
        ruta = filedialog.askopenfilename(
            title=f"Cargar matriz {nombre}",
            filetypes=[("Archivos CSV", "*.csv"), ("Archivos de texto", "*.txt")],
        )
        if not ruta:
            return
        try:
            with open(ruta, "r", encoding="utf-8-sig", newline="") as archivo:
                muestra = archivo.read(4096)
                archivo.seek(0)
                primera_linea = muestra.splitlines()[0] if muestra.splitlines() else ""
                delimitador = (
                    ";"
                    if ";" in primera_linea and "," not in primera_linea
                    else ","
                )
                filas = list(csv.reader(archivo, delimiter=delimitador))
            matriz = [
                [self._convertir_numero(valor) for valor in fila]
                for fila in filas if fila
            ]
            filas_matriz, columnas_matriz = logica._validar_matriz(
                matriz, f"La matriz {nombre} cargada"
            )
        except (OSError, csv.Error, ValueError) as error:
            self.mostrar_resultado(f"ERROR al cargar matriz {nombre}: {error}")
            return

        self._establecer_control(nombre, "filas", filas_matriz)
        self._establecer_control(nombre, "columnas", columnas_matriz)
        for clave, dimension in (
            ("corte_fila", filas_matriz),
            ("corte_columna", columnas_matriz),
        ):
            try:
                corte = int(self.controles[nombre][clave].get())
            except ValueError:
                corte = 0
            if not 0 < corte < dimension:
                self._establecer_control(nombre, clave, max(1, dimension // 2))
        self._crear_editor(nombre, filas_matriz, columnas_matriz, matriz)
        self.mostrar_resultado(
            f"Matriz {nombre} cargada. Compruebe sus cortes antes de calcular."
        )

    @staticmethod
    def _convertir_numero(texto):
        valor = normalizar_signo_menos(texto).strip()
        if not valor:
            raise ValueError("El archivo contiene una celda vacía.")
        try:
            return Fraction(valor)
        except (ValueError, ZeroDivisionError) as error:
            raise ValueError(f"El valor '{valor}' no es numérico.") from error

    def _leer_matriz(self, nombre):
        matriz = []
        for indice_fila, entradas_fila in enumerate(self.entradas[nombre]):
            fila = []
            for indice_columna, entrada in enumerate(entradas_fila):
                try:
                    fila.append(self._convertir_numero(entrada.get()))
                except ValueError as error:
                    raise ValueError(
                        f"{nombre}[{indice_fila + 1},{indice_columna + 1}]: {error}"
                    ) from error
            matriz.append(fila)
        filas_esperadas, columnas_esperadas, _, _ = self._leer_configuracion(nombre)
        filas_leidas, columnas_leidas = logica._validar_matriz(
            matriz, f"La matriz {nombre}"
        )
        if (filas_leidas, columnas_leidas) != (
            filas_esperadas,
            columnas_esperadas,
        ):
            raise ValueError(
                f"La matriz {nombre} tiene dimensiones {filas_leidas} × "
                f"{columnas_leidas}; genere de nuevo los editores para "
                f"{filas_esperadas} × {columnas_esperadas}."
            )
        return matriz

    def _particionar(self, nombre, matriz):
        _, _, corte_fila, corte_columna = self._leer_configuracion(nombre)
        return logica.particionar_matriz(matriz, corte_fila, corte_columna)

    def _mostrar_bloques(self, titulo, bloques, formato):
        lineas = [titulo]
        for nombre in ("A11", "A12", "A21", "A22"):
            lineas.extend([
                f"{nombre}:",
                vis.matriz_a_string(bloques[nombre], formato),
            ])
        return "\n".join(lineas)

    @guarda_en_historial
    def calcular(self):
        try:
            operacion = self.menu_operacion.get()
            formato = self.menu_formato.get()
            cantidad = self._cantidad_requerida(operacion)
            nombres = self.nombres_matrices[:cantidad]
            matrices = {}
            bloques = {}
            salida = []
            for nombre in nombres:
                matrices[nombre] = self._leer_matriz(nombre)
                bloques[nombre] = self._particionar(nombre, matrices[nombre])
                salida.extend([
                    self._mostrar_bloques(
                        f"PARTICIÓN DE {nombre}", bloques[nombre], formato
                    ),
                    "",
                ])

            if operacion == "Inversa triangular superior":
                if any(valor != 0 for fila in bloques["A"]["A21"] for valor in fila):
                    raise ValueError(
                        "La inversa por bloques requiere que A21 sea una matriz de ceros."
                    )
                resultado = logica.inversa_triangular_bloques(
                    bloques["A"]["A11"],
                    bloques["A"]["A12"],
                    bloques["A"]["A22"],
                    invertir_matriz_gauss_jordan,
                )
                salida.extend([
                    self._mostrar_bloques("BLOQUES DE A⁻¹", resultado, formato),
                    "",
                    "MATRIZ INVERSA REENSAMBLADA:",
                    vis.matriz_a_string(
                        logica.reensamblar_bloques(resultado), formato
                    ),
                ])
            else:
                if operacion == "Suma por bloques":
                    coeficientes = [1] * cantidad
                    nombre_resultado = " + ".join(nombres)
                    resultado = logica.combinacion_lineal_bloques(
                        [bloques[nombre] for nombre in nombres], coeficientes
                    )
                elif operacion == "Resta por bloques":
                    coeficientes = [1] + [-1] * (cantidad - 1)
                    nombre_resultado = " - ".join(nombres)
                    resultado = logica.combinacion_lineal_bloques(
                        [bloques[nombre] for nombre in nombres], coeficientes
                    )
                elif operacion == "Combinación lineal por bloques":
                    coeficientes = [
                        self._convertir_numero(
                            self.controles[nombre]["coeficiente"].get()
                        )
                        for nombre in nombres
                    ]
                    nombre_resultado = self._expresion_lineal(
                        nombres, coeficientes
                    )
                    resultado = logica.combinacion_lineal_bloques(
                        [bloques[nombre] for nombre in nombres], coeficientes
                    )
                else:
                    resultado = bloques[nombres[0]]
                    nombre_resultado = nombres[0]
                    for nombre in nombres[1:]:
                        resultado = logica.multiplicacion_bloques(
                            resultado, bloques[nombre]
                        )
                        nombre_resultado += f" × {nombre}"
                salida.extend([
                    self._mostrar_bloques(f"BLOQUES DE {nombre_resultado}", resultado, formato),
                    "",
                    f"MATRIZ {nombre_resultado} REENSAMBLADA:",
                    vis.matriz_a_string(
                        logica.reensamblar_bloques(resultado), formato
                    ),
                ])
            self.mostrar_resultado("\n".join(salida))
        except ValueError as error:
            self.mostrar_resultado(f"ERROR: {error}")

    @staticmethod
    def _expresion_lineal(nombres, coeficientes):
        terminos = []
        for nombre, coeficiente in zip(nombres, coeficientes):
            if coeficiente == 0:
                continue
            magnitud = abs(coeficiente)
            factor = "" if magnitud == 1 else f"{magnitud}·"
            termino = f"{factor}{nombre}"
            if not terminos:
                terminos.append(termino if coeficiente > 0 else f"-{termino}")
            else:
                signo = "+" if coeficiente > 0 else "-"
                terminos.append(f"{signo} {termino}")
        return " ".join(terminos) if terminos else "0"

    def cambiar_operacion(self, operacion=None):
        operacion = operacion or self.menu_operacion.get()
        es_inversa = operacion == "Inversa triangular superior"
        if es_inversa:
            self.etiqueta_cantidad.grid_remove()
            self.entrada_cantidad.grid_remove()
            cantidad = 1
        else:
            self.etiqueta_cantidad.grid()
            self.entrada_cantidad.grid()
            try:
                cantidad = self._cantidad_requerida(operacion)
            except ValueError:
                cantidad = 2
        es_combinacion = operacion == "Combinación lineal por bloques"
        for indice, nombre in enumerate(self.nombres_matrices):
            controles = self.controles[nombre]
            if indice < cantidad:
                controles["panel"].grid()
            else:
                controles["panel"].grid_remove()
            if es_combinacion and indice < cantidad:
                controles["coeficiente"].grid()
                controles["etiqueta_coeficiente"].grid()
            else:
                controles["coeficiente"].grid_remove()
                controles["etiqueta_coeficiente"].grid_remove()
            if indice < cantidad and self.entradas.get(nombre):
                self.editores[nombre].pack(fill="x", padx=8, pady=8)
            else:
                self.editores[nombre].pack_forget()

    def mostrar_resultado(self, texto):
        reproducir_sonido_error(self, texto)
        escribir_consola(self.texto_resultado, texto)
