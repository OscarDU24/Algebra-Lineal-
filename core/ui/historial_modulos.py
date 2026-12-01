"""Cómo lee y vuelve a llenar sus casillas cada módulo para el historial.

Cada adaptador trabaja con los datos tal como se escribieron y no calcula:
al cargar un ejercicio, el estudiante revisa los datos y pulsa el botón.
"""

import re

from core.ui.navegacion import escribir_campo, rellenar
from core.ui.zoom_resultados import escribir_consola

LARGO_RESULTADO = 160


def _valores(entradas):
    return [entrada.get().strip() for entrada in entradas]


def _tabla(filas):
    return [_valores(fila) for fila in filas]


def _llenar(entradas, valores):
    rellenar([entradas], [valores])


def _tamano(matriz):
    return f"{len(matriz)}×{len(matriz[0]) if matriz else 0}"


def _recortar(texto):
    texto = " ".join(texto.split())
    if len(texto) <= LARGO_RESULTADO:
        return texto
    return texto[: LARGO_RESULTADO - 1] + "…"


def _buscar(patron, texto):
    encontrado = re.findall(patron, texto, re.MULTILINE)
    return encontrado[-1].strip() if encontrado else None


def _ultimo_bloque(texto):
    """Última matriz del texto en una línea, o la última línea con contenido."""
    lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]
    if not lineas:
        return ""
    # Vector en vertical: «b = [», un valor por línea y «]».
    if lineas[-1] == "]":
        inicio = max(i for i, linea in enumerate(lineas) if linea.endswith("["))
        return f"{lineas[inicio]} {', '.join(lineas[inicio + 1 : -1])} ]"
    filas = []
    for linea in reversed(lineas):
        if not linea.startswith("["):
            break
        filas.insert(0, linea)
    if len(filas) < 2:
        return lineas[-1]
    return "[ " + "; ".join(" ".join(f.strip("[] ").split()) for f in filas) + " ]"


def _resultado_sistema(texto):
    en_mayusculas = texto.upper()
    if "SISTEMA INCONSISTENTE" in en_mayusculas:
        return "Sin solución"
    if "CONSISTENTE INDETERMINADO" in en_mayusculas:
        libres = _buscar(r"Variables libres: (.+)$", texto) or ""
        libres = libres.strip("[]").replace("'", "")
        return f"Infinitas soluciones · variables libres: {libres}"
    final = re.split(r"SOLUCIÓN ÚNICA:|Solución Única Encontrada ---", texto)[-1]
    valores = re.findall(r"^\s*([a-z]\d*) = (\S+)\s*$", final, re.MULTILINE)
    return ", ".join(f"{n} = {valor}" for n, valor in valores) or _ultimo_bloque(texto)


class Adaptador:
    modulo = ""
    boton = "Calcular"
    # Método del Dashboard que abre el módulo y, si es una ventana secundaria,
    # el método de la ventana principal que la abre.
    abrir = ""
    abrir_secundaria = None
    nombre_consola = "texto_resultado"

    def operacion(self, ventana, accion):
        """Operación resuelta por el método ``accion``; None si no se guarda."""
        return self.modulo

    def operaciones_iniciales(self, ventana, panel):
        """Operaciones cuyas casillas traen valores al abrir la ventana."""
        return (self.operacion(ventana, ""),)

    def leer(self, ventana, operacion):
        raise NotImplementedError

    def aplicar(self, ventana, datos):
        raise NotImplementedError

    def tipo(self, datos):
        return datos["operacion"]

    def resultado(self, datos, texto):
        """Resultado corto; None si no hubo un cálculo que guardar."""
        return _ultimo_bloque(texto)

    def consola(self, ventana, operacion):
        return getattr(ventana, self.nombre_consola)

    def mostrar(self, ventana, datos, texto):
        escribir_consola(self.consola(ventana, datos["operacion"]), texto)

    def nombre_boton(self, datos):
        return self.boton


