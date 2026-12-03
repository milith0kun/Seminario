"""Verificaciones automáticas de la preetapa de datos.

Ejecutar desde la raíz del proyecto (después de ejecutar el notebook):
    python -m pytest datasets/tests -q
"""
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(os.environ.get("PROYECTO_RAIZ", Path(__file__).resolve().parents[2]))
DS = RAIZ / "datasets"
D, BANCO, PROC = DS / "descargados", DS / "banco_candidatos", DS / "procesados"

ESTADOS_QA = {"pendiente_revision", "excluido"}
PREFIJOS_ALERTA = {f"B{i}" for i in range(1, 13)}
DESCARTADAS = ("gmezan", "jw300", "iwslt", "synthetic", "flores", "alpaca")
COLS_REVISION = ["revisor_id", "variedad_confirmada (chanka/collao/otra/no_determinable)", "comprensibilidad (0-2)", "pertinencia (0-2)",
                 "correccion_linguistica (0-2)", "adecuacion_variedad (0-2)", "naturalidad (0-2)", "decision (aprobar/corregir/rechazar)"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


@pytest.fixture(scope="module")
def qa():
    return pd.read_parquet(BANCO / "candidatos_qa.parquet")


@pytest.fixture(scope="module")
def aux():
    return pd.read_parquet(BANCO / "textos_auxiliares.parquet")


def test_originales_integros():
    """Lectura correcta: los archivos originales existen y no cambiaron (sha256 del manifiesto de auditoría)."""
    man = json.load(open(DS / "reportes" / "auditoria_eda.json", encoding="utf8"))["archivos"]
    malos = [r for r, (_, s) in man.items() if not (D / r).exists() or sha256(D / r) != s]
    assert not malos, f"originales faltantes o modificados: {malos[:5]}"


@pytest.mark.parametrize("ruta", ["banco_candidatos/candidatos_qa.parquet", "banco_candidatos/candidatos_qa.csv", "banco_candidatos/textos_auxiliares.parquet",
                                  "banco_candidatos/recursos.csv", "banco_candidatos/plantilla_revision_hablantes.csv", "banco_candidatos/README.md",
                                  "procesados/candidatos_qa_vigentes.parquet", "procesados/textos_auxiliares_vigentes.parquet",
                                  "procesados/registro_transformaciones.csv", "procesados/registro_exclusiones.csv",
                                  "procesados/registro_transformaciones_auxiliares.csv", "procesados/registro_exclusiones_auxiliares.csv",
                                  "procesados/textos_en_varias_fuentes.csv", "procesados/pares_dudosos_para_revision.csv", "procesados/manifiesto_salidas.csv",
                                  "procesados/datos_completos_todas_las_fuentes.csv", "procesados/datos_completos_todas_las_fuentes.parquet",
                                  "procesados/alertas.csv", "procesados/equivalencias_candidatas.csv", "reportes/ejecucion_eda.json",
                                  "reportes/tokenizacion_config.json", "eda/tablas/00_fuentes_licencias.csv", "eda/tablas/05_solapamiento.csv",
                                  "eda/tablas/04_catalogo_alertas.csv", "eda/tablas/02_puerta_originales.csv",
                                  "banco_candidatos/muestra_calibracion_alertas.csv", "eda/tablas/04_muestreo_alertas.csv",
                                  "eda/tablas/06_estado_candidatos.csv", "eda/tablas/06_salidas_post_validacion.csv",
                                  "validado/README.md", "particiones/README.md"])
def test_salidas_existen(ruta):
    p = DS / ruta
    assert p.exists() and p.stat().st_size > 0, f"falta o está vacío: {ruta}"


def test_ids_unicos(qa, aux):
    assert qa["id"].is_unique, "ids de candidatos repetidos"
    assert aux["uid"].is_unique, "uids de textos auxiliares repetidos"


def test_sin_aprobaciones_ficticias(qa):
    assert set(qa["estado_revision"]) <= ESTADOS_QA, f"estados no permitidos: {set(qa['estado_revision']) - ESTADOS_QA}"
    plant = pd.read_csv(BANCO / "plantilla_revision_hablantes.csv", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    for c in COLS_REVISION:
        assert (plant[c] == "").all(), f"la plantilla tiene valores en '{c}' (no debe haber revisiones ficticias)"


def test_originales_conservados(qa):
    muri = pd.read_json(D / "muri_it_quechua.jsonl", lines=True, dtype=False)
    linea = qa["id_origen"].str.extract(r":L(\d+)$")[0].astype(int) - 1
    assert (qa["pregunta_original"].values == muri["input"].values[linea]).all(), "pregunta_original no coincide con el archivo de origen"
    assert (qa["respuesta_original"].values == muri["output"].values[linea]).all(), "respuesta_original no coincide con el archivo de origen"
    assert len(qa) == len(muri), "el banco no contiene todos los registros de origen"


def test_exclusiones_justificadas(qa, aux):
    ex = qa[qa["estado_revision"] == "excluido"]
    assert (ex["justificacion_exclusion"].str.len() > 0).all(), "exclusión sin justificación en candidatos"
    ids = set(qa["id"])
    ref = ex["justificacion_exclusion"].str.extract(r"(muri-\d{5})")[0].dropna()
    assert ref.isin(ids).all(), "una exclusión por duplicado apunta a un id inexistente"
    ea = aux[aux["estado"] == "excluido"]
    assert (ea["justificación_exclusión"].str.len() > 0).all(), "exclusión sin justificación en auxiliares"
    assert (qa.loc[qa["estado_revision"] != "excluido", "justificacion_exclusion"] == "").all(), "candidato vigente con justificación de exclusión"


def test_categorias_separadas(qa, aux):
    assert qa["fuente"].str.startswith("MURI-IT").all(), "hay fuentes distintas de MURI-IT entre los candidatos pregunta-respuesta"
    assert set(aux["categoria"]) == {"auxiliar"}, "los textos auxiliares tienen otra categoría"
    for t in DESCARTADAS:
        assert not aux["fuente"].str.lower().str.contains(t).any(), f"aparece una fuente descartada: {t}"
    rec = pd.read_csv(BANCO / "recursos.csv")
    assert {"qa_candidato", "auxiliar", "normativo", "descartado"} <= set(rec["categoría"]), "faltan categorías en el registro de recursos"


def test_procedencia(qa, aux):
    for c in ["fuente", "url", "licencia", "tipo_procedencia", "id_origen"]:
        assert (qa[c].astype(str).str.len() > 0).all(), f"candidato sin '{c}'"
    viv = aux[aux["estado"] != "excluido"]
    assert viv["fuentes"].notna().all() and (viv["fuentes"].str.len() > 0).all(), "texto auxiliar sin lista de procedencias"


def test_alertas_validas(qa):
    codigos = qa["alertas"].dropna().str.split(";").explode().dropna()
    codigos = codigos[codigos != ""]
    assert codigos.str.split(" ").str[0].isin(PREFIJOS_ALERTA).all(), "código de alerta desconocido"


def test_vigentes_completos(qa):
    viv = qa[qa["estado_revision"] == "pendiente_revision"]
    assert viv["grupo_semantico_provisional"].notna().all(), "candidato vigente sin grupo semántico provisional"
    assert viv["respuesta_breve_propuesta"].str.len().gt(0).all(), "candidato vigente sin respuesta propuesta"


def test_sin_particiones_de_tesis(qa):
    """No se asigna ni se usa ningún conjunto de prueba de la tesis en la preetapa."""
    assert (qa["particion_tesis"] == "sin_asignar").all()


def test_manifiesto_salidas():
    man = pd.read_csv(PROC / "manifiesto_salidas.csv")
    for r in man.itertuples():
        p = RAIZ / r.archivo
        assert p.exists() and sha256(p) == r.sha256, f"el manifiesto no coincide con {r.archivo}"


def test_archivo_completo_reune_todas_las_fuentes(qa, aux):
    """El archivo completo contiene TODAS las filas de candidatos y de auxiliares, con fuente y licencia."""
    c = pd.read_parquet(PROC / "datos_completos_todas_las_fuentes.parquet")
    assert len(c) == len(qa) + len(aux), "el archivo completo no tiene todas las filas"
    assert set(c["fuente"]) == {"MURI-IT", "Llamacha", "AmericasNLP dev", "AmericasNLP diccionario", "AmericasNLP extra", "AmericasNLI", "RosettIA"}
    assert set(c["categoria"]) == {"qa_candidato", "auxiliar"}
    assert c["licencia"].notna().all() and c["id"].is_unique


def test_registro_transformaciones_reversible(qa):
    """QA-02: cada cambio guarda texto completo antes/después, regla y versión; aplicar 'después' reproduce el normalizado."""
    r = pd.read_csv(PROC / "registro_transformaciones.csv", dtype=str, keep_default_na=False)
    for c in ["id", "campo", "regla_id", "version_regla", "texto_antes", "texto_despues", "motivo", "fecha", "automatico"]:
        assert c in r.columns, f"falta la columna '{c}' en el registro de transformaciones"
    ult = r.groupby(["id", "campo"]).tail(1).set_index(["id", "campo"])["texto_despues"]
    q = qa.set_index("id")
    for (i, campo), despues in ult.head(500).items():
        col = "pregunta_normalizada" if campo == "pregunta" else "respuesta_normalizada"
        assert q.at[i, col] == despues, f"el registro no reproduce el texto normalizado de {i} ({campo})"


def test_exclusion_solo_tecnica(qa, aux):
    """QA-04: ninguna exclusión se basa en alertas, dominio, variedad o longitud."""
    ex = qa.loc[qa["estado_revision"] == "excluido", "justificacion_exclusion"]
    assert ex.str.match(r"^(pregunta o respuesta vacía|duplicado exacto)").all(), "exclusión de candidatos no técnica"
    ea = aux.loc[aux["estado"] == "excluido", "justificación_exclusión"]
    assert ea.str.match(r"^(texto vacío|duplicado exacto)").all(), "exclusión de auxiliares no técnica"


def test_alertas_trazables(qa):
    """QA-05: cada alerta tiene registro, código del catálogo, severidad y evidencia."""
    a = pd.read_csv(PROC / "alertas.csv", dtype=str, keep_default_na=False)
    cat = pd.read_csv(DS / "eda" / "tablas" / "04_catalogo_alertas.csv", dtype=str)
    assert set(a["codigo"]) <= set(cat["codigo"]), "alerta fuera del catálogo"
    assert (a["evidencia"].str.len() > 0).all() and (a["severidad"].str.len() > 0).all(), "alerta sin evidencia o severidad"
    assert set(a["record_id"]) <= set(qa["id"]), "alerta que apunta a un registro inexistente"
    assert set(a["estado_revision"]) == {"pendiente"}, "no debe haber alertas resueltas sin revisión humana"


def test_variedad_no_inferida(qa):
    """Protocolo §8: el indicio ortográfico nunca se usa como variedad confirmada."""
    assert (qa["variedad_confirmada"].fillna("") == "").all(), "variedad confirmada sin revisión de hablantes"
    assert (qa["dominio_confirmado"].fillna("") == "").all(), "dominio confirmado sin revisión de hablantes"


def test_sin_variable_objetivo_artificial(qa):
    """Protocolo §12: se retiró la 'variable objetivo' sin alertas / con alertas."""
    assert "grupo_objetivo" not in qa.columns
    vig = pd.read_parquet(PROC / "candidatos_qa_vigentes.parquet")
    assert "grupo_objetivo" not in vig.columns


def test_calibracion_sin_veredictos_ficticios():
    """Manual §22/§33: la muestra de calibración cubre las reglas disparadas y no trae veredictos inventados."""
    c = pd.read_csv(BANCO / "muestra_calibracion_alertas.csv", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    assert (c["veredicto (verdadero_problema/falso_positivo/no_determinable)"] == "").all(), "veredictos de calibración sin revisión"
    a = pd.read_csv(PROC / "alertas.csv", dtype=str, keep_default_na=False)
    assert set(c["codigo"]) == set(a["codigo"]), "hay reglas disparadas sin casos en la muestra de calibración"


def test_sin_corpus_validado_ni_particiones():
    """Manual §12/§18: sin aprobaciones no hay corpus validado ni particiones de la tesis."""
    for carpeta in ["validado", "particiones"]:
        assert {p.name for p in (DS / carpeta).iterdir()} <= {"README.md"}, f"'{carpeta}' contiene datos antes de la revisión humana"


def test_respuesta_no_recortada(qa):
    """Protocolo §4.2: la respuesta normalizada no se recorta (solo correcciones técnicas)."""
    viv = qa[qa["estado_revision"] == "pendiente_revision"]
    assert (viv["respuesta_normalizada"].str.len() >= viv["respuesta_breve_propuesta"].str.len()).all()
    con_pie = viv[viv["segmento_pie_web"].fillna("") != ""]
    assert con_pie["alertas"].str.contains("B9", regex=False).all(), "pie de página sin alerta B9"
