"""Ayuda contextual de cada herramienta (sin conexión).

El contenido está centralizado en ``CONTENIDO``. Los formatos de entrada se
comprobaron contra los conversores del código (2026-11-18):

* ``lineal.conversiones.convertir_a_racional``, ``sistemas.operaciones_sistemas``
  y ``determinantes.operaciones_determinantes``: usan ``Fraction(texto)``.
* ``vectores`` y ``matriciales``: ``float(Fraction(texto))`` (resultado decimal).
* ``metodos_numericos.biseccion._crear_funcion``: evaluador AST de expresiones.

``mostrar_ayuda(ventana, clave)`` abre una sola ventana de ayuda por ventana
padre; si ya existe, la trae al frente y actualiza su contenido.
"""

import tkinter as tk

from core.ui.ctk_compat import ctk
from core.ui.recursos_imagenes import (
    ICONOS_AYUDA,
    cargar_imagen_ctk,
    nombre_variante_oscura,
)
from core.ui.tema import (
    FONDO_CALCULADORA,
    TEXTO_CLARO,
    estilo_boton_principal,
)

NUMEROS_EXACTOS = (
    "Enteros (-3), decimales con punto (0.25), fracciones (1/3) y notación "
    "científica (1e-3). La coma decimal (1,5) no se admite. El cálculo es exacto "
    "con fracciones."
)
NUMEROS_DECIMALES = (
    "Enteros (-3), decimales con punto (0.25), fracciones (1/3) y notación "
    "científica (1e-3). La coma decimal (1,5) no se admite. El cálculo se hace "
    "en decimales (aproximado)."
)
EXPRESIONES = (
    "Expresiones en x: + - * / y potencias con ^ o ** (x^2, 2^x). Se admite la "
    "multiplicación implícita (2x, 3(x+1), (x+1)(x-1)). Funciones: sin/sen, cos, "
    "tan/tg, csc, sec, cot, sqrt/raiz, exp, ln/log (log es logaritmo natural) y "
    "abs, siempre con paréntesis: sin(x). Constantes: pi (o π) y e. La exponencial es "
    "e^(-x) o exp(-x), no e(-x). Máximo 300 "
    "caracteres; los exponentes numéricos deben tener valor absoluto ≤ 1000."
)

ATAJOS = """ATAJOS DE TECLADO
• Tab / Shift+Tab: pasar al campo siguiente o anterior. El campo activo se marca con un borde rojo.
• En una consola de resultados (haga clic en ella primero):
    Ctrl + rueda, Ctrl + «+», Ctrl + «-»: zoom   ·   Ctrl + 0: zoom al 100 %
    Ctrl + C: copiar el texto seleccionado
• Pantalla de inicio: 1 = Iniciar, 2 = Ayuda, ↑/↓ para elegir, Enter para confirmar, Esc para quitar la selección.
• «← Volver» o la X regresan a la pantalla anterior; si escribió datos, se pide confirmación.
• Los botones «Copiar resultados», «Limpiar resultados» y los de zoom están sobre cada consola."""