class Sistemas(Adaptador):
    modulo = "Sistemas de Ecuaciones"
    boton = "Calcular y Analizar"
    abrir = "abrir_sistemas"
    SISTEMA = "Sistema (Ax = b)"

    def operacion(self, v, accion):
        return v.modo_actual.get()

    def leer(self, v, operacion):
        datos = {"operacion": operacion, "A": _tabla(v.entries_A)}
        if operacion == self.SISTEMA:
            datos["b"] = _valores(v.entries_b)
            datos["metodo"] = v.selector_metodo_sistema.get()
            datos["formato"] = v.selector_formato.get()
        return datos

    def aplicar(self, v, datos):
        escribir_campo(v.entry_filas, str(len(datos["A"])))
        escribir_campo(v.entry_columnas, str(len(datos["A"][0])))
        if v.modo_actual.get() != datos["operacion"]:
            v.modo_actual.set(datos["operacion"])
            v.cambiar_modo(datos["operacion"])
        else:
            v.generar_cuadricula()
        rellenar(v.entries_A, datos["A"])
        if datos["operacion"] == self.SISTEMA:
            _llenar(v.entries_b, datos["b"])
            v.selector_metodo_sistema.set(datos["metodo"])
            v.selector_formato.set(datos["formato"])
        v.actualizar_previsualizacion()

    def mostrar(self, v, datos, texto):
        # También olvida el último sistema: cambiar el formato no lo recalcula.
        v.mostrar_resultado(texto)

    def tipo(self, datos):
        if datos["operacion"] != self.SISTEMA:
            return f"Independencia · {len(datos['A'][0])} vectores"
        return f"{datos['metodo']} · {_tamano(datos['A'])}"

    def resultado(self, datos, texto):
        if datos["operacion"] == self.SISTEMA:
            return _resultado_sistema(texto)
        if "LINEALMENTE INDEPENDIENTES" in texto:
            return "Linealmente independientes"
        return "Linealmente dependientes"


class Matrices(Adaptador):
    modulo = "Operaciones Básicas de Matrices"
    abrir = "abrir_matrices"
    nombre_consola = "txt_resultados"
    PURA = "Matriz pura (A⁻¹)"

    def operacion(self, v, accion):
        return v.opcion_metodo.get()

    def leer(self, v, operacion):
        return {
            "operacion": operacion,
            "matriz": _tabla(v.matriz_entries),
            "con_b": operacion != self.PURA or bool(v.incluir_b_variable.get()),
            "formato": v.opcion_numform.get(),
        }

    def aplicar(self, v, datos):
        matriz, con_b = datos["matriz"], datos["con_b"]
        escribir_campo(v.entry_m, str(len(matriz)))
        escribir_campo(v.entry_n, str(len(matriz[0]) - (1 if con_b else 0)))
        v.opcion_metodo.set(datos["operacion"])
        v.al_cambiar_metodo(datos["operacion"])
        if datos["operacion"] == self.PURA:
            v.incluir_b_variable.set(con_b)
            v.btn_resolver.configure(text=self.nombre_boton(datos))
        v.opcion_numform.set(datos["formato"])
        v.generar_cuadricula_matriz()
        rellenar(v.matriz_entries, matriz)
        v.actualizar_previsualizacion()

    def mostrar(self, v, datos, texto):
        v._escribir_en_visor(texto)

    def nombre_boton(self, datos):
        if datos["operacion"] != self.PURA:
            return "Resolver Sistema"
        return "Resolver Ax = b con A⁻¹" if datos["con_b"] else "Calcular inversa"

    def tipo(self, datos):
        nombre = datos["operacion"]
        if nombre == self.PURA:
            nombre = "Ax = b con A⁻¹" if datos["con_b"] else "Inversa"
        filas = datos["matriz"]
        if datos["con_b"]:
            filas = [fila[:-1] for fila in filas]
        return f"{nombre} · {_tamano(filas)}"

    def resultado(self, datos, texto):
        if datos["operacion"] != self.PURA:
            return _resultado_sistema(texto)
        if "no existe A⁻¹" in texto:
            return "det(A) = 0 · no tiene inversa"
        if datos["con_b"]:
            soluciones = dict(
                re.findall(r"^\s*(x\d+) = (?:.*= )?(\S+)\s*$", texto, re.MULTILINE)
            )
            if soluciones:
                return ", ".join(f"{n} = {valor}" for n, valor in soluciones.items())
        determinante = _buscar(r"det\(A\) = (?:.*= )?(\S+)\s*$", texto)
        return "Inversa calculada" + (
            f" · det(A) = {determinante}" if determinante else ""
        )


