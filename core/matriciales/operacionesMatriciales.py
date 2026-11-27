# ============================================================
# OPERACIONES MATRICIALES
# ============================================================

TOLERANCIA = 1e-9


# ============================================================
# VERIFICACION DE MATRIZ
# ============================================================

def verificar_matriz(matriz):
    if matriz is None or len(matriz) == 0:
        return False

    if len(matriz[0]) == 0:
        return False

    cantidad_columnas = len(matriz[0])

    for fila in matriz:
        if len(fila) != cantidad_columnas:
            return False

    return True


# ============================================================
# VERIFICACION DE VECTOR
# ============================================================

def verificar_vector(vector):
    return vector is not None and len(vector) > 0


# ============================================================
# DIMENSIONES DE MATRIZ
# ============================================================

def dimensiones_matriz(matriz):
    if not verificar_matriz(matriz):
        return 0, 0

    filas = len(matriz)
    columnas = len(matriz[0])

    return filas, columnas


def combinar_matrices_elemento_a_elemento(matrices, coeficientes):
    """Suma combinaciones de matrices rectangulares de igual dimensión."""
    if not matrices or len(matrices) != len(coeficientes):
        raise ValueError(
            "Debe proporcionarse un coeficiente por cada matriz."
        )
    if any(not verificar_matriz(matriz) for matriz in matrices):
        raise ValueError("Todas las matrices deben ser rectangulares y no vacías.")

    filas, columnas = dimensiones_matriz(matrices[0])
    if any(dimensiones_matriz(matriz) != (filas, columnas) for matriz in matrices):
        raise ValueError(
            "Las matrices deben tener las mismas dimensiones para sumarse o restarse."
        )

    return [
        [
            sum(
                coeficientes[indice] * matrices[indice][fila][columna]
                for indice in range(len(matrices))
            )
            for columna in range(columnas)
        ]
        for fila in range(filas)
    ]


# ============================================================
# VERIFICAR MATRIZ Y VECTOR
# ============================================================

def verificar_dimensiones_matriz_vector(matriz, vector):
    if not verificar_matriz(matriz):
        return False

    if not verificar_vector(vector):
        return False

    filas, columnas = dimensiones_matriz(matriz)

    return columnas == len(vector)


# ============================================================
# PRODUCTO MATRIZ POR VECTOR
# ============================================================

def producto_matriz_vector(matriz, vector):

    if not verificar_dimensiones_matriz_vector(
        matriz,
        vector
    ):
        raise ValueError(
            "El vector debe tener la misma cantidad "
            "de elementos que columnas tiene la matriz."
        )

    resultado = []

    for fila in matriz:

        suma = 0.0

        for j in range(len(vector)):
            suma += fila[j] * vector[j]

        resultado.append(suma)

    return resultado


# ============================================================
# PRODUCTO MATRIZ POR VECTOR DETALLADO
# ============================================================

def producto_matriz_vector_detallado(
    matriz,
    vector
):

    resultado = producto_matriz_vector(
        matriz,
        vector
    )

    pasos = []

    for i, fila in enumerate(matriz):

        terminos = []

        for j in range(len(vector)):

            terminos.append(
                f"({fila[j]})({vector[j]})"
            )

        expresion = " + ".join(
            terminos
        )

        pasos.append(
            f"Fila {i + 1}: "
            f"{expresion} = "
            f"{resultado[i]}"
        )

    return resultado, pasos


# ============================================================
# MATRIZ POR ESCALAR
# ============================================================

def multiplicar_matriz_escalar(matriz, escalar):
    """
    Multiplica cada elemento de A por el escalar c.

    cA = [c * aij]
    """

    if not verificar_matriz(matriz):
        raise ValueError("La matriz no es válida.")

    return [
        [valor * escalar for valor in fila]
        for fila in matriz
    ]


# ============================================================
# MATRIZ TRANSPUESTA
# ============================================================

