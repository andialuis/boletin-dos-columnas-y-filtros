/** @OnlyCurrentDoc */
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

const ESTADO_SIN_DATOS = "Sin datos suficientes";

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("Evaluación Viveza Criolla")
    .addItem("1. Separar columnas y detectar rezagos (Semana 2)", "generarAlertasSemana2")
    .addItem("2. Generar resumen directivo sin datos personales", "generarResumenDirectivo")
    .addToUi();
}

function notificarError_(mensaje) {
  try {
    SpreadsheetApp.getUi().alert("Evaluación Viveza Criolla", mensaje, SpreadsheetApp.getUi().ButtonSet.OK);
  } catch (e) {
    // Ejecución sin contexto de interfaz (trigger o script directo).
  }
  throw new Error(mensaje);
}

function valorTexto_(valor) {
  return valor === null || valor === undefined ? "" : String(valor).trim();
}

function redondearHalfUp1_(valor) {
  if (valor === null || valor === undefined || !isFinite(valor)) return null;
  const factor = 10;
  const escalado = valor * factor;
  if (escalado >= 0) {
    return Math.floor(escalado + 0.5 + 1e-12) / factor;
  }
  return Math.ceil(escalado - 0.5 - 1e-12) / factor;
}

function indexarCabeceras_(cabeceras) {
  const mapa = Object.create(null);
  cabeceras.forEach((h, i) => {
    mapa[valorTexto_(h).toLowerCase()] = i;
  });
  return mapa;
}

function buscarCol_(mapa, nombresPosibles) {
  for (let i = 0; i < nombresPosibles.length; i++) {
    const key = nombresPosibles[i].toLowerCase();
    if (Object.prototype.hasOwnProperty.call(mapa, key)) return mapa[key];
  }
  return -1;
}

function clasificarEstudiante_(promAcad, indConv, umbralAcad, umbralConv) {
  if (promAcad === null || indConv === null) {
    return {
      estado: ESTADO_SIN_DATOS,
      accion: "Completar al menos una valoración académica y una de convivencia antes de clasificar."
    };
  }
  const acad = redondearHalfUp1_(promAcad);
  const conv = redondearHalfUp1_(indConv);

  if (acad < umbralAcad && conv >= umbralConv) {
    return {
      estado: "ALERTA: Rezago silencioso",
      accion: "Su buena conducta ocultaba dificultad académica. Activar DUA + nivelación de 5 min en clase."
    };
  }
  if (acad >= umbralAcad && conv < umbralConv) {
    return {
      estado: "ATENCIÓN: Convivencia (no bajar nota académica)",
      accion: "No penalizar calificación del área. Conversación privada y pacto de acuerdos de aula."
    };
  }
  if (acad < umbralAcad && conv < umbralConv) {
    return {
      estado: "PRIORIDAD ALTA: Activar Protocolo 4 Filtros",
      accion: "Citación confidencial con familia, apoyos DUA inmediatos y seguimiento interdisciplinario."
    };
  }
  return {
    estado: "En ruta",
    accion: "Mantener práctica de recuperación habitual."
  };
}

