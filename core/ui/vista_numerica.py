# ============================================================
# VISTA - SISTEMAS NUMÉRICOS
# ============================================================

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
from core.sistemas_numericos import operaciones_numericas as op_num
from core.ui.tema import (
    ACENTO,
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_panel_contenedor,
)


class VistaSistemasNumericos(ctk.CTkToplevel):

    def __init__(self, master=None, recorrido=None):
        super().__init__(master)
        self.configure(fg_color=FONDO_CALCULADORA)

        self.master_dashboard = master
        self._recorrido = recorrido
        self.panel_recorrido = None
        self._resaltados_recorrido = {}
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)

        self.title("Conversor de Sistemas Numéricos")
        self.geometry("1240x720" if recorrido is not None else "880x720")
        self.minsize(760, 620)

        self.nombres_sistemas = list(op_num.SISTEMAS.keys())  # Binario, Octal, Decimal, Hexadecimal
        self.calculadora_romana = op_num.CalculadoraRomana()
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

        self.crear_encabezado()
        self.crear_tabs()
        self.crear_consola()
        self._barra_navegacion = instalar_navegacion(
            self, "numerica", al_cargar_ejemplo=self.cargar_ejemplo
        )
        if self._recorrido is not None:
            self._activar_recorrido()

    def cargar_ejemplo(self):
        """Carga un ejemplo en la pestaña visible; no ejecuta la conversión."""
        pestana = self.tabs.get()
        if pestana.startswith("Decimal"):
            campo, valor = self.entry_decimal, "45.75"
        elif pestana.startswith("Otra base"):
            campo, valor = self.entry_origen, "1011.01"
        else:
            campo, valor = self.entry_numero_romano, "1994"
        if not confirmar_reemplazo(self, [campo.get()], [valor]):
            return False
        if pestana.startswith("Decimal"):
            self.selector_destino.set("Binario")
        elif pestana.startswith("Otra base"):
            self.selector_origen.set("Binario")
            self.al_cambiar_origen("Binario")
        else:
            self.selector_modo_romano.set("Arábigo → Romano")
            self.al_cambiar_modo_romano("Arábigo → Romano")
        escribir_campo(campo, valor)
        self.mostrar_resultado(f"Ejemplo cargado: {valor}. Pulse el botón de conversión de esta pestaña.")
        if self._recorrido is not None:
            self._recorrido.ejemplo_cargado()
        return True

    def al_cerrar(self):
        if self.master_dashboard is not None:
            self.master_dashboard.deiconify()
        self.destroy()

    # ========================================================
    # ENCABEZADO
    # ========================================================
    def crear_encabezado(self):
        frame = ctk.CTkFrame(
            self._contenedor_principal, **estilo_panel_contenedor()
        )
        frame.pack(fill="x", padx=15, pady=(15, 8))

        ctk.CTkLabel(
            frame,
            text="Conversor de Sistemas Numéricos",
            font=("Segoe UI", 24, "bold"),
            text_color=TEXTO_CLARO,
        ).pack(pady=(12, 2))

        ctk.CTkLabel(
            frame,
            text="Convierte entre bases numéricas o entre números arábigos y romanos.",
            text_color=TEXTO_CLARO,
        ).pack(pady=(0, 12))

    # ========================================================
    # PESTAÑAS: los dos módulos que pide la guía
    # ========================================================
    def crear_tabs(self):
        self.tabs = ctk.CTkTabview(
            self._contenedor_principal,
            height=360,
            fg_color="#111111",
            segmented_button_fg_color="#111111",
            segmented_button_selected_color=ACENTO,
            segmented_button_selected_hover_color="#b30000",
            segmented_button_unselected_color="#333333",
            segmented_button_unselected_hover_color="#555555",
            text_color=TEXTO_CLARO,
        )
        self.tabs.pack(fill="x", padx=15, pady=8)

        tab_dec = self.tabs.add("Decimal → Otra base")
        tab_a_dec = self.tabs.add("Otra base → Decimal")
        tab_romanos = self.tabs.add("Arábigo ↔ Romano")

        # Pasar los módulos dentro de las pestañas
        self.crear_modulo_decimal_a_base(tab_dec)
        self.crear_modulo_base_a_decimal(tab_a_dec)
        self.crear_modulo_romanos(tab_romanos)

    def crear_modulo_romanos(self, contenedor):
        ctk.CTkLabel(
            contenedor,
            text="Dirección de conversión:",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXTO_CLARO,
        ).pack(anchor="w", padx=20, pady=(18, 6))

        self.selector_modo_romano = ctk.CTkSegmentedButton(
            contenedor,
            values=["Arábigo → Romano", "Romano → Arábigo"],
            command=self.al_cambiar_modo_romano,
            selected_color=ACENTO,
            selected_hover_color="#b30000",
            text_color=TEXTO_CLARO,
        )
        self.selector_modo_romano.set("Arábigo → Romano")
        self.selector_modo_romano.pack(anchor="w", padx=20, pady=(0, 16))

        self.label_numero_romano = ctk.CTkLabel(
            contenedor,
            text="Número arábigo (1-3999):",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXTO_CLARO,
        )
        self.label_numero_romano.pack(anchor="w", padx=20, pady=(0, 4))

        self.entry_numero_romano = ctk.CTkEntry(
            contenedor,
            width=300,
            font=("Consolas", 16),
            placeholder_text="Ej: 2024"
        )
        self.entry_numero_romano.pack(anchor="w", padx=20, pady=(0, 16))

        ctk.CTkButton(
            contenedor,
            text="Convertir",
            **estilo_boton_principal(),
            command=self.ejecutar_conversion_romana,
            height=38,
        ).pack(anchor="w", padx=20, pady=(0, 10))

    def al_cambiar_modo_romano(self, modo):
        if modo == "Arábigo → Romano":
            self.label_numero_romano.configure(text="Número arábigo (1-3999):")
            self.entry_numero_romano.configure(placeholder_text="Ej: 2024")
        else:
            self.label_numero_romano.configure(text="Número romano:")
            self.entry_numero_romano.configure(placeholder_text="Ej: MMXXIV")

    # --------------------------------------------------------
    # MÓDULO 1: Decimal -> Binario / Octal / Hexadecimal
    # El usuario ESCRIBE el número decimal y ELIGE la base destino.
    # --------------------------------------------------------
    def crear_modulo_decimal_a_base(self, contenedor):
        ctk.CTkLabel(
            contenedor,
            text="Número decimal a convertir:",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXTO_CLARO,
        ).pack(anchor="w", padx=20, pady=(18, 4))

        self.entry_decimal = ctk.CTkEntry(
            contenedor, width=300, font=("Consolas", 16), placeholder_text="Ej: 156 o 45.75"
        )
        self.entry_decimal.pack(anchor="w", padx=20, pady=(0, 10))

        ctk.CTkLabel(
            contenedor,
            text="¿A qué sistema quieres convertirlo?",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXTO_CLARO,
        ).pack(anchor="w", padx=20, pady=(0, 6))

        # Solo se ofrecen los destinos que pide la guía (no incluye "Decimal").
        destinos = [n for n in self.nombres_sistemas if n != "Decimal"]
        self.selector_destino = ctk.CTkSegmentedButton(
            contenedor,
            values=destinos,
            selected_color=ACENTO,
            selected_hover_color="#b30000",
            text_color=TEXTO_CLARO,
        )
        self.selector_destino.set(destinos[0])
        self.selector_destino.pack(anchor="w", padx=20, pady=(0, 15))

        self.boton_decimal_convertir = ctk.CTkButton(
            contenedor,
            text="Convertir y mostrar procedimiento",
            **estilo_boton_principal(),
            command=self.ejecutar_decimal_a_base,
            height=38,
        )
        self.boton_decimal_convertir.pack(
            anchor="w", padx=20, pady=(0, 10)
        )

    # --------------------------------------------------------
    # MÓDULO 2: Binario / Octal / Decimal / Hexadecimal -> Decimal
    # El usuario ELIGE la base de origen y ESCRIBE el número en esa base.
    # Se muestra la combinación lineal que genera el número.
    # --------------------------------------------------------
    def crear_modulo_base_a_decimal(self, contenedor):
        ctk.CTkLabel(
            contenedor,
            text="¿En qué sistema está el número que vas a convertir?",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXTO_CLARO,
        ).pack(anchor="w", padx=20, pady=(18, 6))

        # Se ofrecen todas las bases definidas por el conversor.
        origenes = self.nombres_sistemas
        self.selector_origen = ctk.CTkSegmentedButton(
            contenedor,
            values=origenes,
            command=self.al_cambiar_origen,
            selected_color=ACENTO,
            selected_hover_color="#b30000",
            text_color=TEXTO_CLARO,
        )
        self.selector_origen.set(origenes[0])
        self.selector_origen.pack(anchor="w", padx=20, pady=(0, 16))

        self.label_numero_origen = ctk.CTkLabel(
            contenedor,
            text=f"Número en {origenes[0]}:",
            font=("Segoe UI", 14, "bold"),
            text_color=TEXTO_CLARO,
        )
        self.label_numero_origen.pack(anchor="w", padx=20, pady=(0, 4))

        self.entry_origen = ctk.CTkEntry(
            contenedor, width=300, font=("Consolas", 16), placeholder_text="Ej: 1011.01"
        )
        self.entry_origen.pack(anchor="w", padx=20, pady=(0, 20))

        ctk.CTkButton(
            contenedor,
            text="Convertir y mostrar combinación lineal",
            **estilo_boton_principal(),
            command=self.ejecutar_base_a_decimal,
            height=38,
        ).pack(anchor="w", padx=20, pady=(0, 10))

    def al_cambiar_origen(self, valor_seleccionado):
        self.label_numero_origen.configure(text=f"Número en {valor_seleccionado}:")

    # ========================================================
    # CONSOLA DE PROCEDIMIENTO (SOLO LECTURA)
    # ========================================================
    def crear_consola(self):
        frame = ctk.CTkFrame(
            self._contenedor_principal, **estilo_panel_contenedor()
        )
        frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        ctk.CTkLabel(
            frame, text="Procedimiento y resultado:", font=("Segoe UI", 13, "bold"), text_color=TEXTO_CLARO
        ).pack(anchor="w", padx=10, pady=(10, 0))

        contenedor_resultado, self.texto_resultado, self.zoom_resultado = (
            crear_consola_resultados(
                frame,
                tamano=14,
                wrap="word",
                height=130,
                al_copiar=(
                    self._recorrido.copia_completada
                    if self._recorrido is not None
                    else None
                ),
            )
        )
        contenedor_resultado.pack(fill="both", expand=True, padx=10, pady=10)
        self.contenedor_resultado = contenedor_resultado
        self.controles_zoom = contenedor_resultado.controles_zoom
        if self._recorrido is not None:
            self.zoom_resultado.agregar_observador(
                self._recorrido.zoom_cambiado
            )

    def _activar_recorrido(self):
        self.tabs.set("Decimal → Otra base")
        self._barra_navegacion.boton_ayuda.configure(state="disabled")
        self._barra_navegacion.boton_volver.configure(state="disabled")
        self._barra_navegacion.boton_cargar_ejemplo.configure(state="disabled")
        self.tabs._segmented_button.configure(state="disabled")
        self.selector_destino.configure(state="disabled")
        self.zoom_resultado.agregar_observador(
            self._actualizar_zoom_recorrido
        )
        self._recorrido.vista_abierta(self)

    def aplicar_paso_recorrido(self, estado, contenido):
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
            "campos": self.entry_decimal,
            "calcular": self.boton_decimal_convertir,
            "resultado": self.contenedor_resultado,
            "copiar": self.contenedor_resultado.barra.boton_copiar,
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
        self.boton_decimal_convertir.configure(
            state="normal" if estado == "calcular" else "disabled"
        )
        self.entry_decimal.configure(
            state=(
                "disabled"
                if estado in {"resultado", "copiar", "zoom"}
                else "normal"
            )
        )
        self._actualizar_zoom_recorrido(self.zoom_resultado.nivel)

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
            "campos": self.entry_decimal,
            "calcular": self.boton_decimal_convertir,
            "resultado": self.contenedor_resultado,
            "copiar": self.contenedor_resultado.barra.boton_copiar,
            "zoom": self.controles_zoom.boton_mas,
        }
        for clave, widget in widgets.items():
            self._resaltar_recorrido(widget, clave, False)

    def desactivar_recorrido(self):
        if self._recorrido is None:
            return
        self._recorrido = None
        self._limpiar_resaltados_recorrido()
        self.panel_recorrido.destroy()
        self.panel_recorrido = None
        self._barra_navegacion.boton_ayuda.configure(state="normal")
        self._barra_navegacion.boton_volver.configure(state="normal")
        self._barra_navegacion.boton_cargar_ejemplo.configure(state="normal")
        self.tabs._segmented_button.configure(state="normal")
        self.selector_destino.configure(state="normal")
        self.boton_decimal_convertir.configure(state="normal")
        self.entry_decimal.configure(state="normal")
        self._actualizar_zoom_recorrido(self.zoom_resultado.nivel)

    def terminar_recorrido(self, usar, otro, menu):
        if self._recorrido is None:
            return
        self._recorrido = None
        self._limpiar_resaltados_recorrido()
        self._barra_navegacion.boton_ayuda.configure(state="normal")
        self._barra_navegacion.boton_volver.configure(state="normal")
        self._barra_navegacion.boton_cargar_ejemplo.configure(state="normal")
        self.tabs._segmented_button.configure(state="normal")
        self.selector_destino.configure(state="normal")
        self.boton_decimal_convertir.configure(state="normal")
        self.entry_decimal.configure(state="normal")
        self._actualizar_zoom_recorrido(self.zoom_resultado.nivel)
        self.panel_recorrido.mostrar_fin(usar=usar, otro=otro, menu=menu)

    def cerrar_panel_fin_recorrido(self):
        if self.panel_recorrido is not None:
            self.panel_recorrido.destroy()
            self.panel_recorrido = None

    def mostrar_fin_recorrido(self):
        if self.panel_recorrido is not None:
            self.panel_recorrido.mostrar_fin()

    def mostrar_resultado(self, texto):
        reproducir_sonido_error(self, texto)
        escribir_consola(self.texto_resultado, texto)

    # ========================================================
    # EJECUCIÓN DE CADA MÓDULO
    # ========================================================
    @guarda_en_historial
    def ejecutar_decimal_a_base(self):
        try:
            numero = op_num.parsear_decimal(self.entry_decimal.get())
        except ValueError as e:
            self.mostrar_resultado(f"Error: {e}")
            return

        nombre_destino = self.selector_destino.get()
        base_destino = op_num.SISTEMAS[nombre_destino]

        resultado, procedimiento = op_num.convertir_decimal_a_base(
            numero, base_destino, nombre_destino
        )
        reporte = (
            f"=== RESULTADO ===\n{resultado}\n\n"
            f"=== PROCEDIMIENTO (divisiones/multiplicaciones sucesivas) ===\n{procedimiento}"
        )
        self.mostrar_resultado(reporte)
        if self._recorrido is not None:
            self._recorrido.calculo_completado(reporte)

    @guarda_en_historial
    def ejecutar_base_a_decimal(self):
        nombre_origen = self.selector_origen.get()
        base_origen = op_num.SISTEMAS[nombre_origen]
        numero_str = self.entry_origen.get().strip()

        try:
            resultado, procedimiento = op_num.convertir_a_decimal(
                numero_str, base_origen, nombre_origen
            )
        except ValueError as e:
            self.mostrar_resultado(f"Error: {e}")
            return

        self.mostrar_resultado(
            f"=== RESULTADO ===\n{resultado}\n\n"
            f"=== PROCEDIMIENTO (combinación lineal) ===\n{procedimiento}"
        )

    @guarda_en_historial
    def ejecutar_conversion_romana(self):
        entrada = self.entry_numero_romano.get()
        if self.selector_modo_romano.get() == "Arábigo → Romano":
            resultado, mensaje = self.calculadora_romana.arabigo_a_romano(entrada)
        else:
            resultado, mensaje = self.calculadora_romana.romano_a_arabigo(entrada)

        if resultado is None:
            self.mostrar_resultado(f"Error: {mensaje}")
            return

        self.mostrar_resultado(
            "=== RESULTADO ===\n"
            f"{entrada.strip()} = {resultado}\n\n"
            f"=== PASO A PASO ===\n"
            f"{"\n".join(mensaje)}"
        )


# ============================================================
# PRUEBA INDEPENDIENTE
# ============================================================
if __name__ == "__main__":
    app = ctk.CTk()
    app.withdraw()
    ventana = VistaSistemasNumericos(app)
    app.mainloop()