"""Analizador CLI offline con paridad exacta respecto a Codigo.gs."""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP
import json
import math
import re
import sys

UMBRAL_ACADEMICO_MIN = 60.0
UMBRAL_CONVIVENCIA_MIN = 70.0
ESTADO_SIN_DATOS = "Sin datos suficientes"

FIELDNAMES = [
    "Codigo_Estudiante",
    "Curso",
    "Promedio_Academico_ColA",
    "Indice_Convivencia_ColB",
    "Estado_Temprano",
    "Accion_Recomendada",
]

ALIAS_COLUMNAS = {
    "codigo": ["codigo_estudiante", "codigo", "id"],
    "curso": ["curso", "grado"],
    "peaje_1": ["peaje_1"],
    "peaje_2": ["peaje_2"],
    "producto": ["producto_autentico", "producto"],
    "puntualidad": ["convivencia_puntualidad", "puntualidad"],
    "cuidado_pares": ["convivencia_cuidado_pares", "convivencia", "cuidado_pares"],
}

CAMPOS_REQUERIDOS = ["codigo", "peaje_1", "peaje_2", "producto", "puntualidad", "cuidado_pares"]
_FORMULA_RE = re.compile(r"^[=+\-@\t\r]")


def texto_seguro(valor):
    return "" if valor is None else str(valor).strip()


def sanitizar_celda_csv(valor):
    texto = texto_seguro(valor)
    return "'" + texto if _FORMULA_RE.match(texto) else texto


