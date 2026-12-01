# ============================================================
# VISTA - CÁLCULO DE LÍMITES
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
# Importamos la lógica pura (ajusta la ruta si es necesario)
from core.limites import operaciones_limites as op_lim
from core.ui.tema import (
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
    estilo_boton_secundario,
    estilo_consola_resultado,
    estilo_panel_contenedor,
)

class VistaLimites(ctk.CTkToplevel):

    def __init__(self, master=None):
        super().__init__(master)
        self.configure(fg_color=FONDO_CALCULADORA)

        self.master_dashboard = master
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        
        self.title("Límites y Continuidad")
        self.geometry("900x700")

        # Variable de control
        self.direccion_var = ctk.StringVar(value="bilateral")

        # Generar Interfaz
        self.crear_frame_superior()
        self.crear_frame_inferior()
        instalar_navegacion(self, "limites", al_cargar_ejemplo=self.cargar_ejemplo)

    def cargar_ejemplo(self):
        """Carga lím sin(x)/x cuando x → 0; no ejecuta el cálculo."""
        ejemplo = ["sin(x)/x", "0"]
        actuales = [self.entry_fx.get(), self.entry_c.get()]
        if actuales != ["(x**2 - 1)/(x - 1)", "1"] and not confirmar_reemplazo(self, actuales, ejemplo):
            return False
        escribir_campo(self.entry_fx, ejemplo[0])
        escribir_campo(self.entry_c, ejemplo[1])
        self.direccion_var.set("bilateral")
        self.mostrar_resultado("Ejemplo cargado: lím sin(x)/x cuando x → 0. Pulse «Evaluar Límite».")
        return True

    def limpiar_entradas(self):
        self.entry_fx.delete(0, "end")
        self.entry_c.delete(0, "end")
        self.entry_fx.focus_set()

    def al_cerrar(self):
        if self.master_dashboard is not None:
            self.master_dashboard.deiconify()
        self.destroy()

    # ========================================================
    # FRAME SUPERIOR (ENTRADA DE DATOS)
    # ========================================================
    def crear_frame_superior(self):
        self.frame_sup = ctk.CTkFrame(self, **estilo_panel_contenedor())
        self.frame_sup.pack(fill="x", padx=15, pady=15)

        titulo = ctk.CTkLabel(
            self.frame_sup, 
            text="Evaluación de Límites y Continuidad", 
            font=("Arial", 24, "bold")
        )
        titulo.pack(pady=10)

        # Instrucciones de uso del evaluador numerico
        ayuda_texto = (
            "Guía de sintaxis matemática:\n"
            "• Potencias: Usa doble asterisco (x**2)\n"
            "• Funciones: sin(x), cos(x), tan(x), log(x), exp(x)\n"
            "• Constantes: pi, e. Infinito: escribe 'inf'"
        )
        ctk.CTkLabel(self.frame_sup, text=ayuda_texto, text_color=TEXTO_CLARO, justify="left").pack(pady=(0, 15))

        # Cuadro de Entradas
        frame_inputs = ctk.CTkFrame(self.frame_sup, fg_color="transparent")
        frame_inputs.pack(pady=10)

        # Entrada para la función
        ctk.CTkLabel(frame_inputs, text="Función f(x) =", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.entry_fx = ctk.CTkEntry(frame_inputs, width=350, font=("Consolas", 14), placeholder_text="Ej: (x**2 - 1)/(x - 1)")
        self.entry_fx.grid(row=0, column=1, padx=10, pady=10)
        self.entry_fx.insert(0, "(x**2 - 1)/(x - 1)")

        # Entrada para la tendencia de 'x'
        ctk.CTkLabel(frame_inputs, text="x tiende a ->", font=("Arial", 14, "bold")).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.entry_c = ctk.CTkEntry(frame_inputs, width=120, font=("Consolas", 14), placeholder_text="Ej: 1 o oo")
        self.entry_c.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        self.entry_c.insert(0, "1")

        # Selectores Laterales
        frame_radios = ctk.CTkFrame(self.frame_sup, fg_color="transparent")
        frame_radios.pack(pady=15)
        
        ctk.CTkLabel(frame_radios, text="Dirección de evaluación:").pack(side="left", padx=10)
        ctk.CTkRadioButton(frame_radios, text="Bilateral", variable=self.direccion_var, value="bilateral").pack(side="left", padx=10)
        ctk.CTkRadioButton(frame_radios, text="Izquierda (x -> c⁻)", variable=self.direccion_var, value="izquierda").pack(side="left", padx=10)
        ctk.CTkRadioButton(frame_radios, text="Derecha (x -> c⁺)", variable=self.direccion_var, value="derecha").pack(side="left", padx=10)

    # ========================================================
    # FRAME INFERIOR (CONSOLA INTEGADA)
    # ========================================================
    def crear_frame_inferior(self):
        self.frame_inf = ctk.CTkFrame(self, **estilo_panel_contenedor())
        self.frame_inf.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        botones_frame = ctk.CTkFrame(self.frame_inf, fg_color="transparent")
        botones_frame.pack(pady=10)

        boton_calcular = ctk.CTkButton(botones_frame, text="Evaluar Límite", **estilo_boton_principal(), command=self.ejecutar_calculo)
        boton_calcular.grid(row=0, column=0, padx=10)

        boton_limpiar = ctk.CTkButton(botones_frame, text="Limpiar entradas", **estilo_boton_secundario(), command=self.limpiar_entradas)
        boton_limpiar.grid(row=0, column=1, padx=10)

        contenedor_resultado, self.texto_resultado, self.zoom_resultado = (
            crear_consola_resultados(self.frame_inf, tamano=14, wrap="word")
        )
        contenedor_resultado.pack(fill="both", expand=True, padx=10, pady=10)

    # ========================================================
    # EJECUCIÓN LÓGICA
    # ========================================================
    @guarda_en_historial
    def ejecutar_calculo(self):
        funcion = self.entry_fx.get().strip()
        punto = self.entry_c.get().strip()
        direccion = self.direccion_var.get()

        if not funcion or not punto:
            vacio = self.entry_fx if not funcion else self.entry_c
            nombre = "la función f(x)" if not funcion else "el punto c"
            self.mostrar_resultado(f"Error: ⚠ Falta {nombre}. Escríbalo en el campo resaltado.")
            marcar_error_campo(vacio)
            return

        # Llamar al evaluador numérico propio
        resultado = op_lim.calcular_limite(funcion, punto, direccion)
        self.mostrar_resultado(resultado)

    def mostrar_resultado(self, texto):
        reproducir_sonido_error(self, texto)
        escribir_consola(self.texto_resultado, texto)

# ============================================================
# PRUEBA INDEPENDIENTE
# ============================================================
if __name__ == "__main__":
    app = ctk.CTk()
    app.withdraw()
    ventana = VistaLimites(app)
    app.mainloop()