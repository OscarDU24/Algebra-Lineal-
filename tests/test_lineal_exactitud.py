"""Regresiones de exactitud para core/lineal (vista Matrices individuales)."""

import unittest
from fractions import Fraction as F

from core.lineal import conversiones as conv
from core.lineal.clasificacion import clasificar_sistema
from core.lineal.eliminacion import eliminacion_por_filas
from core.lineal.solucion import (
    enrutar_resolucion_matricial,
    invertir_matriz_gauss_jordan,
    multiplicar_matrices,
)
from core.lineal.verificacion import verificar_solucion
from core.lineal.visualizacion import imprimir_sistema_ecuaciones


class ConversionesTests(unittest.TestCase):
    def test_convertir_a_racional_es_exacto(self):
        self.assertEqual(conv.convertir_a_racional("1/3"), F(1, 3))
        self.assertEqual(conv.convertir_a_racional(" 0.1 "), F(1, 10))
        self.assertEqual(conv.convertir_a_racional("-2"), F(-2))
        self.assertEqual(conv.convertir_a_racional("1e-3"), F(1, 1000))

    def test_convertir_a_racional_rechaza_entradas_invalidas(self):
        for texto in ("abc", "1/0", "inf", "nan", ""):
            with self.subTest(texto=texto):
                self.assertIsNone(conv.convertir_a_racional(texto))

    def test_fraccion_no_aproxima_valores(self):
        self.assertEqual(conv.convertir_a_fraccion(F(1, 1001)), "1/1001")
        self.assertEqual(conv.convertir_a_fraccion(0.0004), "1/2500")
        self.assertEqual(conv.convertir_a_fraccion(F(6, 3)), "2")

    def test_decimal_no_oculta_valores_pequenos(self):
        self.assertEqual(conv.formatear_decimal(F(1, 4)), "0.25")
        self.assertEqual(conv.formatear_decimal(F(0)), "0")
        self.assertEqual(conv.formatear_decimal(-0.0), "0")
        self.assertNotEqual(conv.formatear_decimal(F(1, 10**8)), "0")


