"""Pruebas unitarias para boletin-dos-columnas-y-filtros."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import analizar_boletin as ab  # noqa: E402


class TestBoletinDosColumnas(unittest.TestCase):
    def test_ejemplo_semana2_cuatro_cuadrantes(self):
        filas = ab.procesar_csv(os.path.join(ROOT, "ejemplo_semana2.csv"))
        self.assertEqual(len(filas), 6)
        estados = {f["Codigo_Estudiante"]: f["Estado_Temprano"] for f in filas}
        self.assertEqual(estados["EST-001"], "En ruta")
        self.assertEqual(estados["EST-002"], "ALERTA: Rezago silencioso")
        self.assertEqual(estados["EST-003"], "ATENCIÓN: Convivencia (no bajar nota académica)")
        self.assertEqual(estados["EST-004"], "PRIORIDAD ALTA: Activar Protocolo 4 Filtros")

    def test_promedio_tolera_vacios_y_texto(self):
        self.assertEqual(ab.promedio_numerico(["", "80", "N/A", "90"]), 85.0)
        self.assertEqual(ab.promedio_numerico(["", None]), 0.0)


if __name__ == "__main__":
    unittest.main()