class OperacionesMatrices(Adaptador):
    modulo = "Operaciones entre Matrices"
    abrir = "abrir_matrices"
    abrir_secundaria = "abrir_operaciones_matrices"

    def operacion(self, v, accion):
        return v.menu_operacion.get()

    def leer(self, v, operacion):
        # Solo las matrices marcadas con «Usar» forman parte del ejercicio.
        datos = {
            "operacion": operacion,
            "matrices": {
                chr(ord("A") + indice): _tabla(v.entradas_matrices[indice])
                for indice in v._indices_seleccionados()
            },
            "formato": v.menu_formato.get(),
        }
        if operacion == "Combinación lineal":
            datos["coeficientes"] = {
                nombre: v.entradas_coeficientes[ord(nombre) - ord("A")].get().strip()
                for nombre in datos["matrices"]
            }
        return datos

    def aplicar(self, v, datos):
        nombres = {ord(nombre) - ord("A"): nombre for nombre in datos["matrices"]}
        primera = next(iter(datos["matrices"].values()))
        coeficientes = datos.get("coeficientes", {})
        escribir_campo(v.entrada_filas, str(len(primera)))
        escribir_campo(v.entrada_columnas, str(len(primera[0])))
        escribir_campo(v.entrada_cantidad, str(max(2, max(nombres) + 1)))
        v.menu_operacion.set(datos["operacion"])
        if not v.generar_matrices():
            raise ValueError("no se pudieron crear las matrices")
        # Los coeficientes sin marcar están bloqueados: se marcan todos para
        # poder escribir y al final se deja la selección guardada.
        for variable in v.variables_uso:
            variable.set(True)
        v._actualizar_coeficientes()
        for indice, entradas in enumerate(v.entradas_matrices):
            nombre = nombres.get(indice)
            vacia = [[""] * len(fila) for fila in entradas]
            rellenar(entradas, datos["matrices"].get(nombre, vacia))
            if nombre in coeficientes:
                escribir_campo(v.entradas_coeficientes[indice], coeficientes[nombre])
        for indice, variable in enumerate(v.variables_uso):
            variable.set(indice in nombres)
        v._actualizar_coeficientes()

    def tipo(self, datos):
        nombres = list(datos["matrices"])
        if "coeficientes" not in datos:
            union = " - " if datos["operacion"] == "Resta" else " + "
            return f"{datos['operacion']} · {union.join(nombres)}"
        expresion = ""
        for nombre in nombres:
            coeficiente = datos["coeficientes"][nombre].replace("−", "-")
            negativo = coeficiente.startswith("-")
            numero = coeficiente.lstrip("+-").strip()
            if expresion:
                expresion += " - " if negativo else " + "
            elif negativo:
                expresion = "-"
            expresion += ("" if numero == "1" else numero) + nombre
        return f"Combinación · {expresion}"


class Determinantes(Adaptador):
    modulo = "Determinantes"
    abrir = "abrir_determinantes"

    def operacion(self, v, accion):
        return v.menu_metodo.get()

    def leer(self, v, operacion):
        return {
            "operacion": operacion,
            "matriz": _tabla(v.entradas_matriz),
            "formato": v.menu_formato.get(),
        }

    def aplicar(self, v, datos):
        escribir_campo(v.entrada_orden, str(len(datos["matriz"])))
        v.generar_matriz()
        rellenar(v.entradas_matriz, datos["matriz"])
        v.menu_metodo.set(datos["operacion"])
        v.menu_formato.set(datos["formato"])
        v.actualizar_eficiencia()

    def tipo(self, datos):
        return f"{datos['operacion']} · {_tamano(datos['matriz'])}"

    def resultado(self, datos, texto):
        determinante = texto.split("\n\nMATRIZ INVERSA")[0]
        valor = _buscar(r"det\(A\) = (?:.*= )?(\S+)\s*$", determinante)
        return f"det(A) = {valor}" if valor else _ultimo_bloque(determinante)


