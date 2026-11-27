"""Pasos y condiciones específicas del recorrido de Bisección."""


class RecorridoBiseccion:
    """Define el contenido y el avance del primer recorrido disponible."""

    modulo_id = "metodos"
    tarjeta = "Métodos Numéricos"
    estado_inicial = "tarjeta"
    estado_vista_abierta = "ejemplo"
    estado_ejemplo = "ejemplo"
    estado_calculo = "calcular"
    estado_final = "zoom"
    total_pasos = 7
    mensaje_ejemplo_incorrecto = (
        "Para este recorrido, elige «Ej. 1» en el selector superior."
    )
    mensaje_datos_incorrectos = (
        "Carga «Ej. 1» de nuevo antes de continuar."
    )
    mensaje_calculo_incorrecto = (
        "El cálculo terminó, pero los datos no corresponden al Ej. 1. "
        "Carga el ejemplo antes de continuar."
    )

    def contenido(self, estado, controlador):
        pasos = {
            "tarjeta": (
                1,
                "Métodos Numéricos",
                "Abre Métodos Numéricos para continuar con Bisección.",
                False,
                False,
            ),
            "ejemplo": (
                2,
                "Cargar Ej. 1",
                "En la barra superior, abre «Cargar ejemplo...» y elige «Ej. 1». "
                "Se llenarán f(x), a, b y la tolerancia; todavía no se calcula.",
                True,
                False,
            ),
            "campos": (
                3,
                "Revisar datos iniciales",
                "El ejemplo usa f(x) = x**3 - 4*x - 9, a = 2, b = 3 y "
                "tolerancia = 1e-6. f(x) admite expresiones como 2x y x^2; "
                "a y b son los extremos del intervalo.",
                True,
                True,
            ),
            "calcular": (
                4,
                "Ejecutar Biseccionar",
                (
                    "Pulsa «Biseccionar» para calcular. Si los datos son "
                    "inválidos, corrígelos; el recorrido no avanzará."
                    if not controlador.calculado
                    else "El cálculo terminó correctamente. Pulsa «Siguiente» "
                    "para revisar la salida."
                ),
                True,
                controlador.calculado,
            ),
            "resultado": (
                5,
                "Leer el resultado",
                self._resumen_resultado(controlador.resultado),
                True,
                True,
            ),
            "copiar": (
                6,
                "Copiar el informe",
                "Pulsa «Copiar resultados» sobre la consola para copiar el "
                "procedimiento y la tabla.",
                True,
                controlador.copiado,
            ),
            "zoom": (
                7,
                "Probar el zoom",
                "Pulsa «+» para ampliar la salida. Al terminar, podrás usar "
                "la herramienta, elegir otro tutorial o ir al Dashboard.",
                True,
                False,
            ),
        }
        paso, titulo, descripcion, anterior, siguiente = pasos[estado]
        return {
            "paso": paso,
            "total": self.total_pasos,
            "titulo": titulo,
            "descripcion": descripcion,
            "anterior": anterior,
            "siguiente": siguiente,
        }

    @staticmethod
    def _resumen_resultado(resultado):
        if not resultado:
            return (
                "La salida muestra una raíz aproximada, su residuo, el criterio "
                "de parada y la tabla de iteraciones."
            )
        residuo = abs(resultado["f_raiz"])
        return (
            f"Raíz aproximada: x ≈ {resultado['raiz']:.12g}; "
            f"|f(x)| = {residuo:.8e}; iteraciones: {resultado['iteraciones']}. "
            f"Criterio: «{resultado['criterio_paro']}». Revisa la tabla."
        )

    def siguiente(self, estado):
        return {
            "campos": "calcular",
            "calcular": "resultado",
            "resultado": "copiar",
            "copiar": "zoom",
        }.get(estado)

    def anterior(self, estado):
        return {
            "campos": "ejemplo",
            "calcular": "campos",
            "resultado": "calcular",
            "copiar": "resultado",
            "zoom": "copiar",
        }.get(estado)

    def validar_avance(self, estado, ventana):
        if estado != "campos":
            return True
        try:
            from core.ui.vista_metodos_numericos import VistaMetodosNumericos

            panel = ventana._paneles["Método de Bisección"]
            ejemplo = VistaMetodosNumericos.EJEMPLOS["Ej. 1"]
            return (
                panel.funcion_var.get().strip() == ejemplo["funcion"]
                and panel.entradas["a"].get().strip() == "2"
                and panel.entradas["b"].get().strip() == "3"
                and float(panel.entradas["tolerancia"].get()) == 1e-6
            )
        except (AttributeError, KeyError, TypeError, ValueError):
            return False

    def abrir_calculadora(self, dashboard):
        dashboard.abrir_metodos_numericos()