def redondear_half_up_1(valor):
    if valor is None or not math.isfinite(valor):
        return None
    d = Decimal(str(valor)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(d)


def promedio_numerico(valores):
    nums = []
    for v in valores:
        s = texto_seguro(v).replace(",", ".")
        if not s:
            continue
        try:
            n = float(s)
        except ValueError:
            continue
        if not math.isfinite(n):
            continue
        nums.append(n)
    if not nums:
        return None
    return sum(nums) / len(nums)


def clasificar_estudiante(
    prom_acad,
    ind_conv,
    umbral_acad=UMBRAL_ACADEMICO_MIN,
    umbral_conv=UMBRAL_CONVIVENCIA_MIN,
):
    if prom_acad is None or ind_conv is None:
        return (
            ESTADO_SIN_DATOS,
            "Completar al menos una valoración académica y una de convivencia antes de clasificar.",
        )
    acad = redondear_half_up_1(prom_acad)
    conv = redondear_half_up_1(ind_conv)
    if acad is None or conv is None:
        return (
            ESTADO_SIN_DATOS,
            "Completar al menos una valoración académica y una de convivencia antes de clasificar.",
        )
    if acad < umbral_acad and conv >= umbral_conv:
        return (
            "ALERTA: Rezago silencioso",
            "Su buena conducta ocultaba dificultad académica. Activar DUA + nivelación de 5 min en clase.",
        )
    if acad >= umbral_acad and conv < umbral_conv:
        return (
            "ATENCIÓN: Convivencia (no bajar nota académica)",
            "No penalizar calificación del área. Conversación privada y pacto de acuerdos de aula.",
        )
    if acad < umbral_acad and conv < umbral_conv:
        return (
            "PRIORIDAD ALTA: Activar Protocolo 4 Filtros",
            "Citación confidencial con familia, apoyos DUA inmediatos y seguimiento interdisciplinario.",
        )
    return (
        "En ruta",
        "Mantener práctica de recuperación habitual.",
    )


def detectar_delimitador(primera_linea):
    if not primera_linea:
        return ","
    try:
        dialect = csv.Sniffer().sniff(primera_linea, delimiters=",;\t")
        if dialect.delimiter in (",", ";", "\t"):
            return dialect.delimiter
    except csv.Error:
        pass
    conteos = {d: primera_linea.count(d) for d in (",", ";", "\t")}
    mejor = max(conteos, key=conteos.get)
    return mejor if conteos[mejor] > 0 else ","


def _obtener_valor_alias(norm, clave):
    for alias in ALIAS_COLUMNAS[clave]:
        if alias in norm:
            return norm[alias]
    return None


def _validar_cabeceras(cabeceras):
    presentes = {texto_seguro(h).lower() for h in (cabeceras or []) if h is not None}
    faltantes = []
    for clave in CAMPOS_REQUERIDOS:
        if not any(alias in presentes for alias in ALIAS_COLUMNAS[clave]):
            faltantes.append(ALIAS_COLUMNAS[clave][0])
    if faltantes:
        raise ValueError(
            "Cabeceras requeridas faltantes en CSV: " + ", ".join(faltantes)
        )


def procesar_csv(
    csv_path,
    umbral_acad=UMBRAL_ACADEMICO_MIN,
    umbral_conv=UMBRAL_CONVIVENCIA_MIN,
):
    if not math.isfinite(umbral_acad) or not math.isfinite(umbral_conv):
        raise ValueError("Los umbrales deben ser números finitos.")

    resultados = []
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        primera_linea = f.readline()
        delim = detectar_delimitador(primera_linea)
        f.seek(0)
        reader = csv.DictReader(f, delimiter=delim)
        if not reader.fieldnames:
            raise ValueError("El archivo CSV no contiene fila de encabezados.")
        _validar_cabeceras(reader.fieldnames)

        for row in reader:
            norm = {
                texto_seguro(k).lower(): texto_seguro(v)
                for k, v in row.items()
                if k is not None
            }
            codigo = texto_seguro(_obtener_valor_alias(norm, "codigo"))
            if not codigo:
                continue
            curso = texto_seguro(_obtener_valor_alias(norm, "curso"))
            prom_acad_raw = promedio_numerico([
                _obtener_valor_alias(norm, "peaje_1"),
                _obtener_valor_alias(norm, "peaje_2"),
                _obtener_valor_alias(norm, "producto"),
            ])
            ind_conv_raw = promedio_numerico([
                _obtener_valor_alias(norm, "puntualidad"),
                _obtener_valor_alias(norm, "cuidado_pares"),
            ])
            prom_acad = redondear_half_up_1(prom_acad_raw)
            ind_conv = redondear_half_up_1(ind_conv_raw)
            estado, accion = clasificar_estudiante(
                prom_acad,
                ind_conv,
                umbral_acad=umbral_acad,
                umbral_conv=umbral_conv,
            )
            resultados.append({
                "Codigo_Estudiante": codigo,
                "Curso": curso,
                "Promedio_Academico_ColA": prom_acad,
                "Indice_Convivencia_ColB": ind_conv,
                "Estado_Temprano": estado,
                "Accion_Recomendada": accion,
            })
    return resultados


def escribir_csv_seguro(out_path, filas):
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for fila in filas:
            writer.writerow({
                "Codigo_Estudiante": sanitizar_celda_csv(fila["Codigo_Estudiante"]),
                "Curso": sanitizar_celda_csv(fila["Curso"]),
                "Promedio_Academico_ColA": "" if fila["Promedio_Academico_ColA"] is None else fila["Promedio_Academico_ColA"],
                "Indice_Convivencia_ColB": "" if fila["Indice_Convivencia_ColB"] is None else fila["Indice_Convivencia_ColB"],
                "Estado_Temprano": sanitizar_celda_csv(fila["Estado_Temprano"]),
                "Accion_Recomendada": sanitizar_celda_csv(fila["Accion_Recomendada"]),
            })


def main():
    parser = argparse.ArgumentParser(description="Analiza planilla de boletín a dos columnas (Semana 2)")
    parser.add_argument("csv_path", help="Ruta al archivo CSV de entrada (admite UTF-8/BOM y ',', ';' o tab)")
    parser.add_argument("--out", help="Archivo CSV opcional de salida")
    parser.add_argument("--json", action="store_true", help="Imprime salida en formato JSON")
    parser.add_argument(
        "--umbral-academico",
        type=float,
        default=UMBRAL_ACADEMICO_MIN,
        help=f"Nota mínima académica para estar en ruta (default: {UMBRAL_ACADEMICO_MIN})",
    )
    parser.add_argument(
        "--umbral-convivencia",
        type=float,
        default=UMBRAL_CONVIVENCIA_MIN,
        help=f"Índice mínimo de convivencia (default: {UMBRAL_CONVIVENCIA_MIN})",
    )
    args = parser.parse_args()

    filas = procesar_csv(
        args.csv_path,
        umbral_acad=args.umbral_academico,
        umbral_conv=args.umbral_convivencia,
    )
    if args.out:
        escribir_csv_seguro(args.out, filas)

    if args.json:
        print(json.dumps(filas, indent=2, ensure_ascii=False, allow_nan=False))
    else:
        for r in filas:
            print(
                f"{r['Codigo_Estudiante']} | ColA={r['Promedio_Academico_ColA']} "
                f"| ColB={r['Indice_Convivencia_ColB']} -> {r['Estado_Temprano']}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