class Vectores(Adaptador):
    modulo = "Operaciones Vectoriales"
    abrir = "abrir_vectores"
    nombre_consola = "txt_resultados"

    def operacion(self, v, accion):
        return v.opcion_operacion.get()

    def leer(self, v, operacion):
        datos = {"operacion": operacion, "formato": v.opcion_numform.get()}
        if v.vector_entries:
            datos["vectores"] = _tabla(v.vector_entries)
        if v.matriz_entries:
            datos["matriz"] = _tabla(v.matriz_entries)
        if v.vector_b_entries:
            datos["b"] = _valores(v.vector_b_entries)
        if operacion == "Multiplicación por escalar":
            datos["escalar"] = v.entry_escalar.get().strip()
        return datos

    def aplicar(self, v, datos):
        if "matriz" in datos:
            primera, segunda = len(datos["matriz"]), len(datos["matriz"][0])
        else:
            primera, segunda = len(datos["vectores"][0]), len(datos["vectores"])
        escribir_campo(v.entry_dimension, str(primera))
        escribir_campo(v.entry_dimension_secundaria, str(segunda))
        v.opcion_operacion.set(datos["operacion"])
        v.cambiar_operacion(datos["operacion"])
        rellenar(v.vector_entries, datos.get("vectores", []))
        rellenar(v.matriz_entries, datos.get("matriz", []))
        _llenar(v.vector_b_entries, datos.get("b", []))
        if "escalar" in datos:
            escribir_campo(v.entry_escalar, datos["escalar"])
        v.opcion_numform.set(datos["formato"])
        v.actualizar_previsualizacion()

    def mostrar(self, v, datos, texto):
        v._escribir_en_visor(texto)

    def tipo(self, datos):
        if "matriz" in datos:
            return f"{datos['operacion']} · {_tamano(datos['matriz'])}"
        vectores = datos["vectores"]
        if datos["operacion"] in ("Independencia lineal", "Combinación lineal"):
            return f"{datos['operacion']} · {len(vectores)} vectores"
        return f"{datos['operacion']} · R{len(vectores[0])}"

    def resultado(self, datos, texto):
        if datos["operacion"] == "Independencia lineal":
            if "linealmente independiente" in texto:
                return "Linealmente independientes"
            return "Linealmente dependientes"
        if "b no pertenece" in texto:
            return "b no pertenece al espacio generado"
        return _ultimo_bloque(texto)


