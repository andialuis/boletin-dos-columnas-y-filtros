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

    def test_paridad_codigo_gs_con_python(self):
        import json
        import re
        import subprocess

        with open(os.path.join(ROOT, "Codigo.gs"), encoding="utf-8") as f:
            gs_src = f.read()
        m = re.search(r"function promedioNumerico_\(valores\)\s*\{.*?\n\}", gs_src, re.S)
        self.assertIsNotNone(m, "No se encontró promedioNumerico_ en Codigo.gs")

        casos = [
            ["", "80", "N/A", "90"],
            ["75,5", "84,5", ""],
            ["", None],
        ]
        js_driver = (
            m.group(0)
            + "\nconst casos = "
            + json.dumps(casos)
            + ";\nconsole.log(JSON.stringify(casos.map(c => promedioNumerico_(c))));\n"
        )
        try:
            proc = subprocess.run(["node", "-e", js_driver], text=True, capture_output=True)
        except FileNotFoundError:
            self.skipTest("Node.js no disponible")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        js_results = json.loads(proc.stdout.strip())
        py_results = [ab.promedio_numerico(c) for c in casos]
        self.assertEqual(js_results, py_results)
        self.assertEqual(js_results, [85.0, 80.0, 0.0])

    def test_csv_utf8_bom_punto_y_coma(self):
        import tempfile
        contenido = (
            "Codigo_Estudiante;Curso;Peaje_1;Peaje_2;Producto_Autentico;Convivencia_Puntualidad;Convivencia_Cuidado_Pares\n"
            "EST-101;5to A;75,5;84,5;;90;92\n"
        )
        with tempfile.NamedTemporaryFile("w", encoding="utf-8-sig", suffix=".csv", delete=False) as tmp:
            tmp.write(contenido)
            tmp_path = tmp.name
        try:
            filas = ab.procesar_csv(tmp_path)
            self.assertEqual(len(filas), 1)
            self.assertEqual(filas[0]["Codigo_Estudiante"], "EST-101")
            self.assertEqual(filas[0]["Promedio_Academico_ColA"], 80.0)
            self.assertEqual(filas[0]["Estado_Temprano"], "En ruta")
        finally:
            os.unlink(tmp_path)

    def test_umbrales_personalizados(self):
        filas = ab.procesar_csv(os.path.join(ROOT, "ejemplo_semana2.csv"), umbral_acad=51.0, umbral_conv=70.0)
        estados = {f["Codigo_Estudiante"]: f["Estado_Temprano"] for f in filas}
        self.assertEqual(estados["EST-002"], "En ruta")


    def test_sanitizar_celda_formula_injection(self):
        import json
        import re
        import subprocess

        with open(os.path.join(ROOT, "Codigo.gs"), encoding="utf-8") as f:
            gs_src = f.read()
        m = re.search(r"function sanitizarCelda_\(valor\)\s*\{.*?\n\}", gs_src, re.S)
        self.assertIsNotNone(m, "No se encontró sanitizarCelda_ en Codigo.gs")

        casos = [
            "=HYPERLINK(\"https://evil.example\",\"x\")",
            "+cmd|' /C calc'!A0",
            "-1+1",
            "@SUM(1,2)",
            "EST-001",
            "5to A",
            "  =1+1  ",
            "",
            None,
        ]
        esperado = [
            "'=HYPERLINK(\"https://evil.example\",\"x\")",
            "'+cmd|' /C calc'!A0",
            "'-1+1",
            "'@SUM(1,2)",
            "EST-001",
            "5to A",
            "'=1+1",
            "",
            "",
        ]
        js_driver = (
            m.group(0)
            + "\nconst casos = "
            + json.dumps(casos)
            + ";\nconsole.log(JSON.stringify(casos.map(c => sanitizarCelda_(c))));\n"
        )
        try:
            proc = subprocess.run(["node", "-e", js_driver], text=True, capture_output=True)
        except FileNotFoundError:
            self.skipTest("Node.js no disponible")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout.strip()), esperado)


if __name__ == "__main__":
    unittest.main()
