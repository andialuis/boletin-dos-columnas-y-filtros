"""Pruebas unitarias para boletin-dos-columnas-y-filtros."""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import analizar_boletin as ab  # noqa: E402


class TestBoletinDosColumnas(unittest.TestCase):
    def _load_gs(self):
        with open(os.path.join(ROOT, "Codigo.gs"), encoding="utf-8") as f:
            return f.read()

    def _run_node(self, script):
        try:
            proc = subprocess.run(["node", "-e", script], text=True, capture_output=True)
        except FileNotFoundError:
            self.skipTest("Node.js no disponible")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def test_ejemplo_semana2_cuatro_cuadrantes(self):
        filas = ab.procesar_csv(os.path.join(ROOT, "ejemplo_semana2.csv"))
        self.assertEqual(len(filas), 6)
        estados = {f["Codigo_Estudiante"]: f["Estado_Temprano"] for f in filas}
        self.assertEqual(estados["EST-001"], "En ruta")
        self.assertEqual(estados["EST-002"], "ALERTA: Rezago silencioso")
        self.assertEqual(estados["EST-003"], "ATENCIÓN: Convivencia (no bajar nota académica)")
        self.assertEqual(estados["EST-004"], "PRIORIDAD ALTA: Activar Protocolo 4 Filtros")

    def test_promedio_tolera_vacios_texto_nan_e_inf(self):
        self.assertEqual(ab.promedio_numerico(["", "80", "N/A", "90"]), 85.0)
        self.assertIsNone(ab.promedio_numerico(["", None]))
        self.assertIsNone(ab.promedio_numerico(["NaN", "Infinity", "-inf"]))
        self.assertEqual(ab.promedio_numerico(["0", "100"]), 50.0)
        self.assertEqual(ab.promedio_numerico([0, 0]), 0.0)

    def test_redondeo_half_up_y_borde_59_96(self):
        self.assertEqual(ab.redondear_half_up_1(59.96), 60.0)
        estado, _ = ab.clasificar_estudiante(59.96, 70.0)
        self.assertEqual(estado, "En ruta")
        self.assertEqual(ab.redondear_half_up_1(59.95), 60.0)
        estado_b, _ = ab.clasificar_estudiante(59.94, 70.0)
        self.assertEqual(estado_b, "ALERTA: Rezago silencioso")

    def test_sin_datos_suficientes(self):
        estado, _ = ab.clasificar_estudiante(None, 80.0)
        self.assertEqual(estado, ab.ESTADO_SIN_DATOS)
        estado2, _ = ab.clasificar_estudiante(80.0, None)
        self.assertEqual(estado2, ab.ESTADO_SIN_DATOS)

    def test_paridad_codigo_gs_con_python(self):
        gs_src = self._load_gs()
        js_driver = (
            gs_src
            + "\nconst casos = "
            + json.dumps([
                ["", "80", "N/A", "90"],
                ["75,5", "84,5", ""],
                ["", None],
                ["NaN", "Infinity", "-Infinity"],
                [0, "100"],
                [59.95, 59.97],
            ])
            + ";\nconst out = casos.map(c => {\n"
            + "  const p = promedioNumerico_(c);\n"
            + "  return p === null ? null : redondearHalfUp1_(p);\n"
            + "});\n"
            + "const est5996 = clasificarEstudiante_(59.96, 70, 60, 70).estado;\n"
            + "const estVacio = clasificarEstudiante_(null, 80, 60, 70).estado;\n"
            + "const codCero = valorTexto_(0);\n"
            + "console.log(JSON.stringify({ out, est5996, estVacio, codCero }));\n"
        )
        res = json.loads(self._run_node(js_driver))
        py_out = [
            None if ab.promedio_numerico(c) is None else ab.redondear_half_up_1(ab.promedio_numerico(c))
            for c in [
                ["", "80", "N/A", "90"],
                ["75,5", "84,5", ""],
                ["", None],
                ["NaN", "Infinity", "-Infinity"],
                [0, "100"],
                [59.95, 59.97],
            ]
        ]
        self.assertEqual(res["out"], py_out)
        self.assertEqual(res["est5996"], "En ruta")
        self.assertEqual(res["estVacio"], ab.ESTADO_SIN_DATOS)
        self.assertEqual(res["codCero"], "0")

    def test_csv_utf8_bom_punto_y_coma_y_alias(self):
        contenido = (
            "id;grado;peaje_1;peaje_2;producto;puntualidad;convivencia\n"
            "0;5to A;75,5;84,5;;90;92\n"
        )
        with tempfile.NamedTemporaryFile("w", encoding="utf-8-sig", suffix=".csv", delete=False) as tmp:
            tmp.write(contenido)
            tmp_path = tmp.name
        try:
            filas = ab.procesar_csv(tmp_path)
            self.assertEqual(len(filas), 1)
            self.assertEqual(filas[0]["Codigo_Estudiante"], "0")
            self.assertEqual(filas[0]["Curso"], "5to A")
            self.assertEqual(filas[0]["Promedio_Academico_ColA"], 80.0)
            self.assertEqual(filas[0]["Estado_Temprano"], "En ruta")
        finally:
            os.unlink(tmp_path)

    def test_csv_cabeceras_faltantes_lanza_error(self):
        contenido = "codigo_estudiante,curso,peaje_1\nEST-1,1A,80\n"
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".csv", delete=False) as tmp:
            tmp.write(contenido)
            tmp_path = tmp.name
        try:
            with self.assertRaises(ValueError):
                ab.procesar_csv(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_csv_vacio_con_cabeceras_escribe_header_en_out(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".csv", delete=False) as tmp:
            tmp.write("codigo_estudiante,curso,peaje_1,peaje_2,producto_autentico,convivencia_puntualidad,convivencia_cuidado_pares\n")
            in_path = tmp.name
        out_path = in_path + ".out.csv"
        try:
            filas = ab.procesar_csv(in_path)
            self.assertEqual(filas, [])
            ab.escribir_csv_seguro(out_path, filas)
            with open(out_path, encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows, [ab.FIELDNAMES])
        finally:
            os.unlink(in_path)
            if os.path.exists(out_path):
                os.unlink(out_path)

    def test_umbrales_personalizados(self):
        filas = ab.procesar_csv(os.path.join(ROOT, "ejemplo_semana2.csv"), umbral_acad=51.0, umbral_conv=70.0)
        estados = {f["Codigo_Estudiante"]: f["Estado_Temprano"] for f in filas}
        self.assertEqual(estados["EST-002"], "En ruta")

    def test_sanitizar_celda_formula_injection_js_y_python(self):
        gs_src = self._load_gs()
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
            0,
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
            "0",
        ]
        py_res = [ab.sanitizar_celda_csv(c) for c in casos]
        self.assertEqual(py_res, esperado)

        js_driver = (
            gs_src
            + "\nconst casos = "
            + json.dumps(casos)
            + ";\nconsole.log(JSON.stringify(casos.map(c => sanitizarCelda_(c))));\n"
        )
        self.assertEqual(json.loads(self._run_node(js_driver)), esperado)

    def test_codigo_gs_only_current_doc_y_protocolo_html(self):
        gs_src = self._load_gs()
        self.assertTrue(gs_src.startswith("/** @OnlyCurrentDoc */"))
        with open(os.path.join(ROOT, "protocolo-cuatro-filtros.html"), encoding="utf-8") as f:
            html_src = f.read()
        self.assertIn("print-mirror", html_src)
        self.assertIn("URL.revokeObjectURL", html_src)
        self.assertIn("<main", html_src)
        self.assertIn("aria-live=\"polite\"", html_src)


if __name__ == "__main__":
    unittest.main()
