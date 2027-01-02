/**
 * Boletín a Dos Columnas + Alertas Tempranas de Semana 2 + Resumen Directivo
 * Basado en "Didáctica con Viveza Criolla" (Luis Alfredo Andia Valverde)
 * Licencia MIT - https://github.com/andialuis
 */

const CONFIG = {
  HOJA_ORIGEN: "Registro",
  HOJA_ALERTAS: "Alertas_Semana_2",
  HOJA_RESUMEN: "Resumen_Directivo",
  UMBRAL_ACADEMICO_MIN: 60,
  UMBRAL_CONVIVENCIA_MIN: 70
};

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("Evaluación Viveza Criolla")
    .addItem("1. Separar columnas y detectar rezagos (Semana 2)", "generarAlertasSemana2")
    .addItem("2. Generar resumen directivo sin datos personales", "generarResumenDirectivo")
    .addToUi();
}

function indexarCabeceras_(cabeceras) {
  const mapa = {};
  cabeceras.forEach((h, i) => {
    mapa[String(h).trim().toLowerCase()] = i;
  });
  return mapa;
}

function buscarCol_(mapa, nombresPosibles) {
  for (let i = 0; i < nombresPosibles.length; i++) {
    const key = nombresPosibles[i].toLowerCase();
    if (key in mapa) return mapa[key];
  }
  return -1;
}

function generarAlertasSemana2() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const origen = ss.getSheetByName(CONFIG.HOJA_ORIGEN);
  if (!origen) {
    throw new Error("No se encontró la hoja '" + CONFIG.HOJA_ORIGEN + "'.");
  }

  const datos = origen.getDataRange().getValues();
  if (datos.length < 2) return;

  const cab = indexarCabeceras_(datos[0]);
  const iCod = buscarCol_(cab, ["codigo_estudiante", "codigo", "id"]);
  const iCur = buscarCol_(cab, ["curso", "grado"]);
  const iP1 = buscarCol_(cab, ["peaje_1"]);
  const iP2 = buscarCol_(cab, ["peaje_2"]);
  const iProd = buscarCol_(cab, ["producto_autentico", "producto"]);
  const iPunt = buscarCol_(cab, ["convivencia_puntualidad", "puntualidad"]);
  const iCuid = buscarCol_(cab, ["convivencia_cuidado_pares", "convivencia", "cuidado_pares"]);

  if (iCod < 0 || iP1 < 0 || iP2 < 0 || iProd < 0 || iPunt < 0 || iCuid < 0) {
    throw new Error("Cabeceras requeridas faltantes en 'Registro'. Revisa ejemplo_semana2.csv.");
  }

  const salida = [[
    "Codigo_Estudiante",
    "Curso",
    "Promedio_Academico_ColA",
    "Indice_Convivencia_ColB",
    "Estado_Temprano",
    "Accion_Recomendada"
  ]];

  for (let i = 1; i < datos.length; i++) {
    const fila = datos[i];
    const codigo = String(fila[iCod] || "").trim();
    if (!codigo) continue;

    const curso = iCur >= 0 ? String(fila[iCur] || "").trim() : "";
    const promAcad = promedioNumerico_([fila[iP1], fila[iP2], fila[iProd]]);
    const indConv = promedioNumerico_([fila[iPunt], fila[iCuid]]);

    let estado = "En ruta";
    let accion = "Mantener práctica de recuperación habitual.";

    if (promAcad < CONFIG.UMBRAL_ACADEMICO_MIN && indConv >= CONFIG.UMBRAL_CONVIVENCIA_MIN) {
      estado = "ALERTA: Rezago silencioso";
      accion = "Su buena conducta ocultaba dificultad académica. Activar DUA + nivelación de 5 min en clase.";
    } else if (promAcad >= CONFIG.UMBRAL_ACADEMICO_MIN && indConv < CONFIG.UMBRAL_CONVIVENCIA_MIN) {
      estado = "ATENCIÓN: Convivencia (no bajar nota académica)";
      accion = "No penalizar calificación del área. Conversación privada y pacto de acuerdos de aula.";
    } else if (promAcad < CONFIG.UMBRAL_ACADEMICO_MIN && indConv < CONFIG.UMBRAL_CONVIVENCIA_MIN) {
      estado = "PRIORIDAD ALTA: Activar Protocolo 4 Filtros";
      accion = "Citación confidencial con familia, apoyos DUA inmediatos y seguimiento interdisciplinario.";
    }

    salida.push([
      sanitizarCelda_(codigo),
      sanitizarCelda_(curso),
      Math.round(promAcad * 10) / 10,
      Math.round(indConv * 10) / 10,
      estado,
      accion
    ]);
  }

  const hojaOut = prepararHoja_(ss, CONFIG.HOJA_ALERTAS);
  hojaOut.getRange(1, 1, salida.length, salida[0].length).setValues(salida);
  hojaOut.getRange(1, 1, 1, salida[0].length).setFontWeight("bold").setBackground("#0D1E36").setFontColor("#FFFFFF");
  aplicarColoresEstado_(hojaOut, salida.length);
  hojaOut.autoResizeColumns(1, salida[0].length);
  generarResumenDirectivo();
}