CONTENIDO = {
    "general": {
        "titulo": "HeyAlgb",
        "para_que": "Calculadora educativa de álgebra lineal y métodos numéricos que muestra el procedimiento paso a paso.",
        "datos": "Elija una tarjeta del menú para abrir una herramienta. Cada herramienta tiene su propia ayuda («? Ayuda»).",
        "formatos": NUMEROS_EXACTOS,
        "ejemplo": "Abra «Operaciones Básicas de Matrices», pulse «Cargar ejemplo» y después «Resolver Sistema».",
        "restricciones": "Los resultados aproximados se indican como tales; los límites son estimaciones numéricas.",
        "salida": "La consola de cada herramienta muestra primero el procedimiento y, al final, el resultado. Los ejercicios resueltos se guardan en «Historial»: «Cargar» llena las casillas y usted vuelve a pulsar el botón de calcular.",
    },
    "matriz": {
        "titulo": "Operaciones Básicas de Matrices",
        "para_que": "Sumar, restar y combinar matrices rectangulares; también resolver sistemas Ax = b o calcular la inversa A⁻¹.",
        "datos": "Para operaciones entre matrices, pulse «Sumar/restar matrices», elija dimensiones, cantidad y operación, genere las matrices e ingrese sus elementos. En combinación lineal, indique un coeficiente por matriz.",
        "formatos": NUMEROS_EXACTOS,
        "ejemplo": "A = [[1, -2, 3], [0, 4, 5]], B = [[3, 1, -1], [2, -2, 4]]: puede calcular A + B, A - B o una combinación como 2A + B.",
        "restricciones": "Las matrices de una operación deben tener las mismas dimensiones y todas sus casillas deben contener números. «Matriz pura (A⁻¹)» exige m = n.",
        "salida": "La consola muestra la operación elegida, las matrices ingresadas y el resultado. «Fracciones» o «Decimales» solo cambian la presentación.",
    },
    "operaciones_matrices": {
        "titulo": "Operaciones entre matrices",
        "para_que": "Calcular sumas, restas y combinaciones lineales de matrices rectangulares.",
        "datos": "Indique filas, columnas y cantidad de matrices; pulse «Generar matrices» y escriba sus elementos. Elija Suma, Resta o Combinación lineal y marque «Usar» en las matrices con las que desea operar (por ejemplo, solo A y C para A + C). En Resta, a la primera matriz marcada se le restan las demás. Los coeficientes solo aparecen en Combinación lineal: con 2 y 1 calcula 2A + B; con 1 y -3, A - 3B.",
        "formatos": NUMEROS_EXACTOS,
        "ejemplo": "A = [[1, -2], [0, 4]], B = [[3, 1], [2, -2]]: A + B = [[4, -1], [2, 2]] y A - B = [[-2, -3], [-2, 6]].",
        "restricciones": "Todas las matrices deben tener las mismas dimensiones. La cantidad admitida es de 2 a 10 matrices. Suma y Resta necesitan al menos dos marcadas; Combinación lineal, una (por ejemplo, 2A). Las no marcadas pueden quedar vacías y conservan sus datos.",
        "salida": "La consola presenta la expresión, las matrices de entrada y la matriz resultante. «Fracciones» mantiene resultados exactos y «Decimales» cambia su presentación.",
    },
    "vector": {
        "titulo": "Operaciones Vectoriales",
        "para_que": "Suma, resta, escalar, producto punto y cruz, magnitud, normalización, ángulo, proyección, distancia, combinación lineal y vectores a matriz.",
        "datos": "Elija la operación, indique la dimensión, pulse «Generar» y escriba las componentes de u, v (y los demás vectores si la operación los pide).",
        "formatos": NUMEROS_DECIMALES,
        "ejemplo": "u = (1, 2, 3), v = (4, 5, 6): producto punto = 32; producto cruz = (−3, 6, −3).",
        "restricciones": "El producto cruz requiere dimensión 3. Normalizar, ángulo y proyección no admiten el vector cero.",
        "salida": "La consola muestra la fórmula aplicada y el resultado en el formato elegido (fracción aproximada o decimal).",
    },
    "matricial": {
        "titulo": "Ecuaciones Matriciales",
        "para_que": "Productos A·u, propiedades (A(u+v) = Au + Av, A(cu) = c(Au)), combinación lineal, transpuesta, cA, inversa y Ax = b. También abre Tabla de Intercambio, Flujo de Red y Matrices Particionadas.",
        "datos": "Elija la operación, indique las dimensiones, pulse «Generar datos» y complete las casillas.",
        "formatos": NUMEROS_DECIMALES,
        "ejemplo": "A = [[1, 2], [3, 4]], u = (1, 1)  →  A·u = (3, 7).",
        "restricciones": "El vector debe tener tantas componentes como columnas tiene A. Las tres herramientas especiales se abren en su propia ventana; al volver, sus datos de aquí se conservan.",
        "salida": "Procedimiento y resultado en la consola inferior.",
    },
    "intercambio": {
        "titulo": "Tabla de Intercambio (Leontief)",
        "para_que": "Calcular la producción X del modelo abierto (I − A)X = D, o del modelo cerrado con el sector hogares.",
        "datos": "Indique el número de sectores, pulse «Generar tabla» y complete A (coeficientes técnicos) y D (demanda final). Para el modelo cerrado active «Sector hogares endógeno» y complete consumo e ingreso.",
        "formatos": NUMEROS_DECIMALES,
        "ejemplo": "A = [[0.2, 0.3], [0.4, 0.1]], D = (50, 30).",
        "restricciones": "Si I − A es singular, no hay producción única.",
        "salida": "Se muestran I − A, la matriz aumentada, los pasos de Gauss-Jordan y el vector X.",
    },
    "flujo_red": {
        "titulo": "Flujo de Red",
        "para_que": "Encontrar flujos que cumplan la conservación en cada nodo: salidas − entradas = balance externo.",
        "datos": "Indique nodos y ramas, pulse «Generar red», escriba para cada rama su nodo origen y destino, y el balance externo de cada nodo.",
        "formatos": "Nodos: enteros de 1 al número de nodos. Balances: " + NUMEROS_DECIMALES,
        "ejemplo": "3 nodos, 3 ramas: 1→2, 2→3, 1→3; balances (10, 0, −10).",
        "restricciones": "La suma de balances debe ser 0 para que exista solución. El flujo es positivo en el sentido origen → destino.",
        "salida": "Matriz de incidencia, sistema [C | b], pivotes, ramas libres y flujos (con restricciones fi ≥ 0 cuando hay infinitas soluciones).",
    },
    "particiones": {
        "titulo": "Matrices Particionadas",
        "para_que": "Suma, resta, combinación lineal y producto encadenado de 2 a 10 matrices por bloques; también calcula la inversa de una matriz triangular superior por bloques.",
        "datos": "Elija la operación y la cantidad de matrices, indique dimensiones y cortes de bloques; pulse «Generar editores», complete las matrices (y coeficientes en combinaciones lineales) y pulse «Calcular».",
        "formatos": NUMEROS_EXACTOS,
        "ejemplo": "A = [[2, 1], [0, 3]] con corte 1|1, inversa triangular  →  [[1/2, −1/6], [0, 1/3]].",
        "restricciones": "Las sumas y restas requieren cortes coincidentes; los productos encadenados requieren particiones internas conformables. Para la inversa, los bloques diagonales deben ser invertibles.",
        "salida": "Bloques de entrada, operaciones por bloque y la matriz reensamblada.",
    },
    "sistemas": {
        "titulo": "Sistemas de Ecuaciones Lineales",
        "para_que": "Resolver Ax = b por Gauss-Jordan, Factorización LU o Regla de Cramer, o analizar la independencia lineal de vectores (columnas de A).",
        "datos": "Elija el modo, indique filas y columnas, pulse «Generar Cuadrícula» y complete A (y b en modo sistema).",
        "formatos": NUMEROS_EXACTOS,
        "ejemplo": "x + 2y = 5, 3x + 4y = 6  →  x = −4, y = 9/2.",
        "restricciones": "Cramer y LU requieren A cuadrada; Cramer, además, det(A) ≠ 0.",
        "salida": "Procedimiento del método elegido y la solución, o la clasificación del sistema; en independencia, pasos de Gauss-Jordan, parametrización de coeficientes y verificación de relaciones. En modo sistema, «Mostrar resultados en» cambia entre fracciones exactas y decimales con 10 cifras significativas; puede cambiarlo después de calcular.",
    },
    "limites": {
        "titulo": "Evaluación de Límites",
        "para_que": "Estimar numéricamente un límite evaluando f(x) cada vez más cerca del punto.",
        "datos": "Escriba f(x), el punto c y la dirección (bilateral, izquierda o derecha).",
        "formatos": EXPRESIONES + " El punto admite números, expresiones como pi/2 e infinito: inf, -inf, oo, ∞.",
        "ejemplo": "f(x) = sin(x)/x, c = 0, bilateral  →  lím ≈ 1.",
        "restricciones": "Es una estimación numérica, no una demostración: puede informar «no se estabiliza» en funciones que oscilan o crecen muy lento.",
        "salida": "f(c), una tabla de aproximaciones por cada lado, la tendencia (valor, +∞, −∞, no definida) y el resultado; si los laterales difieren, se indica que el límite no existe.",
    },
    "numerica": {
        "titulo": "Sistemas Numéricos",
        "para_que": "Convertir entre decimal, binario, octal y hexadecimal, y entre números arábigos y romanos.",
        "datos": "Elija la pestaña, escriba el número y elija la base de destino u origen.",
        "formatos": "Decimal: entero o con punto (45.75), con signo; hasta 300 dígitos enteros. Otra base: solo dígitos válidos de esa base (binario 0-1, octal 0-7, hexadecimal 0-9 y A-F) y opcionalmente un punto. Romanos: de 1 a 3999.",
        "ejemplo": "45.75 a binario  →  101101.11.",
        "restricciones": "La parte fraccionaria se calcula con 8 dígitos en la base destino.",
        "salida": "Resultado arriba y, debajo, divisiones o multiplicaciones sucesivas (o la descomposición polinómica).",
    },
    "determinantes": {
        "titulo": "Determinantes y Factorización LU",
        "para_que": "Calcular det(A) con Sarrus, cofactores o LU, mostrando cada paso; también muestra A⁻¹ si existe y comprueba A·A⁻¹ = I.",
        "datos": "Indique el orden n, pulse «Generar matriz», complete A, elija el método y pulse «Calcular».",
        "formatos": NUMEROS_EXACTOS,
        "ejemplo": "A = [[2, −1, 0], [1, 3, 2], [0, 1, 4]]  →  det(A) = 24.",
        "restricciones": "Sarrus solo para 3×3 y 4×4. «Automático» usa el cálculo directo hasta orden 3 y LU desde orden 4.",
        "salida": "La evaluación de eficiencia aparece arriba; el procedimiento, determinante, inversa y comprobación (o la razón por la que no existe) aparecen en la consola inferior.",
    },
    "biseccion": {
        "titulo": "Método de Bisección",
        "para_que": "Aproximar una raíz de f(x) = 0 en un intervalo [a, b] con cambio de signo.",
        "datos": "El selector «Cargar ejemplo...» llena f(x), a, b y la tolerancia 1e-6 con un ejercicio del banco. También puede escribirlos manualmente; «Explorar gráfica» ayuda a elegir el intervalo.",
        "formatos": EXPRESIONES,
        "ejemplo": "Ej. 1: f(x) = x^3 − 4x − 9, a = 2, b = 3, tolerancia 1e-6. El menú contiene las 12 variantes del banco.",
        "restricciones": "Se requiere a < b, tolerancia > 0 y f(a)·f(b) < 0. La gráfica orienta, pero no garantiza continuidad.",
        "salida": "Muestra la fórmula del punto medio, el criterio de parada por ancho del intervalo (que no exige que el residuo sea menor que la tolerancia), el residuo con precisión científica y la tabla. «Copiar resultados» prepara una plantilla de informe académico.",
    },
    "regla_falsa": {
        "titulo": "Método Regula Falsi",
        "para_que": "Aproximar una raíz con la recta secante entre los extremos de un intervalo con cambio de signo.",
        "datos": "f(x), a, b, tolerancia de Ea (%) y máximo de iteraciones.",
        "formatos": EXPRESIONES + " Máximo de iteraciones: entero de 1 a 100000.",
        "ejemplo": "f(x) = e^(−x) − x, a = 0, b = 1, tolerancia 0.00001 %  →  x ≈ 0.567143.",
        "restricciones": "Requiere cambio de signo. Si se agotan las iteraciones, se informa la última aproximación como no convergida.",
        "salida": "Muestra la fórmula de falsa posición, el criterio de parada por Ea porcentual, el residuo con precisión científica y la tabla con a, b, c, f(c), extremo reemplazado y Ea %. «Copiar resultados» prepara una plantilla de informe académico.",
    },
    "abiertos": {
        "titulo": "Métodos Abiertos (Newton-Raphson y Secante)",
        "para_que": "Aproximar raíces a partir de uno (Newton) o dos (Secante) valores iniciales, sin intervalo.",
        "datos": "El selector «Cargar ejemplo...» elige Newton-Raphson o Bisección y llena f(x), los valores iniciales y la tolerancia 1e-6. Manualmente, elija el método, escriba f(x), x0 (y x1 en Secante), la tolerancia y el máximo de iteraciones. Puede elegir el punto haciendo clic en la gráfica.",
        "formatos": EXPRESIONES + " Máximo de iteraciones: entero de 1 a 100000.",
        "ejemplo": "Newton: f(x) = x^3 − x − 2, x0 = 1.5, tolerancia 1e-8  →  x ≈ 1.5213797.",
        "restricciones": "Newton se detiene si no detecta cambios de signo en el rango de la gráfica (pulse «Forzar cálculo» para intentarlo). Un residuo pequeño sin cambio de signo cercano se informa como no convergido.",
        "salida": "Muestra la fórmula iterativa, el criterio exacto de parada, el residuo con precisión científica, el desarrollo de la derivada numérica (Newton) o de la secante y la tabla. «Copiar resultados» prepara una plantilla de informe académico.",
    },
    "errores": {
        "titulo": "Análisis de Errores",
        "para_que": "Errores absoluto, relativo y porcentual; propagación de errores; truncamiento y redondeo; ejemplos de punto flotante; inversa exacta frente a la de punto flotante.",
        "datos": "Cada pestaña pide sus propios datos. En «Gauss-Jordan», escriba la matriz con una fila por línea y los elementos separados por espacios.",
        "formatos": "Números con punto decimal. Funciones de propagación: " + EXPRESIONES,
        "ejemplo": "Aproximado 9.8 y exacto 10  →  error absoluto 0.2, relativo 0.02 y porcentual 2 %. «Cargar Hilbert 5×5» carga un ejemplo de matriz.",
        "restricciones": "Si el valor exacto es 0, los errores relativo y porcentual no están definidos.",
        "salida": "Cada pestaña muestra su resultado en su propia consola.",
    },
}