class EcuacionesMatriciales(Adaptador):
    modulo = "Ecuaciones Matriciales"
    abrir = "abrir_ec_matriciales"
    BANCO = "Operaciones elementales (matrices del banco)"
    COMBINACION = "Combinación lineal"
    _VENTANAS = {"Tabla de Intercambio", "Flujo de Red", "Matrices Particionadas"}
    _CON_ESCALAR = {"c(u)", "A(cu)", "A(cu) = c(Au)", "Matriz por escalar (cA)"}

    def operacion(self, v, accion):
        operacion = v.menu_operacion.get()
        if operacion in self._VENTANAS:
            return None
        # La combinación se resuelve en la ventana de escalares, no al abrirla.
        if accion == "accion_calcular" and operacion == self.COMBINACION:
            return None
        if accion == "escalares" and operacion != self.COMBINACION:
            return None
        return operacion

    def leer(self, v, operacion):
        datos = {
            "operacion": operacion,
            "matrices": [_tabla(matriz) for matriz in v.matrices_entradas],
            "vectores": _tabla(v.vector_entries),
            "b": _valores(v.vector_b_entries),
            "formato": v.menu_formato.get(),
        }
        if operacion in self._CON_ESCALAR:
            datos["escalar"] = v.entry_escalar.get().strip()
        if operacion == self.COMBINACION:
            datos["escalares"] = list(v._escalares_combinacion)
        if operacion == self.BANCO:
            datos["banco"] = [[e, list(c)] for e, c in v._operaciones_ejemplo or ()]
        return datos

    def aplicar(self, v, datos):
        operacion, matrices = datos["operacion"], datos["matrices"]
        v.menu_operacion.set(operacion)
        v.cambiar_operacion(operacion)
        if matrices:
            escribir_campo(v.entry_filas, str(len(matrices[0])))
            escribir_campo(v.entry_columnas, str(len(matrices[0][0])))
        else:
            escribir_campo(v.entry_dimension_vector, str(len(datos["vectores"][0])))
        cantidad = len(matrices if operacion == self.BANCO else datos["vectores"])
        if cantidad:
            escribir_campo(v.entry_cantidad_vectores, str(cantidad))
        if operacion == self.BANCO:
            v._operaciones_ejemplo = tuple((e, tuple(c)) for e, c in datos["banco"])
        v.generar_datos()
        for entradas, valores in zip(v.matrices_entradas, matrices):
            rellenar(entradas, valores)
        rellenar(v.vector_entries, datos["vectores"])
        _llenar(v.vector_b_entries, datos["b"])
        if "escalar" in datos:
            escribir_campo(v.entry_escalar, datos["escalar"])
        v.menu_formato.set(datos["formato"])
        v.actualizar_previsualizacion()

    def mostrar(self, v, datos, texto):
        if datos.get("escalares"):
            texto += f"\nEscalares que usó: {', '.join(datos['escalares'])}."
        v.mostrar_resultado(texto)

    def tipo(self, datos):
        if datos["operacion"] == self.BANCO:
            return "Banco · " + ", ".join(e for e, _ in datos["banco"])
        if datos["matrices"]:
            return f"{datos['operacion']} · {_tamano(datos['matrices'][0])}"
        vectores = datos["vectores"]
        if datos["operacion"] == self.COMBINACION:
            return f"{datos['operacion']} · {len(vectores)} vectores"
        return f"{datos['operacion']} · R{len(vectores[0])}"

    def resultado(self, datos, texto):
        if "No se cumple la igualdad" in texto:
            return "No se cumple la igualdad"
        if " = " in datos["operacion"] and datos["operacion"] != "Resolver Ax = b":
            return "Se cumple la igualdad"
        if datos["operacion"] == "Resolver Ax = b":
            if "Clasificación: unica" in texto:
                return _ultimo_bloque(texto.split("\n\nComprobación")[0])
            if "Clasificación: infinitas" in texto:
                return "Infinitas soluciones"
            return "Sin solución"
        return _ultimo_bloque(texto)


class Limites(Adaptador):
    modulo = "Límites"
    boton = "Evaluar Límite"
    abrir = "abrir_limites"

    def operacion(self, v, accion):
        return v.direccion_var.get()

    def leer(self, v, operacion):
        return {
            "operacion": operacion,
            "funcion": v.entry_fx.get().strip(),
            "punto": v.entry_c.get().strip(),
        }

    def aplicar(self, v, datos):
        escribir_campo(v.entry_fx, datos["funcion"])
        escribir_campo(v.entry_c, datos["punto"])
        v.direccion_var.set(datos["operacion"])

    def tipo(self, datos):
        lado = {"izquierda": "⁻", "derecha": "⁺"}.get(datos["operacion"], "")
        return f"x → {datos['punto']}{lado} · {datos['funcion']}"

    def resultado(self, datos, texto):
        return _buscar(r"^\[>\] RESULTADO[^:]*: (.+)$", texto) or _ultimo_bloque(texto)