function generarResumenDirectivo() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const alertas = ss.getSheetByName(CONFIG.HOJA_ALERTAS);
  if (!alertas) return;
  const filas = alertas.getDataRange().getValues();
  const conteos = {
    "En ruta": 0,
    "ALERTA: Rezago silencioso": 0,
    "ATENCIÓN: Convivencia (no bajar nota académica)": 0,
    "PRIORIDAD ALTA: Activar Protocolo 4 Filtros": 0
  };
  for (let i = 1; i < filas.length; i++) {
    const est = filas[i][4];
    if (est in conteos) conteos[est]++;
  }
  const total = Math.max(1, filas.length - 1);
  const tabla = [["Categoría Temprana (Semana 2)", "Estudiantes", "% del Curso"]];
  Object.keys(conteos).forEach(k => {
    tabla.push([k, conteos[k], Math.round((conteos[k] / total) * 1000) / 10 + "%"]);
  });

  const hojaRes = prepararHoja_(ss, CONFIG.HOJA_RESUMEN);
  hojaRes.getRange(1, 1, tabla.length, 3).setValues(tabla);
  hojaRes.getRange(1, 1, 1, 3).setFontWeight("bold").setBackground("#0D1E36").setFontColor("#FFFFFF");
  hojaRes.autoResizeColumns(1, 3);
}

function prepararHoja_(ss, nombre) {
  let hoja = ss.getSheetByName(nombre);
  if (!hoja) hoja = ss.insertSheet(nombre);
  else hoja.clear();
  return hoja;
}

function aplicarColoresEstado_(hoja, numFilas) {
  if (numFilas < 2) return;
  const rango = hoja.getRange(2, 5, numFilas - 1, 1);
  const reglas = [
    SpreadsheetApp.newConditionalFormatRule().whenTextContains("PRIORIDAD ALTA").setBackground("#FEE2E2").setFontColor("#991B1B").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextContains("Rezago silencioso").setBackground("#FEF3C7").setFontColor("#92400E").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextContains("Convivencia").setBackground("#DBEAFE").setFontColor("#1E40AF").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo("En ruta").setBackground("#D1FAE5").setFontColor("#065F46").setRanges([rango]).build()
  ];
  hoja.setConditionalFormatRules(reglas);
}

function sanitizarCelda_(valor) {
  const texto = String(valor === null || valor === undefined ? "" : valor).trim();
  return /^[=+\-@\t\r]/.test(texto) ? "'" + texto : texto;
}

function promedioNumerico_(valores) {
  const nums = valores
    .map(v => String(v === null || v === undefined ? "" : v).trim().replace(",", "."))
    .filter(s => s !== "")
    .map(Number)
    .filter(n => !isNaN(n) && isFinite(n));
  if (nums.length === 0) return 0;
  return nums.reduce((acc, v) => acc + v, 0) / nums.length;
}