_SECCIONES = (
    ("para_que", "PARA QUÉ SIRVE"),
    ("datos", "QUÉ DATOS INTRODUCIR"),
    ("formatos", "FORMATOS ADMITIDOS"),
    ("ejemplo", "EJEMPLO VÁLIDO"),
    ("restricciones", "RESTRICCIONES"),
    ("salida", "CÓMO LEER LA SALIDA"),
)


def texto_ayuda(clave):
    """Arma el texto de ayuda de una herramienta, con los atajos al final."""
    contenido = CONTENIDO.get(clave, CONTENIDO["general"])
    partes = [contenido["titulo"].upper(), ""]
    for campo, encabezado in _SECCIONES:
        partes.extend([encabezado, contenido[campo], ""])
    partes.append(ATAJOS)
    return "\n".join(partes)


def _actualizar_encabezado(ventana, clave):
    contenido = CONTENIDO.get(clave, CONTENIDO["general"])
    ventana._titulo_ayuda.configure(text=contenido["titulo"])
    icono = ICONOS_AYUDA.get(clave, ICONOS_AYUDA["general"])
    clave_imagen = (icono, 56, 56)
    if clave_imagen not in ventana._imagenes:
        ventana._imagenes[clave_imagen] = cargar_imagen_ctk(
            icono,
            (56, 56),
            variante_oscura=nombre_variante_oscura(icono),
        )
    imagen = ventana._imagenes[clave_imagen]
    ventana._icono_ayuda.configure(image=imagen, text="")


