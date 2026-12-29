# Boletín a Dos Columnas y Protocolo de Cuatro Filtros

[![Pruebas](https://img.shields.io/badge/Apps_Script_%2B_CLI-Validado-0D1E36.svg)](analizar_boletin.py)
[![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-059669.svg)](LICENSE)

Suite doble (**Google Apps Script + CLI Python offline + Ficha interactiva imprimible**) para separar el aprendizaje académico de la convivencia, detectar rezagos silenciosos en Semana 2 y aplicar el **Protocolo de Cuatro Filtros** conforme a la normativa escolar vigente.

![Vista de la ficha operativa del Protocolo de Cuatro Filtros](docs/preview.png)

## Componentes robustos incluidos

1. **`Codigo.gs` (Google Sheets / Workspace):**
   - Indexación dinámica por nombre de cabecera (resiste reordenamiento de columnas).
   - Reglas de formato condicional automáticas en `Alertas_Semana_2`.
   - Generación automática de `Resumen_Directivo` con porcentajes agregados sin datos personales.
2. **`analizar_boletin.py` (CLI local 100 % offline):**
   - Paridad exacta con `Codigo.gs` para colegios o docentes que trabajan con CSV locales:
     ```bash
     python analizar_boletin.py ejemplo_semana2.csv --out alertas.csv
     ```
3. **`protocolo-cuatro-filtros.html`:**
   - Acta operativa imprimible (A4/Carta) con casillas de verificación por filtro, código anónimo de caso y exportación limpia `.json` sin almacenar datos en red.
   - Demo en vivo (GitHub Pages): https://andialuis.github.io/boletin-dos-columnas-y-filtros/

## Cómo adoptarlo en tu colegio en 3 pasos

1. **Google Sheets (nube):** crea una hoja llamada `Registro` con las columnas de `ejemplo_semana2.csv`, pega [`Codigo.gs`](Codigo.gs) en *Extensiones → Apps Script* y recarga la hoja para usar el menú **Evaluación Viveza Criolla**.
2. **Excel / CSV local (100 % offline):** exporta tu planilla en CSV (admite **UTF-8 con BOM**, delimitador `,` o `;` y decimales con coma o punto) y ajusta tu escala nacional con flags opcionales:
   ```bash
   python analizar_boletin.py ejemplo_semana2.csv --umbral-academico 51 --umbral-convivencia 70 --out alertas.csv
   ```
3. **Acta operativa imprimible:** abre https://andialuis.github.io/boletin-dos-columnas-y-filtros/ sin instalar nada.

## Pruebas unitarias locales

```bash
python -m unittest discover -s tests -v
```
