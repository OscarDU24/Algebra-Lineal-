"""Pasos y condiciones específicas del recorrido de Sistemas Numéricos."""


class RecorridoSistemasNumericos:
    """Guía la conversión decimal a binario con el conversor existente."""

    modulo_id = "numerica"
    tarjeta = "Sistemas numéricos"
    estado_inicial = "tarjeta"
    estado_vista_abierta = "ejemplo"
    estado_ejemplo = "ejemplo"
    estado_campos = "campos"
    estado_calculo = "calcular"
    estado_final = "zoom"
    total_pasos = 7
    permitir_recargar_ejemplo = True
    mensaje_ejemplo_incorrecto = (
        "Para este recorrido, carga el ejemplo desde la pestaña "
        "«Decimal → Otra base»."
    )
    mensaje_datos_incorrectos = (
        "El ejemplo requiere 45.75 en Decimal → Binario. Vuelve a cargarlo "
        "antes de continuar."
    )
    mensaje_calculo_incorrecto = (
        "El resultado no coincide con 101101.11. Restaura el ejemplo y vuelve "
        "a convertir."
    )

    def contenido(self, estado, controlador):
        pasos = {
            "tarjeta": (
                1,
                "Sistemas Numéricos",
                "Abre el conversor para practicar una conversión entre bases numéricas.",
                False,
                False,
            ),
            "ejemplo": (
                2,
                "Cargar el ejemplo",
                "En «Decimal → Otra base», pulsa «Cargar ejemplo». Se cargarán "
                "45.75 y el destino Binario; todavía no se convierte.",
                True,
                False,
            ),
            "campos": (
                3,
                "Revisar la entrada",
                "Comprueba que el número decimal es 45.75 y el destino es Binario. "
                "Puedes escribir decimales con punto; el ejemplo contiene una "
                "parte entera y una fraccionaria.",
                True,
                True,
            ),
            "calcular": (
                4,
                "Convertir a binario",
                "Pulsa «Convertir y mostrar procedimiento». Una entrada inválida "
                "no hará avanzar el recorrido.",
                True,
                controlador.calculado,
            ),
            "resultado": (
                5,
                "Interpretar el resultado",
                "45.75 en base 10 es 101101.11 en base 2. La consola separa el "
                "resultado del procedimiento de conversiones sucesivas.",
                True,
                True,
            ),
            "copiar": (
                6,
                "Copiar la conversión",
                "Pulsa «Copiar resultados» en la consola para copiar el resultado "
                "y su procedimiento.",
                True,
                controlador.copiado,
            ),
            "zoom": (
                7,
                "Ampliar la salida",
                "Pulsa «+» en los controles de zoom. Al terminar podrás usar la "
                "herramienta, elegir otro tutorial o volver al Dashboard.",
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
            return (
                ventana.tabs.get() == "Decimal → Otra base"
                and ventana.entry_decimal.get().strip() == "45.75"
                and ventana.selector_destino.get() == "Binario"
            )
        except AttributeError:
            return False

    def validar_resultado(self, _ventana, resultado):
        return isinstance(resultado, str) and "101101.11" in resultado

    def abrir_calculadora(self, dashboard):
        dashboard.abrir_sistemas_numericos()