def mostrar_ayuda(padre, clave):
    """Abre (o trae al frente) la ventana de ayuda de ``padre``."""
    from core.ui.zoom_resultados import crear_consola_resultados, escribir_consola

    ventana = getattr(padre, "_ventana_ayuda", None)
    try:
        existe = ventana is not None and ventana.winfo_exists()
    except Exception:
        existe = False
    if existe:
        escribir_consola(ventana._texto, texto_ayuda(clave))
        ventana.title(f"Ayuda · {CONTENIDO.get(clave, CONTENIDO['general'])['titulo']}")
        _actualizar_encabezado(ventana, clave)
        ventana.deiconify()
        ventana.lift()
        ventana.focus_force()
        return ventana

    ventana = ctk.CTkToplevel(padre)
    ventana.configure(fg_color=FONDO_CALCULADORA)
    ventana.title(f"Ayuda · {CONTENIDO.get(clave, CONTENIDO['general'])['titulo']}")
    ventana.geometry("640x560")
    ventana.minsize(420, 320)
    ventana.transient(padre)
    padre._ventana_ayuda = ventana
    ventana._imagenes = {}

    encabezado = ctk.CTkFrame(ventana, fg_color="transparent")
    encabezado.pack(fill="x", padx=12, pady=(12, 4))
    ventana._icono_ayuda = ctk.CTkLabel(
        encabezado,
        text="",
        width=56,
        height=56,
    )
    ventana._icono_ayuda.pack(side="left", padx=(0, 10))
    ventana._titulo_ayuda = ctk.CTkLabel(
        encabezado,
        text="",
        text_color=TEXTO_CLARO,
        font=("Segoe UI", 18, "bold"),
        anchor="w",
    )
    ventana._titulo_ayuda.pack(side="left", fill="x", expand=True)
    _actualizar_encabezado(ventana, clave)

    contenedor, texto, _zoom = crear_consola_resultados(
        ventana, tamano=12, wrap="word", limpiable=False
    )
    contenedor.pack(fill="both", expand=True, padx=12, pady=(12, 6))
    ventana._texto = texto
    escribir_consola(texto, texto_ayuda(clave))

    # Si la ventana padre es modal (grab), la ayuda toma el grab mientras está
    # abierta y lo devuelve al cerrarse; de lo contrario no recibiría clics.
    padre_modal = False
    try:
        padre_modal = padre.grab_current() is padre
    except Exception:
        pass

    def cerrar(_evento=None):
        try:
            if padre_modal:
                ventana.grab_release()
            ventana.destroy()
        finally:
            padre._ventana_ayuda = None
            if padre_modal:
                try:
                    padre.grab_set()
                except Exception:
                    pass

    ctk.CTkLabel(
        ventana,
        text="Esc o «Cerrar» cierran esta ayuda.",
        text_color=TEXTO_CLARO,
    ).pack(side="left", padx=14, pady=(0, 12))
    ctk.CTkButton(
        ventana, text="Cerrar", command=cerrar, **estilo_boton_principal()
    ).pack(side="right", padx=14, pady=(0, 12))
    ventana.protocol("WM_DELETE_WINDOW", cerrar)
    ventana.bind("<Escape>", cerrar)
    ventana._cerrar = cerrar
    trabajos = []
    trabajos.append(ventana.after(50, ventana.focus_force))
    if padre_modal:
        trabajos.append(ventana.after(60, ventana.grab_set))

    def cancelar_trabajos(_evento=None):
        for trabajo in trabajos:
            try:
                ventana.after_cancel(trabajo)
            except tk.TclError:
                pass

    ventana.bind("<Destroy>", cancelar_trabajos, add="+")
    return ventana


def cerrar_ayuda(padre):
    """Cierra la ayuda abierta desde ``padre``, si existe."""
    ventana = getattr(padre, "_ventana_ayuda", None)
    if ventana is None:
        return
    try:
        if ventana.winfo_exists():
            ventana._cerrar()
    except Exception:
        padre._ventana_ayuda = None