class EliminacionExactaTests(unittest.TestCase):
    def test_pivote_racional_pequeno_no_se_toma_como_cero(self):
        reducida, _, pivotes = eliminacion_por_filas(
            [[F(1, 10**10), F(1)]], modo="gauss_jordan"
        )
        self.assertEqual(pivotes, [0])
        self.assertEqual(reducida[0], [F(1), F(10**10)])
        self.assertEqual(
            clasificar_sistema(reducida, pivotes), "Sistema Consistente Determinado"
        )

    def test_enteros_y_fracciones_mezclados_permanecen_exactos(self):
        reducida, _, _ = eliminacion_por_filas(
            [[F(1, 2), 2, 1], [3, 4, 2]], modo="gauss_jordan"
        )
        self.assertTrue(all(isinstance(v, F) for fila in reducida for v in fila))
        # x/2 + 2y = 1 y 3x + 4y = 2  ->  x = 0, y = 1/2
        self.assertEqual([fila[-1] for fila in reducida], [F(0), F(1, 2)])

    def test_floats_conservan_la_tolerancia(self):
        reducida, _, pivotes = eliminacion_por_filas(
            [[1e-12, 1.0], [0.0, 0.0]], modo="gauss_jordan"
        )
        self.assertEqual(pivotes, [])
        self.assertEqual(clasificar_sistema(reducida, pivotes), "Sistema Inconsistente")

    def test_sistema_exacto_completo(self):
        resultado = enrutar_resolucion_matricial(
            [[F(1), F(1, 3)], [F(2), F(-1)]],
            vector_b=[F(1), F(1, 7)],
            metodo="gauss",
        )
        self.assertEqual(resultado["clasificacion"], "Sistema Consistente Determinado")
        x = resultado["solucion"]
        self.assertTrue(all(isinstance(v, F) for v in x))
        original = [[F(1), F(1, 3), F(1)], [F(2), F(-1), F(1, 7)]]
        self.assertTrue(verificar_solucion(original, x))
        self.assertFalse(verificar_solucion(original, [x[0] + F(1, 10**12), x[1]]))

    def test_sistema_rectangular_indeterminado_expone_parametrizacion(self):
        resultado = enrutar_resolucion_matricial(
            [[F(1), F(1), F(1)], [F(2), F(2), F(2)]],
            vector_b=[F(3), F(6)],
        )
        self.assertEqual(
            resultado["clasificacion"], "Sistema Consistente Indeterminado"
        )
        solucion = resultado["solucion_parametrica"]
        self.assertEqual(solucion["variables_libres"], [1, 2])
        self.assertEqual(solucion["componentes"][0]["constante"], F(3))
        self.assertEqual(
            solucion["componentes"][0]["coeficientes"],
            {1: F(-1), 2: F(-1)},
        )

    def test_parametrica_satisface_el_sistema_con_los_tres_metodos(self):
        # Ejercicios 14, 50, 52 y 54 del banco.
        sistemas = {
            14: ((2, -3, 1, 4, 7), (4, -1, -3, 2, 5), (-2, 8, -6, -10, -16), (3, 2, -4, 1, 4)),
            50: ((2, 1, -1, 3, 8), (1, -2, 2, 1, -1), (3, 1, 1, -2, 5)),
            52: ((1, 2, -1, 1, 1, 6), (2, -1, 1, 3, -1, 2), (3, 1, 2, -1, 2, 9), (1, 3, 1, 2, 1, 8)),
            54: ((1, 1, 1, 1, 1, 20), (2, -1, 3, 1, -2, 4), (1, 3, -1, 2, 1, 11)),
        }
        for numero, filas in sistemas.items():
            A = [[F(v) for v in fila[:-1]] for fila in filas]
            b = [F(fila[-1]) for fila in filas]
            referencia = enrutar_resolucion_matricial(A, vector_b=b)
            for metodo in ("escalonado", "gauss", "gauss_jordan"):
                with self.subTest(ejercicio=numero, metodo=metodo):
                    resultado = enrutar_resolucion_matricial(A, vector_b=b, metodo=metodo)
                    solucion = resultado["solucion_parametrica"]
                    self.assertEqual(solucion, referencia["solucion_parametrica"])
                    libres = solucion["variables_libres"]
                    for parametros in (
                        {p: F(0) for p in libres},
                        {p: F(i + 2, 3) for i, p in enumerate(libres)},
                    ):
                        x = [
                            c["constante"]
                            + sum(c["coeficientes"][p] * t for p, t in parametros.items())
                            for c in solucion["componentes"]
                        ]
                        self.assertEqual(multiplicar_matrices(A, [[v] for v in x]), [[v] for v in b])

    def test_completar_la_reduccion_no_altera_el_metodo_elegido(self):
        filas = [[F(2), F(1), F(-1), F(3), F(8)], [F(1), F(-2), F(2), F(1), F(-1)],
                 [F(3), F(1), F(1), F(-2), F(5)]]
        for metodo in ("escalonado", "gauss"):
            with self.subTest(metodo=metodo):
                matriz, pasos, pivotes = eliminacion_por_filas(filas, modo=metodo)
                resultado = enrutar_resolucion_matricial(
                    [f[:-1] for f in filas], vector_b=[f[-1] for f in filas], metodo=metodo
                )
                self.assertEqual(resultado["matriz_resultado"], matriz)
                self.assertEqual(resultado["pasos"], pasos)
                self.assertEqual(resultado["pivotes"], pivotes)


class SignoMenosDeWordTests(unittest.TestCase):
    def test_todos_los_conversores_aceptan_signos_tipograficos(self):
        from core.determinantes.operaciones_determinantes import convertir_entrada
        from core.matriciales.conversionesMatriciales import convertir_a_decimal as matricial
        from core.metodos_numericos.biseccion import _convertir_finito
        from core.metodos_numericos.verificacion_matriz import parsear_matriz
        from core.sistemas.operaciones_sistemas import convertir_a_fraccion as sistemas
        from core.sistemas_numericos.operaciones_numericas import (
            convertir_a_decimal as base,
            parsear_decimal,
        )
        from core.vectores.conversionesVectores import convertir_a_decimal as vectorial

        for signo in "\u2010\u2011\u2012\u2013\u2212":
            with self.subTest(signo=hex(ord(signo))):
                self.assertEqual(conv.convertir_a_racional(f"{signo}1/3"), F(-1, 3))
                self.assertEqual(conv.convertir_a_decimal(f"{signo}2"), -2)
                self.assertEqual(sistemas(f"{signo}0.75"), F(-3, 4))
                self.assertEqual(convertir_entrada(f"{signo}2"), -2)
                self.assertEqual(vectorial(f"{signo}2"), -2)
                self.assertEqual(matricial(f"{signo}2"), -2)
                self.assertEqual(_convertir_finito(f"{signo}1.5", "a"), -1.5)
                self.assertEqual(parsear_decimal(f"{signo}45"), -45)
                self.assertEqual(base(f"{signo}101", 2, "Binario")[0], -5)
                self.assertEqual(parsear_matriz(f"{signo}1 0\n0 1")[0][0], -1)

    def test_un_guion_suelto_o_mal_puesto_se_sigue_rechazando(self):
        for texto in ("\u2212", "1\u22122", "\u2014 2"):
            with self.subTest(texto=texto):
                self.assertIsNone(conv.convertir_a_racional(texto))


