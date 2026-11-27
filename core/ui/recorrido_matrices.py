"""Pasos y condiciones específicas del recorrido de Matrices."""


class RecorridoMatrices:
    """Guía la resolución del ejemplo de sistema 3×3 existente."""

    modulo_id = "matriz"
    tarjeta = "Operaciones Básicas de Matrices"
    estado_inicial = "tarjeta"
    estado_vista_abierta = "ejemplo"
    estado_ejemplo = "ejemplo"
    estado_campos = "campos"
    estado_calculo = "calcular"
    estado_final = "zoom"
    total_pasos = 7
    permitir_recargar_ejemplo = True
    mensaje_ejemplo_incorrecto = (
        "Carga el ejemplo desde la barra superior para continuar con este recorrido."
    )
    mensaje_datos_incorrectos = (
        "El ejemplo requiere la matriz indicada, el Método Escalonado y formato "
        "Fracciones. Vuelve a cargar el ejemplo antes de continuar."
    )
    mensaje_calculo_incorrecto = (
        "El resultado no coincide con la solución del ejemplo (2, 3, -1). "
        "Restaura los datos del ejemplo y vuelve a resolver."
    )

    def contenido(self, estado, controlador):
        pasos = {
            "tarjeta": (
                1,
                "Operaciones Básicas de Matrices",
                "Abre esta herramienta para resolver un sistema lineal con la vista real.",
                False,
                False,
            ),
            "ejemplo": (
                2,
                "Cargar el ejemplo",
                "Pulsa «Cargar ejemplo» en la barra superior. Se llenará el sistema "
                "sin resolverlo; si ya escribiste datos, primero podrás decidir si "
                "quieres reemplazarlos.",
                True,
                False,
            ),
            "campos": (
                3,
                "Revisar entradas y formato",
                "El ejemplo contiene tres ecuaciones y cuatro columnas [A | b]. "
                "Usa «Método Escalonado» y «Fracciones»; la última columna son "
                "los términos independientes.",
                True,
                True,
            ),
            "calcular": (
                4,
                "Resolver el sistema",
                "Pulsa «Resolver Sistema». Si las entradas no son válidas, corrígelas; "
                "el recorrido solo avanzará al obtener la solución del ejemplo.",
                True,
                controlador.calculado,
            ),
            "resultado": (
                5,
                "Interpretar la solución",
                "El sistema tiene solución única: x₁ = 2, x₂ = 3 y x₃ = −1. "
                "La salida también muestra la eliminación por filas, la clasificación "
                "y la comprobación en las ecuaciones originales.",
                True,
                True,
            ),
            "copiar": (
                6,
                "Copiar el procedimiento",
                "Pulsa «Copiar resultados» en la consola para llevarte el procedimiento "
                "y la solución.",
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
            esperado = (
                ("2", "1", "-1", "8"),
                ("-3", "-1", "2", "-11"),
                ("-2", "1", "2", "-3"),
            )
            actual = tuple(
                tuple(entrada.get().strip() for entrada in fila)
                for fila in ventana.matriz_entries
            )
            return (
                actual == esperado
                and ventana.entry_m.get().strip() == "3"
                and ventana.entry_n.get().strip() == "3"
                and ventana.opcion_metodo.get() == "Método Escalonado"
                and ventana.opcion_numform.get() == "Fracciones"
            )
        except (AttributeError, TypeError):
            return False

    def validar_resultado(self, ventana, resultado):
        salida = resultado if isinstance(resultado, str) else ""
        return all(
            texto in salida
            for texto in (
                "SISTEMA CONSISTENTE DETERMINADO",
                "x1 = 2",
                "x2 = 3",
                "x3 = -1",
                "Comprobación exitosa",
            )
        )

    def abrir_calculadora(self, dashboard):
        dashboard.abrir_matrices()