def transponer_matriz(matriz):
    """
    Calcula la matriz transpuesta intercambiando filas y columnas.

    (A^T)ij = Aji
    """

    if not verificar_matriz(matriz):
        raise ValueError("La matriz no es válida.")

    filas, columnas = dimensiones_matriz(matriz)

    return [
        [matriz[i][j] for i in range(filas)]
        for j in range(columnas)
    ]


# ============================================================
# SUMA DE VECTORES
# ============================================================

def sumar_vectores(vectores):

    if not vectores:
        raise ValueError(
            "Debe existir al menos un vector."
        )

    dimension = len(vectores[0])

    for vector in vectores:

        if len(vector) != dimension:
            raise ValueError(
                "Todos los vectores deben "
                "tener la misma dimension."
            )

    resultado = [0.0] * dimension

    for vector in vectores:

        for i in range(dimension):

            resultado[i] += vector[i]

    return resultado


# ============================================================
# RESTA DE VECTORES
# ============================================================

def restar_vectores(
    vector_u,
    vector_v
):

    if len(vector_u) != len(vector_v):
        raise ValueError(
            "Los vectores deben tener "
            "la misma dimension."
        )

    resultado = []

    for i in range(len(vector_u)):

        resultado.append(
            vector_u[i] - vector_v[i]
        )

    return resultado


# ============================================================
# VECTOR POR ESCALAR
# ============================================================

def multiplicar_vector_escalar(
    vector,
    escalar
):

    resultado = []

    for valor in vector:

        resultado.append(
            valor * escalar
        )

    return resultado


# ============================================================
# COMBINACION LINEAL
# ============================================================

def combinacion_lineal(
    vectores,
    escalares
):

    if not vectores:
        raise ValueError(
            "Debe existir al menos un vector."
        )

    if len(vectores) != len(escalares):
        raise ValueError(
            "Debe existir un escalar por cada vector."
        )

    dimension = len(vectores[0])

    for vector in vectores:

        if len(vector) != dimension:
            raise ValueError(
                "Todos los vectores deben "
                "tener la misma dimension."
            )

    resultado = [0.0] * dimension

    for i in range(len(vectores)):

        vector = vectores[i]
        escalar = escalares[i]

        for j in range(dimension):

            resultado[j] += (
                escalar * vector[j]
            )

    return resultado


# ============================================================
# MATRIZ SOBRE SUMA DE VECTORES
# ============================================================

def matriz_sobre_suma_vectores(
    matriz,
    vectores
):

    vector_suma = sumar_vectores(
        vectores
    )

    resultado = producto_matriz_vector(
        matriz,
        vector_suma
    )

    return vector_suma, resultado


# ============================================================
# PROPIEDAD DISTRIBUTIVA
# ============================================================

def propiedad_distributiva(
    matriz,
    vector_u,
    vector_v
):

    suma = sumar_vectores(
        [vector_u, vector_v]
    )

    izquierda = producto_matriz_vector(
        matriz,
        suma
    )

    au = producto_matriz_vector(
        matriz,
        vector_u
    )

    av = producto_matriz_vector(
        matriz,
        vector_v
    )

    derecha = sumar_vectores(
        [au, av]
    )

    return izquierda, derecha


# ============================================================
# PROPIEDAD DEL ESCALAR
# ============================================================

def propiedad_escalar(
    matriz,
    vector,
    escalar
):

    vector_escalado = (
        multiplicar_vector_escalar(
            vector,
            escalar
        )
    )

    izquierda = producto_matriz_vector(
        matriz,
        vector_escalado
    )

    au = producto_matriz_vector(
        matriz,
        vector
    )

    derecha = multiplicar_vector_escalar(
        au,
        escalar
    )

    return izquierda, derecha


# ============================================================
# COLUMNAS DE LA MATRIZ
# ============================================================

def obtener_columnas(matriz):

    if not verificar_matriz(matriz):
        return []

    filas, columnas = dimensiones_matriz(
        matriz
    )

    resultado = []

    for j in range(columnas):

        columna = []

        for i in range(filas):

            columna.append(
                matriz[i][j]
            )

        resultado.append(
            columna
        )

    return resultado