class SistemasNumericos(Adaptador):
    modulo = "Sistemas Numéricos"
    boton = "Convertir"
    abrir = "abrir_sistemas_numericos"
    _A_BASE = "Decimal → Otra base"
    _A_DECIMAL = "Otra base → Decimal"
    _ROMANO = "Arábigo ↔ Romano"
    _ACCIONES = {
        "ejecutar_decimal_a_base": _A_BASE,
        "ejecutar_base_a_decimal": _A_DECIMAL,
        "ejecutar_conversion_romana": _ROMANO,
    }

    def operacion(self, v, accion):
        return self._ACCIONES[accion]

    def operaciones_iniciales(self, v, panel):
        return tuple(self._ACCIONES.values())

    def _campos(self, v, operacion):
        return {
            self._A_BASE: (v.entry_decimal, v.selector_destino, None),
            self._A_DECIMAL: (v.entry_origen, v.selector_origen, v.al_cambiar_origen),
            self._ROMANO: (
                v.entry_numero_romano,
                v.selector_modo_romano,
                v.al_cambiar_modo_romano,
            ),
        }[operacion]

    def leer(self, v, operacion):
        entrada, selector, _ = self._campos(v, operacion)
        return {
            "operacion": operacion,
            "numero": entrada.get().strip(),
            "opcion": selector.get(),
        }

    def aplicar(self, v, datos):
        entrada, selector, al_cambiar = self._campos(v, datos["operacion"])
        v.tabs.set(datos["operacion"])
        selector.set(datos["opcion"])
        if al_cambiar is not None:
            al_cambiar(datos["opcion"])
        escribir_campo(entrada, datos["numero"])

    def mostrar(self, v, datos, texto):
        v.mostrar_resultado(texto)

    def tipo(self, datos):
        nombre = {
            self._A_BASE: f"Decimal → {datos['opcion']}",
            self._A_DECIMAL: f"{datos['opcion']} → Decimal",
        }.get(datos["operacion"], datos["opcion"])
        return f"{nombre} · {datos['numero']}"

    def resultado(self, datos, texto):
        return _buscar(r"^=== RESULTADO ===\n(.+)$", texto) or _ultimo_bloque(texto)


class MetodosNumericos(Adaptador):
    modulo = "Métodos Numéricos"
    abrir = "abrir_metodos_numericos"
    ABIERTOS = "Métodos Abiertos"
    PANEL_ERRORES = "Análisis de Errores"
    # operación: (panel, campos de panel.entradas)
    _CON_FUNCION = {
        "Bisección": ("Método de Bisección", ("a", "b", "tolerancia")),
        "Regula Falsi": (
            "Método Regula Falsi", ("a", "b", "tolerancia", "max_iteraciones")
        ),
        "Newton-Raphson": (ABIERTOS, ("x0", "tolerancia", "max_iteraciones")),
        "Secante": (ABIERTOS, ("x0", "x1", "tolerancia", "max_iteraciones")),
    }
    # pestaña: (acción, campos del panel, consola, botón)
    _ERRORES = {
        "Errores": (
            "calcular_errores",
            ("campo_aproximado", "campo_exacto"),
            "salida_errores",
            "Calcular errores",
        ),
        "Propagación": (
            "calcular_propagacion",
            ("campo_funcion", "campo_x", "campo_delta_x"),
            "salida_propagacion",
            "Propagar error",
        ),
        "Truncamiento y redondeo": (
            "calcular_redondeo",
            ("campo_valor", "campo_k"),
            "salida_redondeo",
            "Comparar",
        ),
        "Gauss-Jordan": (
            "calcular_verificacion",
            (),
            "salida_verificacion",
            "Comparar inversas",
        ),
    }

    def operacion(self, v, accion):
        for operacion, configuracion in self._ERRORES.items():
            if configuracion[0] == accion:
                return operacion
        if v._operacion_activa == self.ABIERTOS:
            es_secante = v._paneles[self.ABIERTOS].metodo_var.get() == "secante"
            return "Secante" if es_secante else "Newton-Raphson"
        for operacion, (panel, _) in self._CON_FUNCION.items():
            if panel == v._operacion_activa:
                return operacion
        return None

    def operaciones_iniciales(self, v, panel):
        operaciones = (*self._CON_FUNCION, *self._ERRORES)
        return [o for o in operaciones if self._nombre_panel(o) == panel]

    def _nombre_panel(self, operacion):
        if operacion in self._CON_FUNCION:
            return self._CON_FUNCION[operacion][0]
        return self.PANEL_ERRORES

    def leer(self, v, operacion):
        panel = v._paneles.get(self._nombre_panel(operacion))
        datos = {"operacion": operacion}
        if panel is None:
            return datos
        if operacion in self._CON_FUNCION:
            datos["funcion"] = panel.funcion_var.get().strip()
            for campo in self._CON_FUNCION[operacion][1]:
                datos[campo] = panel.entradas[campo].get().strip()
        elif operacion == "Gauss-Jordan":
            # Celdas separadas, para compararlas por valor (1/2 = 0.5).
            texto = panel.entrada_matriz.get("1.0", "end-1c")
            datos["matriz"] = [f.split() for f in texto.splitlines() if f.strip()]
        else:
            for campo in self._ERRORES[operacion][1]:
                datos[campo] = getattr(panel, campo).get().strip()
        return datos

    def aplicar(self, v, datos):
        operacion = datos["operacion"]
        nombre = self._nombre_panel(operacion)
        v.cambiar_operacion(nombre)
        panel = v._paneles[nombre]
        if operacion in self._CON_FUNCION:
            if nombre == self.ABIERTOS:
                panel.metodo_var.set("secante" if operacion == "Secante" else "newton")
                panel._cambiar_metodo()
                panel.boton_forzar.pack_forget()
            panel.funcion_var.set(datos["funcion"])
            for campo in self._CON_FUNCION[operacion][1]:
                escribir_campo(panel.entradas[campo], datos[campo])
            return
        panel.pestanas.set(operacion)
        if operacion == "Gauss-Jordan":
            panel.entrada_matriz.delete("1.0", "end")
            panel.entrada_matriz.insert(
                "1.0", "\n".join(" ".join(fila) for fila in datos["matriz"])
            )
        for campo in self._ERRORES[operacion][1]:
            escribir_campo(getattr(panel, campo), datos[campo])

    def consola(self, v, operacion):
        panel = v._paneles[self._nombre_panel(operacion)]
        if operacion in self._CON_FUNCION:
            return panel.texto_salida
        return getattr(panel, self._ERRORES[operacion][2])

    def mostrar(self, v, datos, texto):
        if datos["operacion"] in self._CON_FUNCION:
            # También descarta el reporte académico del cálculo anterior.
            v._paneles[self._nombre_panel(datos["operacion"])]._mostrar(texto)
        else:
            super().mostrar(v, datos, texto)

    def nombre_boton(self, datos):
        operacion = datos["operacion"]
        if operacion in self._ERRORES:
            return self._ERRORES[operacion][3]
        return "Biseccionar" if operacion == "Bisección" else "Resolver"

    def tipo(self, datos):
        operacion = datos["operacion"]
        if operacion in self._CON_FUNCION:
            return f"{operacion} · {datos['funcion']}"
        if operacion == "Gauss-Jordan":
            return f"Comparar inversas · {_tamano(datos['matriz'])}"
        if operacion == "Propagación":
            return f"Propagación · {datos['campo_funcion']}"
        return operacion

    def resultado(self, datos, texto):
        operacion, lineas = datos["operacion"], texto.splitlines()
        if operacion == "Gauss-Jordan":
            return f"Número de condición: {_buscar(r'NumPy: (.+)$', texto)}"
        if operacion in self._ERRORES:
            inicio = {"Propagación": 2, "Truncamiento y redondeo": 2}.get(operacion, 0)
            return " · ".join(lineas[inicio : inicio + 2])
        raiz = _buscar(r"^Raíz aproximada: (\S+)", texto)
        if raiz:
            return f"x ≈ {raiz}"
        if "Convergió: No" in lineas:
            return "No convergió"
        return None  # Detención preventiva de Newton: no se llegó a iterar.


