"""Analizador CLI offline con paridad exacta respecto a Codigo.gs."""
import argparse
import csv
import json
import os
import sys

UMBRAL_ACADEMICO_MIN = 60.0
UMBRAL_CONVIVENCIA_MIN = 70.0


def promedio_numerico(valores):
    nums = []
    for v in valores:
        s = str(v or "").strip().replace(",", ".")
        if not s:
            continue
        try:
            nums.append(float(s))
        except ValueError:
            continue
    return sum(nums) / len(nums) if nums else 0.0


def clasificar_estudiante(prom_acad, ind_conv):
    if prom_acad < UMBRAL_ACADEMICO_MIN and ind_conv >= UMBRAL_CONVIVENCIA_MIN:
        return (
            "ALERTA: Rezago silencioso",
            "Su buena conducta ocultaba dificultad académica. Activar DUA + nivelación de 5 min en clase.",
        )
    if prom_acad >= UMBRAL_ACADEMICO_MIN and ind_conv < UMBRAL_CONVIVENCIA_MIN:
        return (
            "ATENCIÓN: Convivencia (no bajar nota académica)",
            "No penalizar calificación del área. Conversación privada y pacto de acuerdos de aula.",
        )
    if prom_acad < UMBRAL_ACADEMICO_MIN and ind_conv < UMBRAL_CONVIVENCIA_MIN:
        return (
            "PRIORIDAD ALTA: Activar Protocolo 4 Filtros",
            "Citación confidencial con familia, apoyos DUA inmediatos y seguimiento interdisciplinario.",
        )
    return (
        "En ruta",
        "Mantener práctica de recuperación habitual.",
    )


def procesar_csv(csv_path):
    resultados = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            norm = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
            codigo = norm.get("codigo_estudiante") or norm.get("codigo") or ""
            if not codigo:
                continue
            prom_acad = round(promedio_numerico([norm.get("peaje_1"), norm.get("peaje_2"), norm.get("producto_autentico")]), 1)
            ind_conv = round(promedio_numerico([norm.get("convivencia_puntualidad"), norm.get("convivencia_cuidado_pares")]), 1)
            estado, accion = clasificar_estudiante(prom_acad, ind_conv)
            resultados.append({
                "Codigo_Estudiante": codigo,
                "Curso": norm.get("curso", ""),
                "Promedio_Academico_ColA": prom_acad,
                "Indice_Convivencia_ColB": ind_conv,
                "Estado_Temprano": estado,
                "Accion_Recomendada": accion,
            })
    return resultados


def main():
    parser = argparse.ArgumentParser(description="Analiza planilla de boletín a dos columnas (Semana 2)")
    parser.add_argument("csv_path", help="Ruta al archivo CSV de entrada")
    parser.add_argument("--out", help="Archivo CSV opcional de salida")
    parser.add_argument("--json", action="store_true", help="Imprime salida en formato JSON")
    args = parser.parse_args()

    filas = procesar_csv(args.csv_path)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(filas[0].keys()) if filas else [])
            if filas:
                writer.writeheader()
                writer.writerows(filas)

    if args.json:
        print(json.dumps(filas, indent=2, ensure_ascii=False))
    else:
        for r in filas:
            print(f"{r['Codigo_Estudiante']} | ColA={r['Promedio_Academico_ColA']} | ColB={r['Indice_Convivencia_ColB']} -> {r['Estado_Temprano']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