function generarAlertasSemana2() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const origen = ss.getSheetByName(CONFIG.HOJA_ORIGEN);
  if (!origen) {
    notificarError_("No se encontró la hoja '" + CONFIG.HOJA_ORIGEN + "'.");
  }

  const datos = origen.getDataRange().getValues();
  if (datos.length < 2) {
    notificarError_("La hoja '" + CONFIG.HOJA_ORIGEN + "' no tiene filas de estudiantes para analizar.");
  }

  const cab = indexarCabeceras_(datos[0]);
  const iCod = buscarCol_(cab, ["codigo_estudiante", "codigo", "id"]);
  const iCur = buscarCol_(cab, ["curso", "grado"]);
  const iP1 = buscarCol_(cab, ["peaje_1"]);
  const iP2 = buscarCol_(cab, ["peaje_2"]);
  const iProd = buscarCol_(cab, ["producto_autentico", "producto"]);
  const iPunt = buscarCol_(cab, ["convivencia_puntualidad", "puntualidad"]);
  const iCuid = buscarCol_(cab, ["convivencia_cuidado_pares", "convivencia", "cuidado_pares"]);

  if (iCod < 0 || iP1 < 0 || iP2 < 0 || iProd < 0 || iPunt < 0 || iCuid < 0) {
    notificarError_("Cabeceras requeridas faltantes en 'Registro'. Revisa ejemplo_semana2.csv.");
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
    const codigo = valorTexto_(fila[iCod]);
    if (!codigo) continue;

    const curso = iCur >= 0 ? valorTexto_(fila[iCur]) : "";
    const promAcadRaw = promedioNumerico_([fila[iP1], fila[iP2], fila[iProd]]);
    const indConvRaw = promedioNumerico_([fila[iPunt], fila[iCuid]]);
    const promAcad = promAcadRaw === null ? null : redondearHalfUp1_(promAcadRaw);
    const indConv = indConvRaw === null ? null : redondearHalfUp1_(indConvRaw);
    const clasificacion = clasificarEstudiante_(
      promAcad,
      indConv,
      CONFIG.UMBRAL_ACADEMICO_MIN,
      CONFIG.UMBRAL_CONVIVENCIA_MIN
    );

    salida.push([
      sanitizarCelda_(codigo),
      sanitizarCelda_(curso),
      promAcad === null ? "" : promAcad,
      indConv === null ? "" : indConv,
      clasificacion.estado,
      clasificacion.accion
    ]);
  }

  const hojaOut = prepararHoja_(ss, CONFIG.HOJA_ALERTAS);
  hojaOut.getRange(1, 1, salida.length, 2).setNumberFormat("@");
  hojaOut.getRange(1, 1, salida.length, salida[0].length).setValues(salida);
  if (salida.length >= 2) {
    hojaOut.getRange(2, 3, salida.length - 1, 2).setNumberFormat("0.0");
  }
  hojaOut.getRange(1, 1, 1, salida[0].length).setFontWeight("bold").setBackground("#0D1E36").setFontColor("#FFFFFF");
  aplicarColoresEstado_(hojaOut, salida.length);
  hojaOut.autoResizeColumns(1, salida[0].length);
  generarResumenDirectivo();
}

function generarResumenDirectivo() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const alertas = ss.getSheetByName(CONFIG.HOJA_ALERTAS);
  if (!alertas) {
    notificarError_("Primero ejecuta '1. Separar columnas y detectar rezagos (Semana 2)'.");
  }
  const filas = alertas.getDataRange().getValues();
  const conteos = Object.create(null);
  const categorias = [
    "En ruta",
    "ALERTA: Rezago silencioso",
    "ATENCIÓN: Convivencia (no bajar nota académica)",
    "PRIORIDAD ALTA: Activar Protocolo 4 Filtros",
    ESTADO_SIN_DATOS
  ];
  categorias.forEach(c => { conteos[c] = 0; });

  let totalConEstado = 0;
  for (let i = 1; i < filas.length; i++) {
    const est = valorTexto_(filas[i][4]);
    if (Object.prototype.hasOwnProperty.call(conteos, est)) {
      conteos[est]++;
      totalConEstado++;
    }
  }
  const tabla = [["Categoría Temprana (Semana 2)", "Estudiantes", "% del Curso"]];
  categorias.forEach(k => {
    const pct = totalConEstado > 0 ? conteos[k] / totalConEstado : 0;
    tabla.push([k, conteos[k], pct]);
  });

  const hojaRes = prepararHoja_(ss, CONFIG.HOJA_RESUMEN);
  hojaRes.getRange(1, 1, tabla.length, 3).setValues(tabla);
  hojaRes.getRange(2, 3, tabla.length - 1, 1).setNumberFormat("0.0%");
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
  if (numFilas < 2) {
    hoja.clearConditionalFormatRules();
    return;
  }
  const rango = hoja.getRange(2, 5, numFilas - 1, 1);
  const reglas = [
    SpreadsheetApp.newConditionalFormatRule().whenTextContains("PRIORIDAD ALTA").setBackground("#FEE2E2").setFontColor("#991B1B").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextContains("Rezago silencioso").setBackground("#FEF3C7").setFontColor("#92400E").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextContains("Convivencia").setBackground("#DBEAFE").setFontColor("#1E40AF").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo("En ruta").setBackground("#D1FAE5").setFontColor("#065F46").setRanges([rango]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo(ESTADO_SIN_DATOS).setBackground("#F3F4F6").setFontColor("#374151").setRanges([rango]).build()
  ];
  hoja.setConditionalFormatRules(reglas);
}

function sanitizarCelda_(valor) {
  const texto = valorTexto_(valor);
  return /^[=+\-@\t\r]/.test(texto) ? "'" + texto : texto;
}

function promedioNumerico_(valores) {
  const nums = valores
    .map(v => valorTexto_(v).replace(",", "."))
    .filter(s => s !== "")
    .map(Number)
    .filter(n => !isNaN(n) && isFinite(n));
  if (nums.length === 0) return null;
  return nums.reduce((acc, v) => acc + v, 0) / nums.length;
}