class Intercambio(Adaptador):
    modulo = "Tabla de Intercambio"
    abrir = "abrir_ec_matriciales"
    abrir_secundaria = "abrir_tabla_intercambio"

    def operacion(self, v, accion):
        return v.menu_modelo.get()

    def leer(self, v, operacion):
        datos = {
            "operacion": operacion,
            "A": _tabla(v.matriz_entries),
            "D": _valores(v.demanda_entries),
            "formato": v.menu_formato.get(),
        }
        if operacion == "Modelo cerrado":
            datos["consumo"] = _valores(v.consumo_entries)
            datos["ingreso"] = _valores(v.ingreso_entries)
        return datos

    def aplicar(self, v, datos):
        escribir_campo(v.entry_dimension, str(len(datos["A"])))
        v.menu_modelo.set(datos["operacion"])
        v.generar_datos()
        rellenar(v.matriz_entries, datos["A"])
        _llenar(v.demanda_entries, datos["D"])
        _llenar(v.consumo_entries, datos.get("consumo", []))
        _llenar(v.ingreso_entries, datos.get("ingreso", []))
        v.menu_formato.set(datos["formato"])

    def tipo(self, datos):
        return f"{datos['operacion']} · {len(datos['A'])} sectores"

    def resultado(self, datos, texto):
        return f"X = {_ultimo_bloque(texto)}"