class InversaExactaTests(unittest.TestCase):
    def test_inversa_de_fracciones_es_exacta(self):
        inversa = invertir_matriz_gauss_jordan([[F(1), F(2)], [F(3), F(4)]])
        self.assertEqual(inversa, [[F(-2), F(1)], [F(3, 2), F(-1, 2)]])
        self.assertTrue(all(isinstance(v, F) for fila in inversa for v in fila))

    def test_pivote_exacto_pequeno_es_invertible(self):
        inversa = invertir_matriz_gauss_jordan([[F(1, 10**12), F(0)], [F(0), F(1)]])
        self.assertEqual(inversa[0][0], F(10**12))

    def test_singular_exacta_se_detecta(self):
        with self.assertRaisesRegex(ValueError, "no es invertible"):
            invertir_matriz_gauss_jordan([[F(1), F(2)], [F(2), F(4)]])

    def test_producto_por_la_inversa_es_identidad_exacta(self):
        a = [[F(1, 3), F(2)], [F(5), F(-1, 7)]]
        producto = multiplicar_matrices(a, invertir_matriz_gauss_jordan(a))
        self.assertEqual(producto, [[1, 0], [0, 1]])

    def test_enteros_siguen_en_punto_flotante(self):
        inversa = invertir_matriz_gauss_jordan([[2, 0], [0, 4]])
        self.assertEqual(inversa, [[0.5, 0.0], [0.0, 0.25]])
        self.assertIsInstance(inversa[0][0], float)


class VisualizacionTests(unittest.TestCase):
    def test_sistema_de_ecuaciones_usa_el_formato_recibido(self):
        texto = imprimir_sistema_ecuaciones(
            [[F(1, 2500), F(1), F(1, 3)]], conv.convertir_a_fraccion
        )
        self.assertEqual(texto, "1/2500x1 + x2 = 1/3")


class NuevosModulosTests(unittest.TestCase):
    def test_operaciones_elementales_conservan_dimension_rectangular(self):
        from core.matriciales.operacionesMatriciales import (
            combinar_matrices_elemento_a_elemento,
        )

        resultado = combinar_matrices_elemento_a_elemento(
            [[[1, 2], [3, 4]], [[5, 6], [7, 8]]],
            [2, -1],
        )
        self.assertEqual(resultado, [[-3, -2], [-1, 0]])
        with self.assertRaisesRegex(ValueError, "mismas dimensiones"):
            combinar_matrices_elemento_a_elemento(
                [[[1, 2]], [[1], [2]]],
                [1, 1],
            )

    def test_clasificacion_de_independencia_y_relacion(self):
        from core.vectores.eliminacionVectores import clasificar_independencia

        dependientes = clasificar_independencia(
            [[1, 2, 0], [0, 1, 3], [2, 5, 3]]
        )
        caso_independiente = clasificar_independencia(
            [
                [1, 2, 0, 1],
                [0, 1, 1, -1],
                [2, 0, 1, 3],
                [1, 0, 2, -1],
            ]
        )
        self.assertFalse(dependientes["independientes"])
        self.assertEqual(dependientes["relacion"], [-2.0, -1.0, 1.0])
        self.assertEqual(dependientes["parametrizacion"]["variables_libres"], [2])
        self.assertEqual(dependientes["relaciones"], [[-2.0, -1.0, 1.0]])
        self.assertEqual(dependientes["verificaciones"], [[0.0, 0.0, 0.0]])
        self.assertTrue(dependientes["pasos"])
        self.assertTrue(caso_independiente["independientes"])
        self.assertEqual(
            caso_independiente["parametrizacion"]["variables_libres"], []
        )


if __name__ == "__main__":
    unittest.main()