class FlujoRed(Adaptador):
    modulo = "Flujo de Red"
    abrir = "abrir_ec_matriciales"
    abrir_secundaria = "abrir_flujo_red"

    def leer(self, v, operacion):
        return {
            "operacion": operacion,
            "ramas": _tabla(v.ramas_entries),
            "balances": _valores(v.balance_entries),
            "formato": v.menu_formato.get(),
        }

    def aplicar(self, v, datos):
        escribir_campo(v.entry_nodos, str(len(datos["balances"])))
        escribir_campo(v.entry_ramas, str(len(datos["ramas"])))
        v.generar_datos()
        rellenar(v.ramas_entries, datos["ramas"])
        _llenar(v.balance_entries, datos["balances"])
        v.menu_formato.set(datos["formato"])

    def tipo(self, datos):
        return f"{len(datos['balances'])} nodos · {len(datos['ramas'])} ramas"

    def resultado(self, datos, texto):
        if "Clasificación: incompatible" in texto:
            return "Sin solución"
        if "Familia de soluciones:" in texto:
            return "Infinitas soluciones"
        flujos = re.findall(r"^\s*(f\d+) \(.*\) = (\S+)$", texto, re.MULTILINE)
        if flujos:
            return ", ".join(f"{n} = {valor}" for n, valor in flujos)
        return _ultimo_bloque(texto)


class Particiones(Adaptador):
    modulo = "Matrices Particionadas"
    abrir = "abrir_ec_matriciales"
    abrir_secundaria = "abrir_particiones"
    _CLAVES = ("filas", "columnas", "corte_fila", "corte_columna")

    def operacion(self, v, accion):
        return v.menu_operacion.get()

    def leer(self, v, operacion):
        datos = {"operacion": operacion, "matrices": {}, "formato": v.menu_formato.get()}
        try:
            cantidad = v._cantidad_requerida(operacion)
        except ValueError:
            cantidad = 2
        for nombre in v.nombres_matrices[:cantidad]:
            controles = v.controles[nombre]
            matriz = {clave: controles[clave].get().strip() for clave in self._CLAVES}
            matriz["valores"] = _tabla(v.entradas.get(nombre, []))
            if operacion == "Combinación lineal por bloques":
                matriz["coeficiente"] = controles["coeficiente"].get().strip()
            datos["matrices"][nombre] = matriz
        return datos

    def aplicar(self, v, datos):
        v.menu_operacion.set(datos["operacion"])
        escribir_campo(v.entrada_cantidad, str(max(2, len(datos["matrices"]))))
        for nombre, matriz in datos["matrices"].items():
            for clave in (*self._CLAVES, "coeficiente"):
                if clave in matriz:
                    escribir_campo(v.controles[nombre][clave], matriz[clave])
        v.generar_datos()
        for nombre, matriz in datos["matrices"].items():
            rellenar(v.entradas[nombre], matriz["valores"])
        v.menu_formato.set(datos["formato"])

    def tipo(self, datos):
        cantidad = len(datos["matrices"])
        return datos["operacion"] + (f" · {cantidad} matrices" if cantidad > 1 else "")


ADAPTADORES = {
    "VistaSistemas": Sistemas(),
    "VistaMatriz": Matrices(),
    "VistaOperacionesMatrices": OperacionesMatrices(),
    "VistaDeterminantes": Determinantes(),
    "VistaVector": Vectores(),
    "VistaMatricial": EcuacionesMatriciales(),
    "VistaLimites": Limites(),
    "VistaSistemasNumericos": SistemasNumericos(),
    "VistaMetodosNumericos": MetodosNumericos(),
    "VistaIntercambio": Intercambio(),
    "VistaFlujoRed": FlujoRed(),
    "VistaParticiones": Particiones(),
}


def adaptador_de(ventana):
    return ADAPTADORES.get(type(ventana).__name__)


def resultado_corto(adaptador, datos, texto):
    resultado = adaptador.resultado(datos, texto)
    return None if resultado is None else _recortar(resultado)
