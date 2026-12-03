"""Genera Limpieza_Exploracion_MURI_IT.ipynb (preetapa de datos de la tesis).

Uso, desde la raíz del proyecto o desde datasets/eda:
    python datasets/eda/construir_notebook.py
    python -m nbconvert --to notebook --execute --inplace datasets/eda/Limpieza_Exploracion_MURI_IT.ipynb

El notebook NO entrena modelos ni usa conjuntos de prueba de la tesis.
"""
import os

import nbformat as nbf

C = []


def md(s):
    C.append(nbf.v4.new_markdown_cell(s.strip()))


def code(s):
    C.append(nbf.v4.new_code_cell(s.strip()))


def seccion(titulo, objetivo, tesis, limites, salida):
    """Cabecera fija de cada sección: los números NUNCA se escriben aquí (se calculan en las celdas)."""
    md(f"""
{titulo}

| | |
|---|---|
| **1. Objetivo** | {objetivo} |
| **8. Relación con la tesis** | {tesis} |
| **9. Limitaciones** | {limites} |
| **10. Salida** | {salida} |

Los puntos 2 a 7 (datos de entrada, muestra inicial, procedimiento, resultado, visualización e interpretación) están en las celdas siguientes y se calculan al ejecutar.
""")


# =============================================================================  PORTADA
md(r"""
# Preetapa de datos: captura, limpieza controlada y exploración de fuentes en quechua sureño

**Tesis:** *Efecto de QLoRA en la calidad de respuestas de un modelo de lenguaje compacto en quechua sureño* (chanka `quy` y collao `quz`).

**Alcance de este notebook:** recopilar, inspeccionar, limpiar, explorar y controlar la calidad de las fuentes, y preparar un **banco de candidatos** para la revisión de hablantes.

> **Restricción absoluta:** aquí **no** se entrena ningún modelo, no se ejecuta QLoRA, no se generan respuestas ni se usa conjunto de prueba alguno de la tesis. Los tokenizadores se usan solo para **contar tokens** de textos existentes. El piloto y el entrenamiento son fases posteriores.

**Documentos rectores:** el plan de tesis vigente (`Plan de Tesis/partes/*.tex`) y el *Protocolo metodológico de limpieza, EDA y corpus* (`Protocolo_EDA_Quechua_Sureno_PlanTesis.pdf`, 19-11-2026), cuyas reglas se citan como «protocolo §n».

**Punto de salida:** un **banco pendiente de revisión**, no un corpus para entrenar. Si no hay pares validados, la conclusión correcta es «preetapa técnica completa; corpus final pendiente».

### Estructura de cada sección
Cada sección sigue diez puntos: **1** objetivo · **2** datos de entrada · **3** muestra inicial · **4** procedimiento · **5** resultado (tabla) · **6** visualización · **7** interpretación (calculada) · **8** relación con la tesis · **9** limitaciones · **10** salida.

### Contenido
| Sección | Fase de la solicitud | Paso del *Protocolo EDA* de la clase |
|---|---|---|
| 0. Configuración | 2 (rutas) | — |
| 1. Auditoría del trabajo previo | 1 | — |
| 2. Verificación de entorno y recursos | 2 | — |
| 3. Inventario y captura por fuente | 3 | 0. Primer vistazo |
| 4. Limpieza controlada | 4 | 1. Limpieza |
| 5. EDA A–G (G: diagnóstico del tokenizador) | 5 | 2, 3 y 4 |
| 6. Banco de candidatos, inventario procesado y plantilla de revisión | 7 | — |
| 7. Verificaciones automáticas | 8 | — |
| 8. Correspondencia con el plan y conclusiones | — | — |
""")

md(r"""
## Relación con los antecedentes

Esta tabla relaciona observaciones de estudios previos con las revisiones que hace este cuaderno. Es una relación entre ambos, no implica que las reglas se hayan derivado de esos estudios ni que sus resultados se repitan aquí.

| Antecedente | Qué observa o hace | Revisión relacionada en este cuaderno | Alcance |
|---|---|---|---|
| Köksal et al. (2025), MURI | Encontraron encabezados, pies y metadatos ajenos en algunas respuestas | Alerta de restos web o marcado (B9) | Alerta; no excluye |
| Köksal et al. (2025), MURI | El quechua no consta entre las 13 lenguas evaluadas por hablantes | Todos los candidatos quedan pendientes de revisión | Falta la revisión humana |
| García Gilabert et al. (2024) | Quitaron duplicados y casi duplicados antes de entrenar | Revisión de duplicados (exactos y casi duplicados) y solapamiento entre fuentes | Los casi duplicados solo se marcan |
| Kumar y Dušek (2026) | La tokenización influyó en la adaptación a lenguas de pocos recursos | Comparación de los tokenizadores de los modelos candidatos | No se evalúa el efecto en un modelo |
| Stackhouse y Debenedetto (2026) | Observaron caídas de validación a prueba | Grupos semánticos y aviso de posible fuga entre particiones | Fuga sin confirmar |

Las decisiones de entrenamiento (rango, dropout y módulos de LoRA) no corresponden a esta etapa: se tratan en el plan de tesis.
""")

# =============================================================================  0. CONFIGURACIÓN
md("## 0. Configuración: rutas, funciones y tokenizadores")
code(r"""
import json, re, os, sys, hashlib, unicodedata, warnings, importlib, platform, subprocess
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from scipy import stats
from datasketch import MinHash, MinHashLSH
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer
import jinja2
from IPython.display import display, Markdown
warnings.filterwarnings("ignore")

SEMILLA = 20261117

def encontrar_raiz():
    # 1) variable de entorno PROYECTO_RAIZ; 2) buscar hacia arriba una carpeta que contenga datasets/descargados
    if os.environ.get("PROYECTO_RAIZ"):
        return Path(os.environ["PROYECTO_RAIZ"]).resolve()
    aqui = Path.cwd().resolve()
    for c in [aqui, *aqui.parents]:
        if (c / "datasets" / "descargados").is_dir():
            return c
    raise FileNotFoundError("No se encontró datasets/descargados. Defina la variable PROYECTO_RAIZ.")

RAIZ = encontrar_raiz()
DS = RAIZ / "datasets"
RUTAS = {"descargados": DS / "descargados", "reportes": DS / "reportes", "procesados": DS / "procesados",
         "banco": DS / "banco_candidatos", "validado": DS / "validado", "particiones": DS / "particiones",
         "figuras": DS / "eda" / "figuras", "tablas": DS / "eda" / "tablas"}
for k in ["procesados", "banco", "validado", "particiones", "figuras", "tablas"]:
    RUTAS[k].mkdir(parents=True, exist_ok=True)
D = RUTAS["descargados"]

sns.set_theme(style="whitegrid", context="notebook", font_scale=1.0)
pd.set_option("display.max_colwidth", 100); pd.set_option("display.max_columns", 30)

def rel(p): return str(Path(p).resolve().relative_to(RAIZ)).replace("\\", "/")
def num(x, d=0):
    s = f"{x:,.{d}f}"; return s.replace(",", "X").replace(".", ",").replace("X", " ")
def pct(a, b): return 100 * a / b if b else 0.0
def md_(t): display(Markdown(t))
def guardar(nombre):
    ruta = RUTAS["figuras"] / f"{nombre}.png"
    plt.tight_layout(); plt.savefig(ruta, dpi=130, bbox_inches="tight"); plt.show()
    print("Figura guardada:", rel(ruta))
def tabla(df, nombre, index=True):
    ruta = RUTAS["tablas"] / f"{nombre}.csv"; df.to_csv(ruta, index=index, encoding="utf-8")
    print("Tabla guardada:", rel(ruta)); return df
def entrada(nombre, df):
    md_(f"**2. Datos de entrada:** {nombre}: {num(len(df))} filas × {df.shape[1]} columnas ({', '.join(map(str, df.columns[:12]))}{'…' if df.shape[1] > 12 else ''}).")

print("Raíz del proyecto:", RAIZ)
for k, v in RUTAS.items(): print(f"  {k:12s} -> {rel(v)}")
""")
code(r"""
# ---------- Reglas de texto (todas heurísticas, documentadas) ----------
CONTROL = re.compile(r"[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u200b-\u200f\u2028\u2029\ufeff]")   # control C0/C1, ancho cero, BOM
APOS = re.compile(r"[’‘´`ʼʻ]")
NUM_INI = re.compile(r"^\s*\d{1,3}\s*(?:\.\s*-|\.-|\)|:)\s+")      # numeración editorial inequívoca al inicio: "10.-", "3)", "2:"
NUM_FIN = re.compile(r"\s+\d{1,3}\s*\.?\s*$")                         # SOLO alerta B12: puede ser parte legítima de la pregunta
PIE_WIKI = re.compile(r"\n\s*(?:Pukyukuna|Pukyu|Hawa t'inkikuna|Hawa t'inki|Kaypipas qhaway|Kaypas qhaway|"
                      r"Qillqakuna|Willakuna|Ima tukusqakuna)\b")              # SOLO alerta B9: no se recorta texto
CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
TELEFONO = re.compile(r"(?<!\d)(?:\+?51\s?)?9\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)")     # móvil peruano: 9XX XXX XXX
WEB = re.compile(r"https?://|www\.|<ref|\[\[|\]\]")
MOJIBAKE = re.compile(r"Ã[\x80-\xbf±©¡³º]|Â[\xa0-\xbf]|�")
CONS_ESP = re.compile(r"(?:chh|ph|th|kh|qh|ch'|p'|t'|k'|q')")
PROG_CHKA = re.compile(r"\w+chka\w*")
PROG_SHA = re.compile(r"\w+sha(?:n|nki|ni|nchik|nku|yku|nkichik)\b")
ES = set("de la el los las y en que por para con del una un es se al como su sus lo más mas pero este esta son fue ha hay muy sobre entre también desde".split())
EN = set("the of and is to in what which are was were describe list how who where this that with for from by an".split())
PAL = re.compile(r"[a-záéíóúüñ']+", re.I)
NO_QU = set("bdefgjovxzáéíóúü")

def palabras(t): return PAL.findall(str(t).lower())

PASOS_A = [  # A. Correcciones técnicas seguras (no cambian palabras quechuas)
    ("A1 Unicode NFC", lambda t: unicodedata.normalize("NFC", t)),
    ("A2 apóstrofo tipográfico a '", lambda t: APOS.sub("'", t)),
    ("A3 caracteres de control", lambda t: CONTROL.sub(" ", t)),
    ("A4 espacios repetidos", lambda t: "\n".join(re.sub(r"[ \t\u00a0]+", " ", l).strip() for l in t.split("\n")).strip()),
]
VERSION_REGLAS = "2026-11-19.1"   # cambia si se modifica cualquier regex o paso de normalización
FECHA_EJECUCION = pd.Timestamp.now(tz="America/Lima").isoformat(timespec="seconds")
COLS_LOG = ["id", "campo", "regla_id", "version_regla", "texto_antes", "texto_despues", "motivo", "fecha", "automatico", "revisor_id", "decision"]
def aplicar_pasos(texto, pasos, uid, campo, log):
    # Registro completo (antes/después sin recortar) para que cada cambio sea reversible
    t = "" if texto is None else str(texto)
    for regla, f in pasos:
        nuevo = f(t)
        if nuevo != t: log.append((uid, campo, regla.split(" ")[0], VERSION_REGLAS, t, nuevo, regla, FECHA_EJECUCION, True, "", "aplicado"))
        t = nuevo
    return t

def normalizar_seguro(t):
    for _, f in PASOS_A: t = f(t)
    return t
# QA-02: los pasos seguros son idempotentes (aplicarlos dos veces no vuelve a cambiar el texto)
for _t in ["  Huk ’wasi’   ​\n\n  kan   ", "Qhichwa simi\x07 ", "wawa"]:
    assert normalizar_seguro(normalizar_seguro(_t)) == normalizar_seguro(_t), f"normalización no idempotente: {_t!r}"

def clave(t):
    t = unicodedata.normalize("NFC", str(t)).lower(); t = APOS.sub("'", t)
    t = re.sub(r"[^\w']+", " ", t); return re.sub(r"\s+", " ", t).strip()

def idioma_dudoso(t, umbral=0.15):
    # Devuelve una justificación si la proporción de palabras funcionales del español o del inglés es alta
    p = palabras(t)
    if len(p) < 3: return ""
    es = [w for w in p if w in ES]; en = [w for w in p if w in EN]
    if len(es) >= 2 and len(es) / len(p) >= umbral: return f"{len(es)}/{len(p)} palabras funcionales del español ({', '.join(sorted(set(es))[:4])})"
    if len(en) >= 2 and len(en) / len(p) >= umbral: return f"{len(en)}/{len(p)} palabras funcionales del inglés ({', '.join(sorted(set(en))[:4])})"
    return ""

def pct_no_quechua(t):
    letras = [c for c in str(t).lower().replace("ch", "") if c.isalpha()]
    return 100 * sum(c in NO_QU or c == "c" for c in letras) / len(letras) if letras else 0.0

def variedad_rasgos(t):
    # Indicio ortográfico, NO etiqueta: collao usa aspiradas/glotalizadas y -sha-; chanka, -chka- sin aspiradas
    t = str(t).lower(); col = bool(CONS_ESP.search(t)) or bool(PROG_SHA.search(t)); cha = bool(PROG_CHKA.search(t))
    return "indicios collao" if col and not cha else "indicios chanka" if cha and not col else "indicios mixtos" if col else "sin indicios"

def huella(t, k=5):
    m = MinHash(num_perm=128, seed=SEMILLA)
    for i in range(max(1, len(t) - k + 1)): m.update(t[i:i + k].encode("utf8"))
    return m

def efecto(r):
    a = abs(r); return "trivial" if a < .1 else "débil" if a < .3 else "moderada" if a < .5 else "fuerte"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
print("Funciones listas.")
""")
code(r"""
# ---------- Tokenizadores de los dos candidatos (solo archivos del tokenizador; NO se descargan pesos) ----------
TOK = {"Qwen2.5": ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775"),
       "Qwen3":   ("Qwen/Qwen3-0.6B", "c1899de289a04d12100db370d81485cdf75e47ca")}
tok, plantilla, info_tok = {}, {}, []
for k, (m, r) in TOK.items():
    def bajar(f):
        try: return hf_hub_download(m, f, revision=r, local_files_only=True), "caché local"
        except Exception: return hf_hub_download(m, f, revision=r), "descargado ahora (solo tokenizador)"
    pj, origen = bajar("tokenizer.json"); pc, _ = bajar("tokenizer_config.json")
    tok[k] = Tokenizer.from_file(pj)
    cfg = json.load(open(pc, encoding="utf8"))
    plantilla[k] = jinja2.Environment(trim_blocks=True, lstrip_blocks=True).from_string(cfg["chat_template"])
    info_tok.append({"candidato": m, "revisión": r[:7], "tamaño del vocabulario": tok[k].get_vocab_size(), "origen": origen})

def n_tokens(k, textos): return [len(e.ids) for e in tok[k].encode_batch([str(t) for t in textos], add_special_tokens=False)]
# Instrucción de sistema EXPLÍCITA e IDÉNTICA para ambos candidatos (protocolo §11.2). Así ninguna plantilla inserta
# su mensaje por defecto (Qwen2.5 agrega «You are Qwen…» si falta). PROVISIONAL: el texto definitivo se fija en el piloto.
INSTRUCCION_SISTEMA = ("Responde en quechua sureño, en la variedad {variedad}, con una o dos oraciones breves y pertinentes "
                       "a la pregunta. No inventes datos personales.")
def tokens_chat(k, preguntas, respuestas, variedad="indicada"):
    # Conversación completa con la plantilla oficial; en Qwen3, modo de razonamiento desactivado
    sistema = INSTRUCCION_SISTEMA.format(variedad=variedad)
    textos = [plantilla[k].render(messages=[{"role": "system", "content": sistema}, {"role": "user", "content": q},
                                            {"role": "assistant", "content": a}],
                                  add_generation_prompt=False, enable_thinking=False) for q, a in zip(preguntas, respuestas)]
    return n_tokens(k, textos)
TOKENIZACION_CONFIG = {k: {"modelo": m, "revision": r, "enable_thinking": False, "instruccion_sistema": INSTRUCCION_SISTEMA} for k, (m, r) in TOK.items()}
(RUTAS["reportes"] / "tokenizacion_config.json").write_text(json.dumps(TOKENIZACION_CONFIG, ensure_ascii=False, indent=2), encoding="utf-8")
pd.DataFrame(info_tok)
""")

# =============================================================================  1. AUDITORÍA
seccion("## 1. Auditoría del trabajo previo",
        "Revisar la versión anterior de este notebook contra el plan y decidir qué se conserva y qué se corrige.",
        "Asegura que la preetapa cumple las secciones del plan sobre auditoría de fuentes, construcción del corpus, prevención de contaminación y tokenización.",
        "La matriz describe decisiones de método; no es un resultado experimental.",
        "`datasets/eda/tablas/01_matriz_auditoria.csv`")
code(r"""
M = [  # requisito, sección del plan, dónde (versión anterior), datos, proceso, resultado observado, estado, acción
 ("Auditar procedencia, licencia y variedad de las fuentes", "Recursos lingüísticos; Procedimiento, paso 1", "Sección 1 (tabla fija)", "8 fuentes", "Tabla escrita a mano", "Licencias verificadas en fichas HF/GitHub", "incompleto", "Se mantiene y se amplía con URL, versión, formato, estado de descarga y restricciones (sección 3)"),
 ("No tratar pares de traducción como respuestas", "Recursos lingüísticos (nota de tabla)", "Sección 1", "Todas", "Papel principal/apoyo", "Solo MURI-IT como pregunta-respuesta", "correcto", "Se conserva; se separan además recursos normativos y descartados (sección 6)"),
 ("Normalización técnica sin alterar la lengua", "Gestión de datos; Manual MINEDU", "Sección 4.1 a)", "MURI-IT", "NFC, apóstrofo, control, espacios", "Correcto, pero sin registro por campo", "incompleto", "Se registra cada cambio (id, campo, regla, antes, después)"),
 ("Cortar la respuesta al primer párrafo", "Respuestas breves", "Sección 4.1 a)", "MURI-IT", "Reemplazaba la respuesta", "Se perdía información", "incorrecto", "Se conserva la respuesta completa; el primer párrafo pasa a ser una PROPUESTA aparte"),
 ("Excluir por año ausente en la respuesta", "Construcción del corpus", "Sección 4.1 b)", "MURI-IT", "Exclusión definitiva", "Indicio convertido en criterio", "incorrecto", "Se convierte en alerta B2 con justificación individual"),
 ("Excluir respuestas repetidas y plantillas", "Prevención de contaminación", "Sección 4.1 c)", "MURI-IT", "Exclusión definitiva", "Se perdían pares válidos y su agrupación", "incorrecto", "Alertas B3 y B4, y grupo semántico provisional"),
 ("Excluir respuestas cortas por caracteres", "Construcción del corpus", "Sección 4.1 d)", "MURI-IT", "< 20 letras", "Criterio arbitrario", "incorrecto", "Alerta B6 por número de palabras; sin exclusión"),
 ("Detectar español con una lista corta de palabras", "Alcances (respuestas monolingües)", "Sección 4.1 b)", "Todas", "Lista de 30 palabras funcionales", "Heurística útil pero limitada", "incompleto", "Alerta B1 con detalle (qué palabras y qué proporción); no excluye"),
 ("Clasificar la variedad por rasgos ortográficos", "Alcances lingüísticos", "Secciones 6.1b y 6.2", "MURI-IT y apoyo", "Aspiradas/glotalizadas, -chka-, -sha-", "La conclusión 'MURI-IT es collao' excedía la evidencia", "incorrecto", "Se reporta como 'indicio'; la variedad queda pendiente de hablantes"),
 ("Deduplicación entre fuentes", "Prevención de contaminación", "Sección 5", "Todas", "Se conservaba una sola fuente", "Se perdía la procedencia", "incorrecto", "Se conserva la lista completa de fuentes e ids de cada texto repetido"),
 ("Exportación de datos procesados", "Gestión de datos (registro de transformaciones y versiones)", "Sección 5 (guardado)", "Todas", "Archivos separados sin manifiesto", "Las fuentes auxiliares quedaban sin procedencia completa ni justificación", "incompleto", "Banco de candidatos, datos vigentes de todas las fuentes y manifiesto de salidas con sha256 (sección 6)"),
 ("Deduplicación semántica y revisión manual", "Prevención de contaminación", "—", "—", "—", "No hecha", "pendiente", "Se proponen grupos provisionales y pares dudosos para revisión (sección 5E)"),
 ("Evaluación preliminar de tokenización", "Evaluación preliminar de tokenización", "Sección 6.4", "Fuentes con variedad declarada", "Tokens por palabra; fragmentación", "Comparaba corpus de distinto género; afirmaba cortes 'no morfológicos'", "incorrecto", "Comparación controlada (mismo género MINEDU) y sin afirmar segmentación morfológica"),
 ("Longitud máxima 256 y 64 tokens nuevos", "Parámetros; Condiciones de generación", "Sección 4.1 d)", "MURI-IT", "Conteo de tokens", "Confundía tokens de referencia con tokens generados", "incompleto", "Se separan: tokens de la respuesta de referencia, sobrecarga de la plantilla y secuencia completa"),
 ("Datos personales", "Gestión de licencias", "Sección 3.4", "Todas", "Correos, teléfonos y web", "Teléfonos con falsos positivos (poblaciones)", "incompleto", "Patrón de móvil más estricto y alerta para revisión humana"),
 ("Cifras en las interpretaciones", "Reproducibilidad", "Todas", "—", "Escritas a mano", "Se desactualizaban", "no reproducible", "Todas las interpretaciones se calculan al ejecutar"),
 ("Rutas", "Reproducibilidad", "Celda inicial", "—", "Relativas a datasets/eda", "Fallaba desde la raíz", "no reproducible", "Rutas configurables (PROYECTO_RAIZ o búsqueda automática)"),
 ("Pearson y Spearman", "Análisis exploratorio; Protocolo §14", "Sección 5G", "MURI-IT", "Matrices, cajas y p-valores", "Relaciones mecánicas entre longitudes y tokens; sin variable objetivo", "incorrecto", "Se retiran del núcleo; queda un único diagnóstico de fragmentación del tokenizador"),
 ("Variable objetivo del protocolo EDA", "Protocolo EDA (clase); Protocolo §1", "Sección 5G", "MURI-IT", "'Sin alertas' frente a 'con alertas'", "Etiqueta construida con las mismas reglas que se comparaban", "incorrecto", "Se retira: la preetapa no tiene variable objetivo; la del plan es la aceptabilidad A/B evaluada por hablantes"),
 ("Recorte de pies de página y números finales", "Protocolo §4.2", "Sección 4 (A5, A6)", "MURI-IT", "Recorte automático con re.DOTALL y número final", "Podía borrar contenido legítimo", "incorrecto", "Solo alertas B9 y B12; se guarda el segmento sospechoso; la numeración inicial inequívoca se mantiene"),
 ("Puertas de calidad", "Protocolo §17", "Secciones 2 y 7", "Todas", "Advertencias impresas", "La ejecución seguía con hashes rotos o tests fallidos", "incorrecto", "QA-01, QA-02 y QA-11 detienen la ejecución; se registran commit, semilla y versión de reglas"),
 ("Mapas de calor y embudo", "Protocolo §12-13", "Sección 5A-5C", "Todas", "Escalas mezcladas, saturación al 50 % y embudo hipotético", "Denominadores incompatibles; alertas presentadas como exclusiones", "incorrecto", "Denominadores separados, escala 0-100 %, flujo real de registros y alertas aparte"),
 ("Grupos semánticos", "Protocolo §6", "Sección 5E", "MURI-IT", "Unión por respuesta idéntica", "Respuestas triviales unían preguntas distintas", "incompleto", "Enlaces candidatos con las preguntas (equivalencias_candidatas.csv); posible fuga hasta confirmar"),
 ("Corpus de 680 pares validado por hablantes", "Objetivo específico 1; Tabla de tamaño", "—", "—", "—", "No existe", "pendiente", "Banco de candidatos y plantilla de revisión (sección 6); sin aprobaciones ficticias"),
]
matriz = pd.DataFrame(M, columns=["requisito", "sección del plan", "dónde estaba", "datos", "proceso", "resultado observado", "estado", "acción correctiva"])
tabla(matriz, "01_matriz_auditoria", index=False)
display(matriz)
conteo = matriz["estado"].value_counts()
md_("**7. Interpretación:** de " + str(len(matriz)) + " requisitos revisados: " + ", ".join(f"**{v}** {k}" for k, v in conteo.items()) +
    f". Requieren corrección {int(matriz['estado'].isin(['incorrecto', 'incompleto', 'no reproducible']).sum())} requisitos; "
    "la acción aplicada a cada uno está en la columna *acción correctiva*.")
""")

# =============================================================================  2. VERIFICACIÓN
seccion("## 2. Verificación de entorno, datos y rutas",
        "Comprobar que existen los archivos originales, los reportes, los tokenizadores y las librerías, y que los originales no cambiaron.",
        "Garantiza la reproducibilidad que exige el plan (registro de versiones y fuentes).",
        "Solo se verifican los archivos de la versión conservada; los eliminados se documentan en `reportes/archivos_eliminados.csv`.",
        "`datasets/eda/tablas/02_*.csv` y `datasets/eda/requirements-eda.txt`")
code(r"""
libs = ["pandas", "numpy", "scipy", "matplotlib", "seaborn", "datasketch", "tokenizers", "huggingface_hub", "jinja2", "pyarrow", "nbformat", "nbconvert"]
versiones = [{"componente": "Python", "versión": platform.python_version()}] + \
            [{"componente": l, "versión": getattr(importlib.import_module(l), "__version__", "?")} for l in libs]
versiones = pd.DataFrame(versiones)
(DS / "eda" / "requirements-eda.txt").write_text("".join(f"{r.componente}=={r.versión}\n" for r in versiones.itertuples() if r.componente != "Python"), encoding="utf-8")
tabla(versiones, "02_versiones", index=False); display(versiones)
def git(*a):
    try: return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: return "no disponible"
nb_path = DS / "eda" / "Limpieza_Exploracion_MURI_IT.ipynb"
EJECUCION = {"fecha": FECHA_EJECUCION, "commit": git("rev-parse", "HEAD") or "no disponible",
             "cambios_sin_confirmar": bool(git("status", "--porcelain", "--", "datasets")), "semilla": SEMILLA,
             "version_reglas": VERSION_REGLAS, "python": platform.python_version(), "plataforma": platform.platform(),
             "sha256_constructor": sha256(DS / "eda" / "construir_notebook.py"),
             "sha256_notebook_al_iniciar": sha256(nb_path) if nb_path.exists() else None}
(RUTAS["reportes"] / "ejecucion_eda.json").write_text(json.dumps(EJECUCION, ensure_ascii=False, indent=2), encoding="utf-8")
display(pd.Series(EJECUCION, name="valor").to_frame())
""")
code(r"""
manifiesto = json.load(open(RUTAS["reportes"] / "auditoria_eda.json", encoding="utf8"))["archivos"]
filas = []
for relpath, (nbytes, sha) in sorted(manifiesto.items()):
    p = D / relpath; existe = p.exists(); obs = sha256(p) if existe else ""
    filas.append({"archivo": relpath, "existe": existe, "bytes": p.stat().st_size if existe else None,
                  "sha256 esperado": sha[:12] + "…", "sha256 observado": (obs[:12] + "…") if obs else "—",
                  "sha256 coincide": existe and obs == sha, "verificado_en": FECHA_EJECUCION})
verif = pd.DataFrame(filas)
# Puerta QA-01 / G1 visible (manual §20.0): n archivos, n existentes, n coincidentes y PASS/FAIL
puerta_g1 = pd.DataFrame([{"n_archivos": len(verif), "n_existen": int(verif["existe"].sum()), "n_sha256_coincide": int(verif["sha256 coincide"].sum()),
                           "resultado": "PASS" if (verif["existe"].all() and verif["sha256 coincide"].all() and len(verif) > 0) else "FAIL"}])
tabla(puerta_g1, "02_puerta_originales", index=False); display(puerta_g1)
display(verif.head(10))
otros = pd.DataFrame([{"archivo": rel(RUTAS["reportes"] / f), "existe": (RUTAS["reportes"] / f).exists()} for f in
                      ["auditoria_eda.json", "solapamiento_fuentes.csv", "archivos_eliminados.csv"]])
tabla(verif, "02_verificacion_originales", index=False)
display(verif.groupby(["existe", "sha256 coincide"]).size().rename("archivos").to_frame()); display(otros)
estructura = pd.DataFrame([{"carpeta": rel(v), "existe": v.exists(), "archivos": sum(1 for _ in v.rglob("*") if _.is_file()) if v.exists() else 0} for v in RUTAS.values()])
display(estructura)
ok = len(verif) > 0 and verif["existe"].all() and verif["sha256 coincide"].all() and otros["existe"].all()
md_(f"**7. Interpretación:** {verif['existe'].sum()} de {len(verif)} archivos originales existen y "
    f"{verif['sha256 coincide'].sum()} coinciden con su sha256 registrado. " +
    ("**Los originales están íntegros.**" if ok else "**Hay archivos faltantes o modificados.**"))
# QA-01: puerta de calidad. Si un original falta o cambió, el notebook se DETIENE (no basta con una advertencia).
if not ok:
    raise RuntimeError("QA-01 falló: originales faltantes/modificados o reportes ausentes. Restaurar el origen antes de continuar: "
                       + ", ".join(verif.loc[~(verif["existe"] & verif["sha256 coincide"]), "archivo"].head(5)))
""")

# =============================================================================  3. INVENTARIO Y CAPTURA
seccion("## 3. Inventario y captura por fuente",
        "Mostrar cada fuente tal como es, antes de transformarla: procedencia, licencia, dimensiones, tipos, ejemplos reales, nulos, duplicados y estadísticas.",
        "Es el paso 1 del procedimiento del plan (auditar fuentes) y el paso 0 del Protocolo EDA (primer vistazo).",
        "Las licencias son las declaradas por cada repositorio; no constituyen una revisión jurídica. Los derechos de cada texto de origen de Llamacha no están documentados.",
        "`datasets/banco_candidatos/recursos.csv` y `datasets/eda/tablas/03_*.csv`")
code(r"""
REGISTRO = pd.DataFrame([
 # id, nombre, url, versión, licencia, restricciones, formato, categoría, estado
 ("muri", "MURI-IT (config. que)", "https://huggingface.co/datasets/akoksal/muri-it-language-split", "4987fc8", "Apache-2.0", "Preguntas generadas automáticamente; sin validación de hablantes", "JSONL (desde Parquet)", "qa_candidato", "descargado"),
 ("llamacha", "Llamacha monolingual-quechua-iic", "https://huggingface.co/datasets/Llamacha/monolingual-quechua-iic", "db42e5b", "Apache-2.0", "Derechos de los textos de origen sin documentar", "TXT (23 archivos)", "auxiliar", "descargado"),
 ("anlp_dev", "AmericasNLP 2025: dev", "https://github.com/AmericasNLP/americasnlp2025", "6adf0e4", "No declarada", "Traducción de XNLI; solo control de contaminación", "TXT paralelo", "auxiliar", "descargado"),
 ("anlp_dict", "AmericasNLP 2025: diccionario (MINEDU + misc)", "https://github.com/AmericasNLP/americasnlp2025", "6adf0e4", "No declarada", "Léxico de apoyo", "TXT paralelo", "auxiliar", "descargado"),
 ("anlp_extra", "AmericasNLP 2025: extra.tsv", "https://github.com/AmericasNLP/americasnlp2025", "6adf0e4", "No declarada", "Incluye FLORES (no usar para evaluar) y quechua boliviano", "TSV", "auxiliar", "descargado"),
 ("nli", "AmericasNLI (quy)", "https://huggingface.co/datasets/nala-cub/americas_nli", "1f3f4fa", "CC BY-SA 4.0", "Traducción de XNLI", "Parquet", "auxiliar", "descargado"),
 ("rosettia", "RosettIA chanka", "https://huggingface.co/datasets/somosnlp-hackathon-2026/rosettia-chanka-data", "f8f40b8", "CC BY 4.0", "Dominio jurídico (excluido como dominio del plan)", "Parquet", "auxiliar", "descargado"),
 ("minedu_manual", "Manual de escritura quechua sureño (MINEDU, 2021)", "https://repositorio.minedu.gob.pe/handle/20.500.12799/7190", "—", "Ver repositorio", "Documento normativo, no es un dataset", "PDF", "normativo", "no descargado (referencia)"),
 ("jw300", "JW300 (vía AmericasNLP)", "https://opus.nlpl.eu/JW300.php", "—", "No declarada", "Religioso; ya no se distribuye en OPUS", "TXT paralelo", "descartado", "descargado y eliminado"),
 ("synthetic", "AmericasNLP synthetic.tsv", "https://github.com/AmericasNLP/americasnlp2025", "6adf0e4", "No declarada", "Retrotraducción automática", "TSV", "descartado", "descargado y eliminado"),
 ("gmezan", "gmezan/quechua-spanish-parallel", "https://huggingface.co/datasets/gmezan/quechua-spanish-parallel", "ab39e91", "No declarada", "100 % copia de JW300", "Parquet", "descartado", "descargado y eliminado"),
 ("iwslt", "IWSLT 2025 Quechua", "https://github.com/Llamacha/IWSLT2025_Quechua_data", "c55cd76", "CC BY-NC-ND 3.0", "Prohíbe obras derivadas", "TXT/WAV", "descartado", "descargado y eliminado"),
 ("flores", "FLORES+ quy_Latn", "https://huggingface.co/datasets/openlanguagedata/flores_plus", "—", "CC BY-SA 4.0", "Acceso restringido; prohíbe redistribuir", "JSONL", "no_disponible", "no descargado (acceso restringido)"),
 ("alpaca", "alpaca_quechua_taco", "https://huggingface.co/datasets/saillab/alpaca_quechua_taco", "0a99176", "No declarada", "Traducción automática de Alpaca", "Parquet", "descartado", "no descargado (sin licencia)"),
 ("orcotoma", "Corpus collao–español (Orcotoma et al., 2025)", "https://aclanthology.org/2025.globalnlp-1.1/", "—", "No declarada", "Sin enlace a los datos", "—", "no_disponible", "no disponible (solicitar a autores)"),
], columns=["id", "nombre", "url", "versión", "licencia", "restricciones", "formato", "categoría", "estado"])
# Protocolo 3.1-3.2: la licencia del DATASET no equivale a los derechos de los TEXTOS que contiene.
DERECHOS = {  # id: (derechos de los textos de origen, estado de permiso, tipo de unidad, variedad declarada por la fuente)
 "muri": ("Respuestas tomadas de textos web (p. ej., Wikipedia) con sus propias licencias; preguntas generadas", "pendiente", "par pregunta-respuesta", "ND (código 'que')"),
 "llamacha": ("No documentados por archivo de origen (web, escolar, religioso, comunitario)", "pendiente", "texto monolingüe", "por archivo (solo lecturas MINEDU declaran chanka/collao)"),
 "anlp_dev": ("Traducción de XNLI; licencia no declarada en el repositorio", "pendiente", "par de traducción", "chanka (quy)"),
 "anlp_dict": ("Mezcla de diccionario MINEDU y otros; no declarados por componente", "pendiente", "entrada léxica", "ND"),
 "anlp_extra": ("Componentes mixtos (incluye FLORES y quechua boliviano)", "pendiente", "par de traducción", "mixta"),
 "nli": ("Traducción humana de XNLI bajo CC BY-SA 4.0 (obliga a compartir igual)", "confirmado con condiciones", "par de traducción", "chanka (quy)"),
 "rosettia": ("Manual de administración de justicia (2014); dominio público según la ficha, sin verificar", "confirmado con condiciones", "par de traducción", "chanka"),
 "minedu_manual": ("Documento institucional", "normativo", "documento", "quechua sureño"),
}
REGISTRO[["derechos_textos_origen", "permiso", "tipo_unidad", "variedad_declarada_fuente"]] = [
    DERECHOS.get(i, ("—", "no_utilizable", "—", "—")) for i in REGISTRO["id"]]
REGISTRO.loc[REGISTRO["categoría"].isin(["descartado", "no_disponible"]), "permiso"] = "no_utilizable"
assert REGISTRO.loc[REGISTRO["estado"] == "descargado", "permiso"].ne("no_utilizable").all(), "fuente descargada sin estado de permiso"
REGISTRO.to_csv(RUTAS["banco"] / "recursos.csv", index=False, encoding="utf-8")
print("Registro guardado:", rel(RUTAS["banco"] / "recursos.csv"))
display(REGISTRO.drop(columns="url"))
""")
code(r"""
def leer(p): return [l.rstrip("\n") for l in open(p, encoding="utf8")]
Q = D / "americasnlp2025" / "ST1_MachineTranslation" / "data" / "quechua-spanish"
crudos = {}
muri = pd.read_json(D / "muri_it_quechua.jsonl", lines=True, dtype=False)
muri.insert(0, "id_origen", [f"muri_it_quechua.jsonl:L{i + 1}" for i in range(len(muri))]); crudos["MURI-IT"] = muri
ll = [(p.name, f"{p.name}:L{i}", l) for p in sorted((D / "llamacha_por_fuente").glob("*.txt")) for i, l in enumerate(leer(p), 1)]
crudos["Llamacha"] = pd.DataFrame(ll, columns=["archivo", "id_origen", "texto"])
for nombre, base in [("AmericasNLP dev", "dev"), ("AmericasNLP diccionario", "dict")]:
    qq, ee = leer(Q / f"{base}.quy"), leer(Q / f"{base}.es")
    crudos[nombre] = pd.DataFrame({"id_origen": [f"{base}.quy:L{i}" for i in range(1, len(qq) + 1)], "quechua": qq, "español": ee})
ex = [l.split("\t") for l in leer(Q / "extra.tsv")]
crudos["AmericasNLP extra"] = pd.DataFrame([(f"extra.tsv:L{i}", f[0].strip(), f[1] if len(f) > 1 else None, f[2] if len(f) > 2 else None)
                                            for i, f in enumerate(ex, 1)], columns=["id_origen", "origen", "español", "quechua"])
nli = []
for sp in ["validation", "test"]:
    d = pd.read_parquet(D / "americas_nli_quy" / "quy" / f"{sp}-00000-of-00001.parquet"); d.insert(0, "id_origen", [f"{sp}:{i}" for i in range(len(d))]); nli.append(d)
crudos["AmericasNLI"] = pd.concat(nli, ignore_index=True)
ros = pd.read_parquet(D / "rosettia_chanka" / "clean_chanka" / "manual_quechua_chanka_parallel_reviewed.parquet")
ros.insert(0, "id_origen", [f"row_id:{x}" for x in ros["row_id"]]); crudos["RosettIA"] = ros
COLS = {"MURI-IT": ["input", "output"], "Llamacha": ["texto"], "AmericasNLP dev": ["quechua"], "AmericasNLP diccionario": ["quechua"],
        "AmericasNLP extra": ["quechua"], "AmericasNLI": ["premise", "hypothesis"], "RosettIA": ["chanka_quechua"]}
REGID = {"MURI-IT": "muri", "Llamacha": "llamacha", "AmericasNLP dev": "anlp_dev", "AmericasNLP diccionario": "anlp_dict",
         "AmericasNLP extra": "anlp_extra", "AmericasNLI": "nli", "RosettIA": "rosettia"}
pd.DataFrame({k: {"filas": len(v), "columnas": v.shape[1]} for k, v in crudos.items()}).T
""")
code(r"""
RESUMEN_CAPTURA = []
def ficha_fuente(nombre):
    df, reg = crudos[nombre], REGISTRO.set_index("id").loc[REGID[nombre]]
    md_(f"**Fuente:** {reg['nombre']} · **URL:** {reg['url']} · **Versión:** `{reg['versión']}` · **Licencia:** {reg['licencia']} · "
        f"**Restricciones:** {reg['restricciones']} · **Formato:** {reg['formato']}")
    entrada(nombre, df)
    print("Tipos de variables:"); display(pd.DataFrame({"tipo": df.dtypes.astype(str), "no nulos": df.notna().sum(), "valores distintos": df.astype(str).nunique()}))
    print("3. Muestra inicial: primeras 5 filas"); display(df.head(5))
    print(f"Muestra aleatoria reproducible (5 filas, semilla {SEMILLA})"); display(df.sample(5, random_state=SEMILLA))
    nv = pd.DataFrame({"nulos": df.isna().sum(), "vacíos": df.apply(lambda s: int(s.astype(str).str.strip().eq("").sum()) if s.dtype == object else 0)})
    print("Nulos y vacíos por columna:"); display(nv[nv.sum(axis=1) > 0] if nv.values.sum() else pd.DataFrame({"resultado": ["sin nulos ni vacíos"]}))
    desc, probs, dup = [], [], {}
    for c in COLS[nombre]:
        s = df[c].fillna("").astype(str)
        dup[c] = int(s[s.str.strip() != ""].map(clave).duplicated().sum())
        desc.append(pd.DataFrame({"caracteres": s.str.len(), "palabras": s.map(lambda t: len(palabras(t)))}).describe().T.assign(columna=c))
        for motivo, m in [("vacío", s.str.strip().eq("")), ("caracteres de control", s.str.contains(CONTROL)),
                          ("codificación dañada", s.str.contains(MOJIBAKE)), ("posible español/inglés", s.map(lambda t: bool(idioma_dudoso(t)))),
                          ("restos web o marcado", s.str.contains(WEB))]:
            for i in s[m].index[:2]:
                probs.append({"columna": c, "motivo": motivo, "id_origen": df.at[i, "id_origen"], "texto (inicio)": s[i][:140]})
    print("Estadísticas descriptivas de los campos de texto:"); display(pd.concat(desc).set_index("columna", append=True).round(1))
    print("Duplicados exactos (texto normalizado) por columna:", dup, "| filas completamente repetidas:", int(df.astype(str).duplicated().sum()))
    print("Ejemplos de registros problemáticos:"); display(pd.DataFrame(probs) if probs else pd.DataFrame({"resultado": ["ninguno detectado por las reglas"]}))
    RESUMEN_CAPTURA.append({"fuente": nombre, "categoría": reg["categoría"], "licencia": reg["licencia"], "filas": len(df), "columnas": df.shape[1],
                            "nulos": int(df.isna().sum().sum()), "vacíos": int(nv["vacíos"].sum()), "duplicados (texto)": sum(dup.values())})
""")
for i, n in enumerate(["MURI-IT", "Llamacha", "AmericasNLP dev", "AmericasNLP diccionario", "AmericasNLP extra", "AmericasNLI", "RosettIA"], 1):
    md(f"### 3.{i} {n}")
    code(f"ficha_fuente({n!r})")
md("### 3.8 Resumen de la captura")
code(r"""
captura = tabla(pd.DataFrame(RESUMEN_CAPTURA).set_index("fuente"), "03_resumen_captura"); display(captura)
md_(f"**7. Interpretación:** se capturaron {len(captura)} fuentes con {num(captura['filas'].sum())} filas en total. "
    f"La mayor es **{captura['filas'].idxmax()}** ({num(captura['filas'].max())} filas) y la menor, **{captura['filas'].idxmin()}** ({num(captura['filas'].min())}). "
    f"Solo **MURI-IT** tiene forma de pregunta-respuesta; el resto son textos auxiliares.")
""")

# =============================================================================  4. LIMPIEZA CONTROLADA
seccion("## 4. Limpieza controlada",
        "Aplicar solo correcciones técnicas seguras, señalar riesgos con una justificación individual y dejar a los hablantes las decisiones lingüísticas.",
        "Responde a 'Construcción del corpus', 'Validación lingüística' y 'Prevención de contaminación' del plan: nada se descarta por un indicio automático.",
        "Las alertas son heurísticas: pueden fallar en ambos sentidos. La variedad, la pertinencia y la naturalidad solo las deciden hablantes.",
        "`datasets/procesados/registro_transformaciones*.csv`, `registro_exclusiones*.csv`, `textos_en_varias_fuentes.csv`")
md(r"""
### 4.1 Tres tipos de intervención

| Tipo | Qué incluye | Efecto |
|---|---|---|
| Fase del protocolo | Tipo | Qué incluye | Efecto |
|---|---|---|---|
| L0 | Copia inmutable | `pregunta_original`, `respuesta_original`, fuente e id de origen | Nunca se modifica |
| L1–L3 | **A. Corrección técnica segura** | Unicode NFC, apóstrofo tipográfico a `'`, caracteres de control y de ancho cero, espacios; en la pregunta, numeración editorial **inequívoca al inicio** ("10.-", "3)") | Se aplica y se **registra campo por campo** (antes/después completos, regla, versión, fecha); es idempotente |
| L4 | Marcas web | Pies de página de Wikipedia, enlaces, marcado; número suelto **al final** de la pregunta | **Solo alerta** (B9, B12): no se recorta texto que podría tener contenido |
| L5 | Duplicado exacto | Par pregunta + respuesta idéntico tras la clave de comparación | Única exclusión automática, con enlace al id conservado |
| L6 | **B. Detección de riesgos** | Idioma, número, repetición, plantilla, casi duplicado, longitud, restos web, datos personales, codificación | **Alerta con evidencia y severidad**: no se excluye |
| L7 | **C. Revisión humana** | Variedad, pertinencia, naturalidad, adecuación lingüística, validez | Queda **pendiente** para hablantes |

**Prohibido en esta tesis:** quitar apóstrofos glotalizados, tildes, signos con función, *stopwords*, lematizar o pasar a minúsculas el texto destinado al ajuste. La `clave` en minúsculas y sin puntuación sirve **solo para comparar**, nunca reemplaza el texto.

**`respuesta_breve_propuesta`** (primer párrafo) es una ayuda para el revisor, **no** una respuesta de entrenamiento: la brevedad la garantiza el autor o revisor, no un truncamiento automático.
""")
code(r"""
entrada("MURI-IT", muri)
cand = muri.rename(columns={"input": "pregunta_original", "output": "respuesta_original"})[["id_origen", "split", "subdataset_name", "pregunta_original", "respuesta_original"]].copy()
cand.insert(0, "id", [f"muri-{i:05d}" for i in range(len(cand))])
LOG = []
PASOS_P = PASOS_A + [("A5 numeración editorial al inicio de la pregunta", lambda t: NUM_INI.sub("", t).strip()),
                     ("A4b pregunta en una línea", lambda t: re.sub(r"\s+", " ", t).strip())]
PASOS_R = PASOS_A                                                       # la respuesta solo recibe correcciones técnicas seguras
cand["pregunta_normalizada"] = [aplicar_pasos(t, PASOS_P, i, "pregunta", LOG) for i, t in zip(cand["id"], cand["pregunta_original"])]
cand["respuesta_normalizada"] = [aplicar_pasos(t, PASOS_R, i, "respuesta", LOG) for i, t in zip(cand["id"], cand["respuesta_original"])]
# Segmento sospechoso de pie de página: se GUARDA para el revisor; la respuesta normalizada no se recorta
cand["segmento_pie_web"] = cand["respuesta_normalizada"].map(lambda t: (m := PIE_WIKI.search(t)) and t[m.start():].strip()[:300] or "")
def primer_parrafo(t):
    m = PIE_WIKI.search(t); t = t[:m.start()] if m else t                # la propuesta no arrastra el pie de página
    p = [x.strip() for x in re.split(r"\n\s*\n", t) if x.strip()]; return re.sub(r"\s+", " ", p[0]) if p else ""
cand["respuesta_breve_propuesta"] = cand["respuesta_normalizada"].map(primer_parrafo)   # AYUDA para el revisor, no respuesta de entrenamiento
registro_t = pd.DataFrame(LOG, columns=COLS_LOG)
registro_t.to_csv(RUTAS["procesados"] / "registro_transformaciones.csv", index=False, encoding="utf-8")
# QA-02: los originales siguen intactos y cada cambio se puede revertir con el registro
assert cand["pregunta_original"].equals(muri["input"]) and cand["respuesta_original"].equals(muri["output"]), "QA-02: se modificó un original"
frec = registro_t.groupby(["campo", "motivo"]).size().rename("registros modificados").reset_index()
frec["% del total"] = (100 * frec["registros modificados"] / len(cand)).round(1)
tabla(frec, "04_frecuencia_transformaciones", index=False); display(frec)
print("Registro de cambios:", rel(RUTAS["procesados"] / "registro_transformaciones.csv"), f"({num(len(registro_t))} cambios)")
print("Muestra de textos originales y corregidos:")
ej = cand[cand["pregunta_original"] != cand["pregunta_normalizada"]].head(3)
display(pd.DataFrame({"id": ej["id"], "pregunta original": ej["pregunta_original"].str[:90], "pregunta normalizada": ej["pregunta_normalizada"].str[:90],
                      "respuesta original (inicio)": ej["respuesta_original"].str.replace("\n", " ⏎ ").str[:150],
                      "respuesta breve propuesta": ej["respuesta_breve_propuesta"].str[:150]}))
""")
code(r"""
# Exclusiones DEFINITIVAS: solo vacíos y duplicados exactos del par (con enlace al registro conservado)
cand["k_preg"], cand["k_resp"] = cand["pregunta_normalizada"].map(clave), cand["respuesta_normalizada"].map(clave)
cand["k_par"] = cand["k_preg"] + " || " + cand["k_resp"]
cand["excluido"], cand["justificación_exclusión"] = False, ""
vacio = cand["k_preg"].eq("") | cand["k_resp"].eq("")
cand.loc[vacio, ["excluido", "justificación_exclusión"]] = [True, "pregunta o respuesta vacía tras la normalización técnica"]
primero = cand[~vacio].drop_duplicates("k_par").set_index("k_par")["id"]
dup = ~vacio & cand.duplicated("k_par")
cand.loc[dup, "excluido"] = True
cand.loc[dup, "justificación_exclusión"] = "duplicado exacto (pregunta y respuesta normalizadas) del registro " + cand.loc[dup, "k_par"].map(primero)
cand["ids_duplicados"] = cand["id"].map(cand[dup].groupby(cand.loc[dup, "k_par"].map(primero))["id"].apply(lambda s: ";".join(s))).fillna("")
excl = cand[cand["excluido"]][["id", "id_origen", "pregunta_original", "respuesta_original", "justificación_exclusión"]]
excl.to_csv(RUTAS["procesados"] / "registro_exclusiones.csv", index=False, encoding="utf-8")
vig = cand[~cand["excluido"]].copy()
display(excl.head())
md_(f"**Resultado:** se excluyen definitivamente **{len(excl)}** de {num(len(cand))} registros ({num(pct(len(excl), len(cand)), 1)} %): "
    f"{int(vacio.sum())} vacíos y {int(dup.sum())} duplicados exactos, cada uno con su justificación y el id del registro que se conserva. "
    f"Quedan **{num(len(vig))}** candidatos vigentes. Registro: `{rel(RUTAS['procesados'] / 'registro_exclusiones.csv')}`.")
""")
code(r"""
# B. ALERTAS con justificación individual (no excluyen)
# Catálogo normado (protocolo §5): cada alerta tiene severidad, campo, evidencia y acción del revisor. Ninguna excluye.
CATALOGO = pd.DataFrame([
 ("B1 idioma dudoso", "lingüística", "pregunta/respuesta", "Proporción alta de palabras funcionales del español o inglés", "Préstamos, nombres propios, code-switching legítimo", "Revisar si la respuesta es quechua; no inferir pureza lingüística"),
 ("B2 número inconsistente", "lingüística", "pregunta/respuesta", "Número de 3-4 cifras en la pregunta ausente en la respuesta", "La respuesta puede ser correcta sin repetir el año", "Revisar la intención de la pregunta y el contenido"),
 ("B3 respuesta repetida", "duplicación", "respuesta", "Misma respuesta (clave) en varios candidatos", "Varias preguntas pueden compartir una respuesta correcta", "Confirmar si es la misma intención; no agrupar automáticamente"),
 ("B4 pregunta plantilla", "duplicación", "pregunta", "La misma pregunta aparece más de 3 veces", "Preguntas genéricas válidas", "Juzgar diversidad de intenciones"),
 ("B5 casi duplicado", "duplicación", "respuesta", "MinHash de 5-gramas de caracteres ≥ 0,8", "Forma parecida con intención distinta", "Ver ambas preguntas y respuestas"),
 ("B6 respuesta muy corta", "lingüística", "respuesta", "Menos de 4 palabras en la respuesta propuesta", "Respuestas cotidianas breves son válidas", "Juzgar si responde la pregunta"),
 ("B7 respuesta de referencia > 64 tokens", "compatibilidad", "respuesta", "Más de 64 tokens en la respuesta propuesta", "No es criterio de calidad humana", "Editar a 1-2 oraciones si se aprueba"),
 ("B8 conversación > 256 tokens", "compatibilidad", "par", "Más de 256 tokens con la plantilla y la instrucción explícita", "Depende del prompt final", "Recalcular con el prompt del piloto"),
 ("B9 restos web o marcado", "técnica", "respuesta", "URL, marcado wiki o pie de página de Wikipedia", "Mención legítima de una página", "Decidir qué segmento se conserva"),
 ("B10 posible dato personal", "permiso_privacidad", "pregunta/respuesta", "Correo o móvil peruano", "Números de servicio público", "Revisar ANTES de difundir"),
 ("B11 codificación dañada", "técnica", "pregunta/respuesta", "Secuencias de mojibake (Ã, Â, �)", "Rara vez", "Recuperar el texto desde la fuente"),
 ("B12 número final dudoso", "técnica", "pregunta", "Número suelto de 1-3 cifras al final de la pregunta", "Puede ser parte de la pregunta", "Decidir si es numeración editorial"),
], columns=["codigo", "severidad", "campo", "regla", "falso positivo posible", "acción del revisor"])
tabla(CATALOGO, "04_catalogo_alertas", index=False)
ALERTAS = defaultdict(list)
CAMPO_DEF = dict(zip(CATALOGO["codigo"], CATALOGO["campo"]))
def alerta(i, codigo, detalle, campo=""):
    assert codigo in CAMPO_DEF, f"código de alerta fuera del catálogo: {codigo}"
    ALERTAS[i].append((codigo, detalle, campo or CAMPO_DEF[codigo]))
for r in vig.itertuples():
    for campo, t in [("pregunta", r.pregunta_normalizada), ("respuesta", r.respuesta_breve_propuesta)]:
        j = idioma_dudoso(t)
        if j: alerta(r.id, "B1 idioma dudoso", f"{campo}: {j}", campo)
        if MOJIBAKE.search(t): alerta(r.id, "B11 codificación dañada", f"{campo}: «{MOJIBAKE.search(t).group(0)}»", campo)
    anios = sorted(set(re.findall(r"\b\d{3,4}\b", r.pregunta_normalizada)) - set(re.findall(r"\b\d{3,4}\b", r.respuesta_original)))
    if anios: alerta(r.id, "B2 número inconsistente", f"la pregunta menciona {', '.join(anios)}, que no aparece literalmente en la respuesta (revisar intención)", "pregunta")
    w = WEB.search(r.respuesta_breve_propuesta)
    if w: alerta(r.id, "B9 restos web o marcado", f"contiene «{w.group(0)}»", "respuesta")
    if r.segmento_pie_web: alerta(r.id, "B9 restos web o marcado", f"pie de página: «{r.segmento_pie_web[:60]}»", "respuesta")
    for campo, t in [("pregunta", r.pregunta_original), ("respuesta", r.respuesta_original)]:
        if CORREO.search(t) or TELEFONO.search(t): alerta(r.id, "B10 posible dato personal", f"{campo}: correo o número de móvil (verificar)", campo)
    if NUM_FIN.search(r.pregunta_normalizada): alerta(r.id, "B12 número final dudoso", f"termina en «{NUM_FIN.search(r.pregunta_normalizada).group(0).strip()}»", "pregunta")
    nw = len(palabras(r.respuesta_breve_propuesta))
    if nw < 4: alerta(r.id, "B6 respuesta muy corta", f"{nw} palabra(s) en la respuesta breve propuesta", "respuesta")
rep_resp = vig.groupby("k_resp")["id"].apply(list)
for ids in rep_resp[rep_resp.map(len) > 1]:
    for i in ids: alerta(i, "B3 respuesta repetida", f"misma respuesta que {len(ids) - 1} registro(s): {', '.join(x for x in ids if x != i)[:60]}")
rep_preg = vig["k_preg"].value_counts()
for i, k in zip(vig["id"], vig["k_preg"]):
    if rep_preg[k] > 3: alerta(i, "B4 pregunta plantilla", f"la misma pregunta aparece {rep_preg[k]} veces")
# Casi duplicados (MinHash sobre 5-gramas de caracteres) y pares dudosos
firmas = {i: huella(clave(t)) for i, t in zip(vig["id"], vig["respuesta_breve_propuesta"])}
lsh50 = MinHashLSH(threshold=0.5, num_perm=128)
pares_casi, pares_dudosos = [], []
for i in vig["id"]:
    for j in lsh50.query(firmas[i]):
        jac = firmas[i].jaccard(firmas[j])
        (pares_casi if jac >= 0.8 else pares_dudosos).append((j, i, round(jac, 2)))
    lsh50.insert(i, firmas[i])
for a, b, jac in pares_casi:
    alerta(b, "B5 casi duplicado", f"≈ {a} (similitud {num(jac, 2)})")
print(f"Alertas calculadas para {num(len(vig))} candidatos.")
""")
code(r"""
# Tokens: respuesta de referencia, sobrecarga (plantilla + instrucción explícita) y secuencia completa (NO son tokens generados)
for k in tok:
    vig[f"tok_preg_{k}"] = n_tokens(k, vig["pregunta_normalizada"])
    vig[f"tok_resp_{k}"] = n_tokens(k, vig["respuesta_breve_propuesta"])
    vig[f"tok_chat_{k}"] = tokens_chat(k, vig["pregunta_normalizada"], vig["respuesta_breve_propuesta"])
    vig[f"sobrecarga_{k}"] = vig[f"tok_chat_{k}"] - vig[f"tok_preg_{k}"] - vig[f"tok_resp_{k}"]
vig["tok_resp_completa"] = n_tokens("Qwen2.5", vig["respuesta_normalizada"])
for i, t, c in zip(vig["id"], vig["tok_resp_Qwen2.5"], np.maximum(vig["tok_chat_Qwen2.5"], vig["tok_chat_Qwen3"])):
    if t > 64: alerta(i, "B7 respuesta de referencia > 64 tokens", f"{t} tokens en la respuesta breve propuesta")
    if c > 256: alerta(i, "B8 conversación > 256 tokens", f"{c} tokens con la plantilla y la instrucción explícita")
vig["alertas"] = vig["id"].map(lambda i: ";".join(sorted({c for c, _, _ in ALERTAS[i]})))
vig["detalle_alertas"] = vig["id"].map(lambda i: " | ".join(f"{c}: {d}" for c, d, _ in ALERTAS[i]))
vig["n_alertas"] = vig["alertas"].map(lambda s: len(s.split(";")) if s else 0)
CODIGOS = list(CATALOGO["codigo"])
def tiene(serie, codigo): return serie.str.split(";").map(lambda l: codigo in l)
# Registro LARGO de alertas (protocolo §5.1): una fila por (registro, código), con evidencia y estado de revisión
SEV = dict(zip(CATALOGO["codigo"], CATALOGO["severidad"]))
alertas_largo = pd.DataFrame([(f"{i}#{n}", i, campo, c, SEV[c], d, VERSION_REGLAS, FECHA_EJECUCION, "pendiente", "", "")
                              for i in vig["id"] for n, (c, d, campo) in enumerate(ALERTAS[i])],
                             columns=["alert_id", "record_id", "campo", "codigo", "severidad", "evidencia", "regla_version",
                                      "detectado_en", "estado_revision", "decision_humana", "razon_decision"])
alertas_largo.to_csv(RUTAS["procesados"] / "alertas.csv", index=False, encoding="utf-8")
frec_al = pd.DataFrame({"candidatos con la alerta": [int(tiene(vig["alertas"], c).sum()) for c in CODIGOS]}, index=CODIGOS)
frec_al["% de candidatos vigentes"] = (100 * frec_al.iloc[:, 0] / len(vig)).round(1)
frec_al["severidad"] = frec_al.index.map(SEV)
tabla(frec_al, "04_frecuencia_alertas"); display(frec_al)
n_multi = int((vig["n_alertas"] >= 2).sum())
print(f"Candidatos con 2 o más alertas: {num(n_multi)} ({num(pct(n_multi, len(vig)), 1)} %). Las alertas se superponen: los porcentajes NO suman 100.")
print(f"Registro largo de alertas: {rel(RUTAS['procesados'] / 'alertas.csv')} ({num(len(alertas_largo))} filas; denominador de las tasas: {num(len(vig))} vigentes)")
print("Ejemplos de justificaciones individuales:")
display(vig.loc[vig["n_alertas"] > 0, ["id", "pregunta_normalizada", "detalle_alertas"]].sample(5, random_state=SEMILLA))
sin = int((vig["n_alertas"] == 0).sum())
md_(f"**7. Interpretación:** de {num(len(vig))} candidatos vigentes, **{num(sin)} ({num(pct(sin, len(vig)), 0)} %) no tienen ninguna alerta** "
    f"y {num(len(vig) - sin)} tienen al menos una. La alerta más frecuente es **{frec_al.iloc[:, 0].idxmax()}** "
    f"({num(frec_al.iloc[:, 0].max())} candidatos). Ninguna alerta excluye: todas quedan para revisión humana.")
""")
code(r"""
# Fuentes auxiliares: misma corrección técnica; exclusión solo de vacíos y duplicados exactos dentro de la fuente
GRUPO_LL = {"cc100-quechua": "web (CC100)", "que_community_2017-sentences": "noticias/comunidad", "tierra_vive_religion": "religión",
            "Lectura-favorita-quechua-cusco-2019": "lecturas MINEDU Cusco", "lecturas-favoritas-quechua-chanka-2019": "lecturas MINEDU Chanka"}
partes = [crudos["Llamacha"].assign(fuente="Llamacha: " + crudos["Llamacha"]["archivo"].str[:-4].map(GRUPO_LL).fillna("institucionales y otros"))
          .rename(columns={"texto": "texto_original"})[["fuente", "id_origen", "texto_original"]]]
for n, c in [("AmericasNLP dev", "quechua"), ("AmericasNLP diccionario", "quechua"), ("AmericasNLP extra", "quechua"), ("RosettIA", "chanka_quechua")]:
    partes.append(crudos[n].rename(columns={c: "texto_original"}).assign(fuente=n)[["fuente", "id_origen", "texto_original"]])
for c in ["premise", "hypothesis"]:
    partes.append(crudos["AmericasNLI"].assign(fuente="AmericasNLI", id_origen=crudos["AmericasNLI"]["id_origen"] + f":{c}")
                  .rename(columns={c: "texto_original"})[["fuente", "id_origen", "texto_original"]])
aux = pd.concat(partes, ignore_index=True)
aux["texto_original"] = aux["texto_original"].fillna("").astype(str)
aux["uid"] = aux["fuente"].str.replace(r"[^\w]+", "_", regex=True).str.lower() + ":" + aux["id_origen"]
LOG_AUX = []
aux["texto_normalizado"] = [re.sub(r"\s+", " ", aplicar_pasos(t, PASOS_A, u, "texto", LOG_AUX)).strip() for u, t in zip(aux["uid"], aux["texto_original"])]
aux["clave"] = aux["texto_normalizado"].map(clave)
aux["excluido"], aux["justificación_exclusión"] = False, ""
v = aux["clave"].eq(""); aux.loc[v, ["excluido", "justificación_exclusión"]] = [True, "texto vacío"]
pri = aux[~v].drop_duplicates(["fuente", "clave"]).set_index(["fuente", "clave"])["uid"]
d2 = ~v & aux.duplicated(["fuente", "clave"])
aux.loc[d2, "excluido"] = True
aux.loc[d2, "justificación_exclusión"] = ["duplicado exacto dentro de la fuente de " + pri[(f, k)] for f, k in zip(aux.loc[d2, "fuente"], aux.loc[d2, "clave"])]
def alertas_aux(r):
    a = []
    j = idioma_dudoso(r.texto_normalizado)
    if j: a.append(f"B1 idioma dudoso: {j}")
    if MOJIBAKE.search(r.texto_original): a.append("B11 codificación dañada: contiene caracteres rotos")
    if CORREO.search(r.texto_original) or TELEFONO.search(r.texto_original): a.append("B10 posible dato personal: correo o móvil (verificar)")
    if WEB.search(r.texto_original): a.append("B9 restos web o marcado")
    return " | ".join(a)
aux["detalle_alertas"] = ["" if e else alertas_aux(r) for e, r in zip(aux["excluido"], aux.itertuples())]
pd.DataFrame(LOG_AUX, columns=["uid"] + COLS_LOG[1:]).to_csv(RUTAS["procesados"] / "registro_transformaciones_auxiliares.csv", index=False, encoding="utf-8")
aux.loc[aux["excluido"], ["uid", "fuente", "texto_original", "justificación_exclusión"]].to_csv(RUTAS["procesados"] / "registro_exclusiones_auxiliares.csv", index=False, encoding="utf-8")
antes_despues = aux.groupby("fuente").agg(filas=("uid", "size"), excluidas=("excluido", "sum"), vigentes=("excluido", lambda s: int((~s).sum())),
                                          con_alertas=("detalle_alertas", lambda s: int((s != "").sum())))
antes_despues.loc["MURI-IT (pares)"] = [len(cand), len(excl), len(vig), int((vig["n_alertas"] > 0).sum())]
antes_despues["sin alertas"] = antes_despues["vigentes"] - antes_despues["con_alertas"]
tabla(antes_despues, "04_antes_despues_por_fuente"); display(antes_despues)
md_(f"**Resultado:** de {num(len(aux))} filas auxiliares, se excluyen {num(int(aux['excluido'].sum()))} (vacías o duplicadas dentro de su fuente) y "
    f"{num(int((aux['detalle_alertas'] != '').sum()))} quedan con alertas para revisión.")
""")
code(r"""
# Duplicados ENTRE fuentes: se conserva la lista completa de procedencias de cada texto
viva = pd.concat([aux.loc[~aux["excluido"], ["uid", "fuente", "clave", "texto_normalizado"]],
                  vig.assign(uid=vig["id"], fuente="MURI-IT", clave=vig["respuesta_breve_propuesta"].map(clave),
                             texto_normalizado=vig["respuesta_breve_propuesta"])[["uid", "fuente", "clave", "texto_normalizado"]]], ignore_index=True)
proc = viva.groupby("clave").agg(fuentes=("fuente", lambda s: "; ".join(sorted(set(s)))), n_fuentes=("fuente", "nunique"),
                                 uids=("uid", lambda s: "; ".join(s)), texto=("texto_normalizado", "first"))
multi = proc[proc["n_fuentes"] > 1]
multi.reset_index(drop=True).to_csv(RUTAS["procesados"] / "textos_en_varias_fuentes.csv", index=False, encoding="utf-8")
display(multi[["fuentes", "uids", "texto"]].head(6))
md_(f"**Resultado:** {num(len(multi))} textos aparecen en **más de una fuente**. No se borra ninguno: cada uno conserva todas sus procedencias e ids "
    f"(`{rel(RUTAS['procesados'] / 'textos_en_varias_fuentes.csv')}`).")
""")

# =============================================================================  5. EDA
seccion("## 5. Análisis exploratorio (A–G)",
        "Describir la calidad, la limpieza, el perfil lingüístico, la adecuación a la tesis, los duplicados, la tokenización y las relaciones estadísticas.",
        "Aporta la evidencia para decidir qué datos sirven de apoyo y cuáles faltan para construir el corpus del plan.",
        "Todo es descriptivo. Las clasificaciones de dominio, intención y variedad son propuestas automáticas, no etiquetas.",
        "Figuras en `datasets/eda/figuras/` y tablas en `datasets/eda/tablas/`")

md("### 5A. Calidad de fuentes y estado de derechos")
code(r"""
# Tres universos distintos, tres paneles: filas por fuente, filas por estado de permiso y recursos por estado de descarga
cap = pd.DataFrame(RESUMEN_CAPTURA).set_index("fuente")
cap["permiso"] = [REGISTRO.set_index("id").loc[REGID[f], "permiso"] for f in cap.index]
fig, ax = plt.subplots(1, 3, figsize=(20, 4.8))
o = cap["filas"].sort_values()
o.plot.barh(ax=ax[0], color="#4C72B0", logx=True)
for i, v in enumerate(o): ax[0].text(v * 1.1, i, num(v), va="center", fontsize=8)
ax[0].set_title(f"Filas por fuente descargada (n = {num(cap['filas'].sum())} filas)"); ax[0].set_xlabel("filas (escala log)"); ax[0].set_ylabel("")
pf = cap.groupby("permiso")["filas"].sum().sort_values()
colores_permiso = {"confirmado con condiciones": "#55A868", "pendiente": "#DD8452", "no_utilizable": "#C44E52", "normativo": "#8172B3"}
pf.plot.barh(ax=ax[1], color=[colores_permiso.get(k, "#999") for k in pf.index], logx=True)
for i, (k, v) in enumerate(pf.items()): ax[1].text(v * 1.1, i, f"{num(v)} filas ({int((cap['permiso'] == k).sum())} fuentes)", va="center", fontsize=8)
ax[1].set_title("Estado de derechos de los textos (filas)"); ax[1].set_xlabel("filas (escala log)"); ax[1].set_ylabel(""); ax[1].set_xlim(right=pf.max() * 30)
est = REGISTRO.groupby(["categoría", "estado"]).size().unstack(fill_value=0)
est.plot.barh(ax=ax[2], stacked=True, colormap="tab20"); ax[2].set_title(f"Recursos por categoría y estado (n = {len(REGISTRO)} recursos)")
ax[2].set_xlabel("recursos"); ax[2].set_ylabel(""); ax[2].legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1), title="estado")
guardar("5A_fuentes_licencias_estado")
tabla(REGISTRO[["id", "nombre", "licencia", "derechos_textos_origen", "permiso", "tipo_unidad", "variedad_declarada_fuente", "categoría", "estado"]],
      "00_fuentes_licencias", index=False)
pend = pf.get("pendiente", 0)
md_(f"**7. Interpretación.** *Qué representa:* tres universos separados (filas, permisos de los textos y recursos). *Hallazgo:* {num(pend)} de "
    f"{num(cap['filas'].sum())} filas ({num(pct(pend, cap['filas'].sum()), 0)} %) tienen derechos de los textos **pendientes**, aunque el dataset tenga licencia declarada. "
    "*Decisión:* solo las fuentes con permiso confirmado pueden entrar a un corpus redistribuible; las pendientes se usan para análisis interno. "
    "*Límite:* la licencia declarada no es una revisión jurídica.")
""")
code(r"""
# Dos familias de indicadores con su PROPIO denominador (protocolo §12): exclusiones técnicas (% de filas) y alertas (% de vigentes)
aux_viv = aux[~aux["excluido"]]
exc = aux.groupby("fuente").agg(**{"% vacías": ("clave", lambda s: pct(s.eq("").sum(), len(s))),
                                   "% duplicadas": ("justificación_exclusión", lambda s: pct(s.str.startswith("duplicado").sum(), len(s)))})
exc.loc["MURI-IT (pares)"] = [pct(int(cand["justificación_exclusión"].str.startswith("pregunta o respuesta vacía").sum()), len(cand)),
                              pct(int(cand["justificación_exclusión"].str.startswith("duplicado").sum()), len(cand))]
ALS = {"% idioma dudoso": "B1 ", "% codificación dañada": "B11", "% posible dato personal": "B10", "% restos web": "B9"}
alr = pd.DataFrame({k: aux_viv.groupby("fuente")["detalle_alertas"].apply(lambda s, c=c: pct(s.str.contains(c, regex=False).sum(), len(s))) for k, c in ALS.items()})
alr.loc["MURI-IT (pares)"] = [pct(vig["alertas"].str.contains(c, regex=False).sum(), len(vig)) for c in ALS.values()]
alr = alr.loc[exc.index]
n_fila = pd.concat([aux.groupby("fuente").size(), pd.Series({"MURI-IT (pares)": len(cand)})])
n_viv = pd.concat([aux_viv.groupby("fuente").size(), pd.Series({"MURI-IT (pares)": len(vig)})])
exc.index = [f"{f} (filas = {num(n_fila[f])})" for f in exc.index]; alr.index = [f"{f} (vigentes = {num(n_viv[f])})" for f in alr.index]
mp = pd.concat([exc.add_prefix("exclusión: ").reset_index(drop=True), alr.add_prefix("alerta: ").reset_index(drop=True)], axis=1)
mp.index = [i.split(" (")[0] for i in exc.index]
tabla(mp.round(2), "5A_mapa_problemas")
fig, ax = plt.subplots(1, 2, figsize=(19, 7), gridspec_kw={"width_ratios": [1, 2]})
sns.heatmap(exc, annot=True, fmt=".1f", cmap="Reds", vmin=0, vmax=100, linewidths=.5, ax=ax[0], cbar=False)
ax[0].set_title("Exclusiones técnicas\n(% de las filas de la fuente)")
sns.heatmap(alr, annot=True, fmt=".1f", cmap="Oranges", vmin=0, vmax=100, linewidths=.5, ax=ax[1], cbar_kws={"label": "%"})
ax[1].set_title("Alertas (no excluyen)\n(% de los registros vigentes de la fuente)")
for a in ax: a.set_ylabel(""); a.tick_params(axis="x", rotation=25)
guardar("5A_mapa_problemas")
supera = antes_despues[["filas", "vigentes", "sin alertas"]].copy()
supera["% sin alertas (sobre vigentes)"] = (100 * supera["sin alertas"] / supera["vigentes"]).round(1)
tabla(supera, "5A_superan_controles"); display(supera)
fa_, ca_ = np.unravel_index(np.nanargmax(alr.values), alr.shape)
md_(f"**7. Interpretación.** *Qué representa:* frecuencia de detección de cada regla, con denominadores separados. *Hallazgo:* la alerta más frecuente es "
    f"**{alr.columns[ca_]}** en **{alr.index[fa_]}** ({num(alr.iloc[fa_, ca_], 1)} %). *Decisión:* priorizar la revisión de esa combinación; "
    "las exclusiones solo afectan a vacíos y duplicados exactos. *Límite:* una alerta es una detección automática, **no** un porcentaje de quechua incorrecto.")
""")

md("### 5B. Flujo real de registros y alertas")
code(r"""
# P0 del protocolo: solo exclusiones REALES en el flujo; las alertas se muestran aparte porque se superponen y no se descuentan
from matplotlib.patches import Patch
n_vac = int(cand["justificación_exclusión"].str.startswith("pregunta o respuesta vacía").sum())
n_dup = int(cand["justificación_exclusión"].str.startswith("duplicado").sum())
flujo = pd.DataFrame([("1. Filas originales (MURI-IT)", len(cand)), ("2. Excluidas: vacías", n_vac), ("3. Excluidas: duplicado exacto", n_dup),
                      ("4. Candidatos vigentes (pendientes)", len(vig)), ("5. Revisados por hablantes", 0),
                      ("6. Aprobados o corregidos", 0), ("7. Rechazados", 0)], columns=["etapa", "registros"])
tabla(flujo, "5B_flujo_real", index=False)
fig, ax = plt.subplots(1, 2, figsize=(19, 5.5))
ax[0].barh(flujo["etapa"], flujo["registros"], color=["#4C72B0", "#C44E52", "#C44E52", "#55A868", "#999999", "#999999", "#999999"]); ax[0].invert_yaxis()
for i, v in enumerate(flujo["registros"]): ax[0].text(v + 30, i, num(v), va="center", fontsize=9)
ax[0].set_title("Flujo real de registros (solo exclusiones efectivas)"); ax[0].set_xlabel("registros"); ax[0].set_xlim(0, len(cand) * 1.18)
fa = frec_al.iloc[:, 0].sort_values()
col_sev = {"técnica": "#8172B3", "lingüística": "#DD8452", "duplicación": "#4C72B0", "compatibilidad": "#937860", "permiso_privacidad": "#C44E52"}
ax[1].barh(fa.index, fa.values, color=[col_sev[SEV[c]] for c in fa.index])
for i, v in enumerate(fa): ax[1].text(v + 20, i, f"{num(v)} ({num(pct(v, len(vig)), 1)} %)", va="center", fontsize=8)
ax[1].set_title(f"Alertas independientes (se superponen; denominador: {num(len(vig))} vigentes)"); ax[1].set_xlabel("candidatos"); ax[1].set_xlim(0, max(fa.max(), 1) * 1.35)
ax[1].legend(handles=[Patch(color=c, label=k) for k, c in col_sev.items()], title="severidad", fontsize=8, loc="lower right")
guardar("5B_embudo_y_alertas")
md_(f"**7. Interpretación.** *Qué representa:* el flujo muestra únicamente exclusiones reales ({n_vac} vacías y {n_dup} duplicados exactos); "
    f"las barras de la derecha son señales superpuestas que **no** se descuentan en secuencia. *Hallazgo:* {num(len(vig))} candidatos vigentes y **0 revisados**. "
    "*Decisión:* el banco pasa a revisión humana; ninguna alerta se usa como filtro. *Límite:* una alerta de longitud no es un error lingüístico.")
""")

md("### 5C. Análisis lingüístico")
code(r"""
viva_l = viva.assign(palabras=viva["texto_normalizado"].map(lambda t: len(palabras(t))), caracteres=viva["texto_normalizado"].str.len())
fig, ax = plt.subplots(1, 3, figsize=(20, 5.5))
orden = viva_l.groupby("fuente")["palabras"].median().sort_values().index
sns.boxplot(data=viva_l, y="fuente", x="palabras", order=orden, ax=ax[0], showfliers=False, color="#8DA0CB"); ax[0].set_xscale("log")
ax[0].set_title(f"Palabras por texto (n = {num(len(viva_l))} textos vigentes)"); ax[0].set_ylabel("")
sns.histplot(vig["pregunta_normalizada"].map(lambda t: len(palabras(t))), bins=40, ax=ax[1], color="#4C72B0")
ax[1].set_title(f"MURI-IT: palabras por pregunta (n = {num(len(vig))})"); ax[1].set_xlabel("palabras"); ax[1].set_ylabel("candidatos")
lc = pd.DataFrame({"respuesta completa": vig["respuesta_normalizada"].map(lambda t: max(1, len(palabras(t)))),
                   "respuesta breve propuesta": vig["respuesta_breve_propuesta"].map(lambda t: max(1, len(palabras(t))))}).melt(var_name="versión", value_name="palabras")
sns.histplot(data=lc, x="palabras", hue="versión", bins=60, ax=ax[2], log_scale=(True, False), element="step")
ax[2].set_title(f"MURI-IT: palabras por respuesta (n = {num(len(vig))})"); ax[2].set_ylabel("candidatos"); guardar("5C_longitudes")
lt = viva_l.groupby("fuente")["palabras"].quantile([.5, .9, .95, .99]).unstack().rename(columns=lambda q: f"p{int(q * 100)}")
lt["máximo"] = viva_l.groupby("fuente")["palabras"].max(); lt["n textos"] = viva_l.groupby("fuente").size()
tabla(lt.round(1), "5C_longitudes_por_fuente"); display(lt.round(1))
mc, mb = vig["respuesta_normalizada"].map(lambda t: len(palabras(t))).median(), vig["respuesta_breve_propuesta"].map(lambda t: len(palabras(t))).median()
md_(f"**7. Interpretación.** *Qué representa:* palabras por texto; las fuentes auxiliares (textos) y MURI-IT (pares) son unidades distintas. "
    f"*Hallazgo:* en MURI-IT la respuesta completa tiene una mediana de **{num(mc, 0)} palabras** y la propuesta breve, **{num(mb, 0)}**. "
    "*Decisión:* las colas largas (p95-p99) orientan la edición humana hacia respuestas de 1-2 oraciones y el presupuesto de secuencia. "
    "*Límite:* una respuesta larga no es incorrecta, y las longitudes entre géneros (diccionario, web, lecturas) no son comparables.")
""")
code(r"""
# Rasgos ortográficos por fuente (por 1 000 palabras) y mezcla de idiomas
ORT = {"-kuna (oficial)": r"\w+kuna\b", "-cuna (antiguo)": r"\w+cuna\b", "w- (oficial)": r"\bw[ai]", "hu+vocal (antiguo)": r"\bhu[aei]",
       "aspiradas/glotalizadas": CONS_ESP.pattern, "-chka- (chanka)": PROG_CHKA.pattern, "-sha- (collao)": PROG_SHA.pattern}
filas = []
for f, g in viva.groupby("fuente"):
    texto = " ".join(g["texto_normalizado"]).lower(); npal = max(1, len(palabras(texto)))
    fila = {"fuente": f, "palabras": npal, **{k: round(1000 * len(re.findall(p, texto)) / npal, 1) for k, p in ORT.items()}}
    fila["% textos con idioma dudoso"] = round(pct(sum(bool(idioma_dudoso(t)) for t in g["texto_normalizado"]), len(g)), 1)
    fila["% letras no quechuas"] = round(pct_no_quechua(texto), 1); filas.append(fila)
ort = tabla(pd.DataFrame(filas).set_index("fuente"), "5C_rasgos_ortograficos")
# Unidades separadas (protocolo §8.3): (a) tasas por 1 000 palabras; (b) porcentajes. Nunca en la misma escala de color.
tasas, porc = ort[list(ORT)], ort[["% textos con idioma dudoso", "% letras no quechuas"]]
fig, ax = plt.subplots(1, 2, figsize=(19, 6.5), gridspec_kw={"width_ratios": [3, 1.2]})
sns.heatmap(tasas, annot=True, fmt=".1f", cmap="YlGnBu", linewidths=.5, ax=ax[0], cbar_kws={"label": "ocurrencias por 1 000 palabras"})
ax[0].set_title("(a) Indicios ortográficos por 1 000 palabras\n(señales exploratorias, no etiquetas de variedad ni de corrección)")
porc.plot.barh(ax=ax[1], color=["#DD8452", "#8172B3"]); ax[1].set_xlim(0, 100); ax[1].set_xlabel("%"); ax[1].invert_yaxis()
ax[1].set_title("(b) Mezcla de idiomas (%)"); ax[1].legend(fontsize=8, loc="lower right"); ax[1].set_yticklabels([])
for a in ax: a.set_ylabel("")
guardar("5C_rasgos_ortograficos")
r = ort["aspiradas/glotalizadas"]
md_(f"**7. Interpretación.** *Qué representa:* (a) frecuencia de grafías por 1 000 palabras y (b) porcentajes de textos con indicios de otro idioma, en escalas separadas. "
    f"*Hallazgo:* las aspiradas y glotalizadas van de {num(r.min(), 0)} a {num(r.max(), 0)} por 1 000 palabras (máximo en **{r.idxmax()}**, mínimo en **{r.idxmin()}**); "
    f"la ortografía antigua (-cuna, hu+vocal) aparece sobre todo en **{(ort['-cuna (antiguo)'] + ort['hu+vocal (antiguo)']).idxmax()}**. "
    "*Decisión:* usar estas señales solo para priorizar la revisión. *Límite:* son **indicios** de escritura; préstamos y nombres propios no son errores, "
    "y el alfabeto oficial de 2021 usa aspiradas en ambas variedades.")
""")
code(r"""
# Cobertura léxica y vocabulario frecuente
def vocab(textos): return Counter(w for t in textos for w in palabras(t))
v_muri = vocab(vig["respuesta_breve_propuesta"]); v_aux = vocab(aux.loc[~aux["excluido"], "texto_normalizado"])
cob = sum(c for w, c in v_muri.items() if w in v_aux) / sum(v_muri.values())
lex = pd.DataFrame({"tipos (palabras distintas)": [len(v_muri), len(v_aux)], "ocurrencias": [sum(v_muri.values()), sum(v_aux.values())],
                    "% hápax (aparecen 1 vez)": [round(pct(sum(1 for c in v.values() if c == 1), len(v)), 1) for v in (v_muri, v_aux)]},
                   index=["MURI-IT (respuestas breves)", "Fuentes auxiliares"])
tabla(lex, "5C_cobertura_lexica"); display(lex)
top = pd.DataFrame({"MURI-IT": [f"{w} ({c})" for w, c in v_muri.most_common(15)], "Auxiliares": [f"{w} ({c})" for w, c in v_aux.most_common(15)]})
tabla(top, "5C_vocabulario_frecuente", index=False); display(top)
md_(f"**7. Interpretación:** el **{num(100 * cob, 1)} %** de las ocurrencias de palabras de MURI-IT aparece también en el vocabulario de las fuentes auxiliares. "
    f"MURI-IT tiene {num(len(v_muri))} palabras distintas; el {num(lex.iloc[0, 2], 0)} % aparece una sola vez, como es típico de una lengua aglutinante y de un corpus pequeño.")
""")
code(r"""
# Chanka frente a collao: SOLO con procedencia documentada. Comparación controlada: misma serie MINEDU 2019 (mismo género)
DOC = {"Llamacha: lecturas MINEDU Chanka": ("chanka", "lecturas MINEDU 2019"), "Llamacha: lecturas MINEDU Cusco": ("collao", "lecturas MINEDU 2019"),
       "RosettIA": ("chanka", "otras fuentes chanka"), "AmericasNLI": ("chanka", "otras fuentes chanka")}
dv = viva[viva["fuente"].isin(DOC)].copy()
dv["variedad declarada"] = dv["fuente"].map(lambda f: DOC[f][0]); dv["comparación"] = dv["fuente"].map(lambda f: DOC[f][1])
dv["palabras"] = dv["texto_normalizado"].map(lambda t: len(palabras(t)))
dv["aspiradas/glotalizadas por palabra"] = dv["texto_normalizado"].map(lambda t: len(CONS_ESP.findall(t.lower()))) / dv["palabras"].clip(lower=1)
dv["-chka- por palabra"] = dv["texto_normalizado"].map(lambda t: len(PROG_CHKA.findall(t.lower()))) / dv["palabras"].clip(lower=1)
cv = dv.groupby(["comparación", "variedad declarada"]).agg(textos=("uid", "size"), palabras_mediana=("palabras", "median"),
     **{"aspiradas/glotalizadas por palabra (media)": ("aspiradas/glotalizadas por palabra", "mean"), "-chka- por palabra (media)": ("-chka- por palabra", "mean")}).round(3)
tabla(cv, "5C_chanka_collao_descriptivo"); display(cv)
md_("**7. Interpretación:** en la comparación del **mismo género** (lecturas MINEDU 2019), los textos collao tienen "
    f"{num(cv.loc[('lecturas MINEDU 2019', 'collao'), 'aspiradas/glotalizadas por palabra (media)'], 3)} aspiradas o glotalizadas por palabra, frente a "
    f"{num(cv.loc[('lecturas MINEDU 2019', 'chanka'), 'aspiradas/glotalizadas por palabra (media)'], 3)} en los chanka, coherente con la ortografía de cada variedad. "
    "Solo hay **una** fuente collao documentada, así que la comparación es descriptiva y limitada.")
""")

md("### 5D. Adecuación a la tesis")
code(r"""
DOMINIOS = {  # propuesta automática por palabras clave; el plan define los cinco primeros
 "Saludos y relaciones sociales": r"allillanchu|napaykuy|rimaykullayki|imaynalla|tupananchikkama|sulpayki|añay",
 "Actividades cotidianas": r"llamk'a|puñu|pukll|yachay ?wasi",
 "Familia y convivencia": r"\b(?:tayta|mama(?!\s*llaqta)|wawa|churi|ususi|wawqi|pana|turi|ñaña)\w*",
 "Alimentos y actividades domésticas": r"\b(?:mikhu|miku|yanu|t'anta|aycha|wayk'u)\w*",
 "Situaciones de la comunidad": r"\b(?:ayni|mink'a|minka|qhatu|raymi|faena)\w*",
 "Enciclopédico: geografía": r"distritu|pruwinsya|provincia|suyu|llaqta|munisipyu|mayu|qucha|urqu",
 "Enciclopédico: biología": r"\byura\b|uywa|rikch'aq|challwa|pisqu|sach'a|genus",
 "Enciclopédico: historia y fechas": r"\b\d{3,4} wata|killapi|watapi",
 "Enciclopédico: personas": r"paqarisqa|wañusqa|qillqaq|takiq|kamachiq",
 # El plan EXCLUYE salud, justicia, finanzas y actualidad: se marca como propuesta para que un hablante confirme 'excluido_por_alcance'
 "Fuera del alcance del plan (propuesto)": r"\b(?:unquy|hampi|hampina|hampiq|juez|justicia|huchachasqa|qullqi ?wasi|banku|willakuy ?p'anqa)\w*",
}
PLAN5 = list(DOMINIOS)[:5]
FUERA = "Fuera del alcance del plan (propuesto)"
def dominio_detalle(t):
    # Devuelve (dominio propuesto, confianza, términos que activaron la regla). Varios temas -> se informan todos en 'términos'.
    t = t.lower(); hits = {k: re.findall(v, t) for k, v in DOMINIOS.items()}; n = {k: len(v) for k, v in hits.items() if v}
    if not n: return "Sin clasificar", "ninguna", ""
    orden = sorted(n, key=n.get, reverse=True); m = orden[0]
    conf = "alta" if n[m] >= 3 and (len(orden) == 1 or n[m] >= 2 * n[orden[1]]) else "media" if n[m] >= 2 else "baja"
    return m, conf, "; ".join(f"{k}: {', '.join(sorted(set(hits[k]))[:4])}" for k in orden)
INTENCION = [("Instrucción o descripción", r"^(?:describe|describ|willa|qillqa|lista|churay|rimay|explica)"), ("Por qué", r"\bimarayku|\bimanaq"),
             ("Cómo", r"\bimayna"), ("Cuándo", r"\bhayk'aq|\bhaykaq|\bhayk'ap"), ("Cuánto", r"\bhayk'a|\bhayka"), ("Dónde", r"\bmay(?:pi|man|manta)\b"),
             ("Quién", r"\bpi(?:taq|m|n|s)?\b"), ("Qué", r"\bima")]
def intencion(t):
    t = t.lower()
    for n, p in INTENCION:
        if re.search(p, t): return n
    return "Otra"
_det = (vig["pregunta_normalizada"] + " \n " + vig["respuesta_breve_propuesta"]).map(dominio_detalle)   # pregunta y respuesta EN CONJUNTO
vig["dominio_propuesto"], vig["dominio_confianza"], vig["dominio_terminos"] = zip(*_det)
vig["dominio_confirmado"] = ""                                                          # lo completa un hablante
vig["intención_propuesta"] = vig["pregunta_normalizada"].map(intencion)
vig["tipo_contenido"] = np.select([vig["dominio_propuesto"].isin(PLAN5), vig["dominio_propuesto"].eq(FUERA), vig["dominio_propuesto"].eq("Sin clasificar")],
                                  ["cotidiano (dominios del plan)", "fuera del alcance (propuesto)", "sin clasificar"], "enciclopédico")
vig["extensión"] = np.where(vig["tok_resp_Qwen2.5"] <= 64, "breve (≤ 64 tokens)", "extensa (> 64 tokens)")
vig["variedad_indicio"] = vig["respuesta_breve_propuesta"].map(variedad_rasgos)
fig, ax = plt.subplots(2, 2, figsize=(18, 9.5))
for a, c, t in [(ax[0, 0], "dominio_propuesto", "Dominio propuesto"), (ax[0, 1], "intención_propuesta", "Intención comunicativa propuesta"),
                (ax[1, 0], "tipo_contenido", "Cotidiano frente a enciclopédico"), (ax[1, 1], "extensión", "Respuesta breve frente a extensa")]:
    vc = vig[c].value_counts(); vc.plot.barh(ax=a, color=["#C44E52" if (k in PLAN5 or k == "cotidiano (dominios del plan)") else "#8C8C8C" if "alcance" in k else "#4C72B0" for k in vc.index]); a.invert_yaxis()
    for i, v in enumerate(vc): a.text(v + 15, i, f"{num(v)} ({num(pct(v, len(vig)), 1)} %)", va="center", fontsize=8)
    a.set_title(f"{t} (propuesta automática; n = {num(len(vig))})"); a.set_xlabel("candidatos"); a.set_ylabel(""); a.set_xlim(0, vc.max() * 1.3)
guardar("5D_adecuacion")
conf = pd.crosstab(vig["tipo_contenido"], vig["dominio_confianza"]).reindex(columns=["alta", "media", "baja", "ninguna"], fill_value=0)
tabla(conf, "5D_confianza_dominio"); display(conf)
# La matriz variedad x dominio se RETIRA (ambos ejes heurísticos). Se construirá con variedad_confirmada x dominio_confirmado tras la revisión.
md_("**7. Interpretación.** *Qué representa:* dominio e intención **propuestos** por diccionario y regex sobre la pregunta y la respuesta juntas, con un nivel de "
    f"confianza. *Hallazgo:* {num(int((vig['dominio_confianza'] == 'baja').sum()))} candidatos tienen confianza baja y "
    f"{num(int((vig['dominio_propuesto'] == 'Sin clasificar').sum()))} no se pudieron clasificar; "
    f"{num(int((vig['dominio_propuesto'] == FUERA).sum()))} tienen términos de temas que el plan excluye (salud, justicia, finanzas, actualidad). *Decisión:* usar la propuesta solo para priorizar la revisión; "
    "el dominio lo confirma un hablante (`dominio_confirmado`). *Límite:* la clasificación por diccionario no prueba que un texto sea enciclopédico o cotidiano.")
""")
code(r"""
METAS = pd.DataFrame({"chanka": [20, 200, 40, 80], "collao": [20, 200, 40, 80]}, index=["Piloto", "Entrenamiento", "Validación", "Prueba final"])
cobertura = METAS.copy().rename(columns={"chanka": "meta chanka", "collao": "meta collao"})
cobertura["validados disponibles"] = 0                      # ningún par ha sido revisado por hablantes
cobertura.loc["Total"] = cobertura.sum()
tabla(cobertura, "5D_cobertura_metas"); display(cobertura)
cot = int((vig["tipo_contenido"] == "cotidiano (dominios del plan)").sum()); enc = int((vig["tipo_contenido"] == "enciclopédico").sum())
pend = pd.DataFrame({"candidatos": [len(vig), cot, 0]},
                    index=["Pendientes de revisión lingüística (MURI-IT vigentes)", "…de ellos, con dominio propuesto cotidiano", "Con variedad declarada por la fuente"])
tabla(pend, "5D_pendientes"); display(pend)
md_(f"**7. Interpretación:** el plan pide **{int(METAS.values.sum())} pares validados** ({int(METAS['chanka'].sum())} por variedad) y hoy hay **0**. "
    f"De los {num(len(vig))} candidatos de MURI-IT, {num(enc)} ({num(pct(enc, len(vig)), 0)} %) se **clasificaron automáticamente** como enciclopédicos y solo {num(cot)} ({num(pct(cot, len(vig)), 1)} %) "
    f"tienen palabras de los dominios cotidianos (clasificación por diccionario, pendiente de validar). Además, ninguno trae la variedad declarada. **MURI-IT no puede cubrir las metas**: "
    "el corpus debe elaborarse con hablantes, sin rellenar las cuotas con estos candidatos.")
""")

md("### 5E. Duplicados")
code(r"""
# Grupos PROVISIONALES de posible fuga (protocolo §6): enlaces CANDIDATOS por respuesta idéntica (solo si tiene >= 4 palabras, para no
# unir preguntas distintas por respuestas como «arí») o por casi duplicado (>= 0,8). No prueban equivalencia semántica: la confirma un revisor.
padre = {i: i for i in vig["id"]}
def raiz(x):
    while padre[x] != x: padre[x] = padre[padre[x]]; x = padre[x]
    return x
def unir(a, b): padre[raiz(a)] = raiz(b)
ENLACES = []
k_resp_de = dict(zip(vig["id"], vig["k_resp"]))
for ids in rep_resp[rep_resp.map(len) > 1]:
    if len(k_resp_de[ids[0]].split()) < 4: continue                   # respuesta trivial: no se enlaza
    for x in ids[1:]: unir(x, ids[0]); ENLACES.append((ids[0], x, 1.0, "respuesta idéntica"))
for a, b, jac in pares_casi: unir(a, b); ENLACES.append((a, b, jac, "casi duplicado (MinHash >= 0,8)"))
for a, b, jac in pares_dudosos: ENLACES.append((a, b, jac, "similitud dudosa (0,5-0,8); no se une"))
_q = vig.set_index("id")
equiv = pd.DataFrame(ENLACES, columns=["id_a", "id_b", "similitud", "tipo_indicio"])
for lado in ["a", "b"]:
    equiv[f"pregunta_{lado}"] = equiv[f"id_{lado}"].map(_q["pregunta_normalizada"]); equiv[f"respuesta_{lado}"] = equiv[f"id_{lado}"].map(_q["respuesta_breve_propuesta"])
    equiv[f"particion_origen_{lado}"] = equiv[f"id_{lado}"].map(_q["split"])
equiv["misma_intencion (si/no/duda)"] = ""; equiv["justificacion_revisor"] = ""; equiv["revisor_id"] = ""
equiv.to_csv(RUTAS["procesados"] / "equivalencias_candidatas.csv", index=False, encoding="utf-8-sig")
grupos = {r_: f"gsp-{n:05d}" for n, r_ in enumerate(sorted({raiz(i) for i in vig["id"]}))}
vig["grupo_semantico_provisional"] = vig["id"].map(lambda i: grupos[raiz(i)])
tam = vig["grupo_semantico_provisional"].value_counts()
cruzan = vig.groupby("grupo_semantico_provisional")["split"].nunique()
dud = pd.DataFrame(pares_dudosos, columns=["id_a", "id_b", "similitud"]).sort_values("similitud", ascending=False)
dud = dud.merge(vig[["id", "respuesta_breve_propuesta"]].rename(columns={"id": "id_a", "respuesta_breve_propuesta": "respuesta_a"}), on="id_a") \
         .merge(vig[["id", "respuesta_breve_propuesta"]].rename(columns={"id": "id_b", "respuesta_breve_propuesta": "respuesta_b"}), on="id_b")
dud.to_csv(RUTAS["procesados"] / "pares_dudosos_para_revision.csv", index=False, encoding="utf-8")
dup_fuente = pd.DataFrame(RESUMEN_CAPTURA).set_index("fuente")[["filas", "duplicados (texto)"]]
dup_fuente["% duplicados"] = (100 * dup_fuente["duplicados (texto)"] / dup_fuente["filas"]).round(1)
tabla(dup_fuente, "5E_duplicados_por_fuente"); display(dup_fuente)
resumen_dup = pd.DataFrame({"valor": [len(excl), int(tiene(vig["alertas"], "B3 respuesta repetida").sum()), len(pares_casi), len(dud),
                                      len(tam), int((tam > 1).sum()), int((cruzan > 1).sum())]},
                           index=["duplicados exactos del par (excluidos)", "candidatos con respuesta repetida", "pares casi duplicados (≥ 0,8)",
                                  "pares dudosos (0,5–0,8) para revisión", "grupos semánticos provisionales", "grupos con más de un candidato",
                                  "grupos que cruzan particiones originales (posible fuga, sin confirmar)"])
tabla(resumen_dup, "5E_resumen_duplicados"); display(resumen_dup)
print("Ejemplos dudosos que requieren revisión humana:"); display(dud.head(4)[["similitud", "respuesta_a", "respuesta_b"]])
""")
code(r"""
conj = {f: set(g["clave"]) for f, g in viva.groupby("fuente")}
nombres = ["MURI-IT"] + sorted(n for n in conj if n != "MURI-IT")
sol = pd.DataFrame([[pct(len(conj[a] & conj[b]), len(conj[a])) if a != b else np.nan for b in nombres] for a in nombres], index=nombres, columns=nombres)
tabla(sol.round(1), "5E_matriz_solapamiento")
sol_abs = pd.DataFrame([(a, b, len(conj[a]), len(conj[b]), len(conj[a] & conj[b]), round(pct(len(conj[a] & conj[b]), len(conj[a])), 2))
                        for a in nombres for b in nombres if a != b],
                       columns=["fuente_a", "fuente_b", "n_unicos_a", "n_unicos_b", "n_interseccion", "porcentaje_a_en_b"])
tabla(sol_abs, "05_solapamiento", index=False)
sol.index = [f"{f} (n = {num(len(conj[f]))})" for f in sol.index]
plt.figure(figsize=(12, 9)); sns.heatmap(sol, annot=True, fmt=".0f", cmap="Oranges", vmin=0, vmax=100, linewidths=.5, cbar_kws={"label": "% de la fila presente en la columna"})
plt.title("Solapamiento exacto entre fuentes (fila: % de sus textos únicos presentes en la columna)"); plt.xlabel(""); plt.ylabel(""); guardar("5E_matriz_solapamiento")
a, b = np.unravel_index(np.nanargmax(sol.values), sol.shape)
fila_muri = sol.iloc[0]
md_(f"**7. Interpretación.** *Qué representa:* la celda fila-columna es el % de textos únicos de la **fila** presentes en la **columna** (no es simétrica ni semántica). "
    f"*Hallazgo:* el mayor solapamiento es de **{sol.index[a]}** dentro de **{sol.columns[b]}** ({num(sol.iloc[a, b], 0)} %); el {num(fila_muri.max(), 0)} % "
    f"de las respuestas de MURI-IT aparece en **{fila_muri.idxmax()}**. En MURI-IT, {int((cruzan > 1).sum())} grupos provisionales cruzan sus particiones originales. "
    "*Decisión:* tratarlos como **posible fuga** hasta su revisión y no usar las particiones originales de MURI-IT. "
    "*Límite:* solapamiento exacto no es equivalencia semántica; conteos absolutos en `05_solapamiento.csv`.")
""")

md("### 5F. Tokenización preliminar")
code(r"""
iguales = all((vig[f"tok_{c}_Qwen2.5"] == vig[f"tok_{c}_Qwen3"]).all() for c in ["preg", "resp"])
tk = pd.DataFrame({k: {"tokens por pregunta (mediana)": vig[f"tok_preg_{k}"].median(), "tokens por respuesta breve (mediana)": vig[f"tok_resp_{k}"].median(),
                       "sobrecarga de la plantilla (mediana)": vig[f"sobrecarga_{k}"].median(),
                       "% respuestas de referencia > 64 tokens": round(pct((vig[f"tok_resp_{k}"] > 64).sum(), len(vig)), 1),
                       "% conversaciones completas > 256 tokens": round(pct((vig[f"tok_chat_{k}"] > 256).sum(), len(vig)), 1),
                       "tokens por carácter (respuesta)": round(vig[f"tok_resp_{k}"].sum() / vig["respuesta_breve_propuesta"].str.len().sum(), 3),
                       "tokens por palabra (respuesta)": round(vig[f"tok_resp_{k}"].sum() / vig["respuesta_breve_propuesta"].map(lambda t: max(1, len(palabras(t)))).sum(), 2)}
                   for k in tok})
tabla(tk, "5F_tokenizacion_candidatos"); display(tk)
pctl = pd.DataFrame({f"{c} ({k})": vig[f"tok_{c}_{k}"].quantile([.5, .9, .95, .99]).tolist() + [vig[f"tok_{c}_{k}"].max()]
                     for k in tok for c in ["preg", "resp", "chat"]}, index=["p50", "p90", "p95", "p99", "máximo"]).T
tabla(pctl, "12_tokenizacion"); display(pctl)
fig, ax = plt.subplots(1, 3, figsize=(19, 4.6))
sns.histplot(vig["tok_resp_Qwen2.5"], bins=50, ax=ax[0], color="#4C72B0"); ax[0].axvline(64, color="crimson", ls="--", label="64 tokens"); ax[0].legend()
ax[0].set_title(f"Tokens de la respuesta de referencia (n = {num(len(vig))})"); ax[0].set_xlabel("tokens (Qwen2.5)"); ax[0].set_ylabel("candidatos")
sns.histplot(vig["tok_chat_Qwen3"], bins=50, ax=ax[1], color="#55A868"); ax[1].axvline(256, color="crimson", ls="--", label="256 tokens"); ax[1].legend()
ax[1].set_title(f"Conversación completa con plantilla (n = {num(len(vig))})"); ax[1].set_xlabel("tokens (Qwen3, sin razonamiento)"); ax[1].set_ylabel("candidatos")
sb = pd.Series({k: vig[f"sobrecarga_{k}"].median() for k in tok})
sb.plot.bar(ax=ax[2], color=["#4C72B0", "#55A868"], rot=0)
for i, (k, v) in enumerate(sb.items()):
    ax[2].text(i, v + .5, f"{num(v)} tokens\n({vig[f'sobrecarga_{k}'].nunique()} valor(es) distinto(s))", ha="center", fontsize=9)
ax[2].set_title(f"Sobrecarga: plantilla + instrucción explícita (mediana; n = {num(len(vig))})"); ax[2].set_ylabel("tokens"); ax[2].set_ylim(0, sb.max() * 1.35)
guardar("5F_tokenizacion")
md_(f"**7. Interpretación:** ¿los dos tokenizadores dan los mismos tokens en preguntas y respuestas? **{'sí' if iguales else 'no'}**. "
    f"Solo cambia la sobrecarga de la plantilla (mediana {num(tk.loc['sobrecarga de la plantilla (mediana)', 'Qwen2.5'], 0)} tokens en Qwen2.5 frente a "
    f"{num(tk.loc['sobrecarga de la plantilla (mediana)', 'Qwen3'], 0)} en Qwen3), medida con la **misma instrucción de sistema explícita** en ambos "
    "(así Qwen2.5 no inserta su mensaje por defecto); la diferencia restante viene de la plantilla oficial (Qwen3 con el razonamiento desactivado agrega un "
    "bloque `<think></think>` vacío). "
    f"El {num(tk.loc['% respuestas de referencia > 64 tokens', 'Qwen2.5'], 0)} % de las respuestas **de referencia** supera 64 tokens y el "
    f"{num(tk.loc['% conversaciones completas > 256 tokens', 'Qwen3'], 0)} % de las conversaciones completas supera 256. "
    "*Decisión:* revisar la edición humana hacia 1-2 oraciones; **no** truncar ni excluir automáticamente. *Límite:* son tokens de **referencia**, "
    "no tokens generados, y la instrucción es provisional: se recalculará con el prompt final y el corpus piloto.")
""")
code(r"""
# Por fuente y por variedad documentada; ejemplos reales de fragmentación
viva["tokens"] = n_tokens("Qwen2.5", viva["texto_normalizado"])
viva["tokens por palabra"] = viva["tokens"] / viva["texto_normalizado"].map(lambda t: max(1, len(palabras(t))))
viva["tokens por carácter"] = viva["tokens"] / viva["texto_normalizado"].str.len().clip(lower=1)
tf = viva.groupby("fuente")[["tokens", "tokens por palabra", "tokens por carácter"]].median().round(3).sort_values("tokens por palabra")
tabla(tf, "5F_tokens_por_fuente"); display(tf)
pals = pd.DataFrame([(DOC[f][0], DOC[f][1], w) for f, t in zip(dv["fuente"], dv["texto_normalizado"]) for w in palabras(t) if len(w) > 2], columns=["variedad", "comparación", "palabra"])
pals["tokens"] = n_tokens("Qwen2.5", " " + pals["palabra"])
fr = pals.groupby(["comparación", "variedad"]).agg(palabras=("palabra", "size"), tokens_por_palabra=("tokens", "median"),
                                                   pct_5_o_mas=("tokens", lambda s: round(pct((s >= 5).sum(), len(s)), 1)))
tabla(fr, "5F_fragmentacion_por_variedad"); display(fr)
g = pals[pals["comparación"] == "lecturas MINEDU 2019"]
a_, b_ = g.loc[g["variedad"] == "chanka", "tokens"], g.loc[g["variedad"] == "collao", "tokens"]
u, p = stats.mannwhitneyu(a_, b_); rb = 1 - 2 * u / (len(a_) * len(b_))
top = pals.sort_values("tokens", ascending=False).drop_duplicates("palabra").groupby("variedad").head(3).copy()
top["cortes del tokenizador"] = [" | ".join(x.replace("Ġ", "") for x in tok["Qwen2.5"].encode(" " + w, add_special_tokens=False).tokens) for w in top["palabra"]]
display(top[["variedad", "palabra", "tokens", "cortes del tokenizador"]])
md_(f"**7. Interpretación:** en el mismo género (lecturas MINEDU 2019), las palabras chanka se parten en una mediana de "
    f"{num(fr.loc[('lecturas MINEDU 2019', 'chanka'), 'tokens_por_palabra'], 0)} tokens y las collao, en {num(fr.loc[('lecturas MINEDU 2019', 'collao'), 'tokens_por_palabra'], 0)}; "
    f"el {num(fr.loc[('lecturas MINEDU 2019', 'chanka'), 'pct_5_o_mas'], 0)} % y el {num(fr.loc[('lecturas MINEDU 2019', 'collao'), 'pct_5_o_mas'], 0)} % se parten en 5 o más. "
    f"Mann-Whitney da p = {p:.2g} y un rango biserial de {num(rb, 2)} (efecto **{efecto(rb)}**). " +
    ("Aunque el p-valor sea pequeño por el gran número de palabras, la diferencia práctica es mínima. " if efecto(rb) == "trivial" else
     "Parte de la diferencia puede deberse a la **ortografía**: el apóstrofo y las aspiradas del collao se cortan aparte. ") +
    "Con una sola fuente collao, la diferencia **no puede atribuirse** solo al tokenizador. "
    "Los cortes mostrados son ilustrativos: **no se midió la segmentación morfológica**, porque no existe una referencia morfológica validada.")
""")

md(r"""
### 5G. Diagnóstico del tokenizador (sustituye las correlaciones)

Las matrices de Pearson/Spearman, las nueve cajas y la comparación «sin alertas / con alertas» **se retiraron** (protocolo §12 y §14): no existe una variable
objetivo predictiva en la preetapa, casi todas las relaciones eran mecánicas (longitud y tokens derivan del mismo texto) y el grupo «sin alertas» se construía
con las mismas reglas que se comparaban. Se conserva un único diagnóstico útil para la decisión técnica: si las palabras largas se fragmentan más.
""")
code(r"""
dg = pd.DataFrame({"largo medio de palabra (letras)": vig["respuesta_breve_propuesta"].map(lambda t: np.mean([len(w) for w in palabras(t)]) if palabras(t) else np.nan),
                   "tokens por palabra": vig["tok_resp_Qwen2.5"] / vig["respuesta_breve_propuesta"].map(lambda t: max(1, len(palabras(t))))}).dropna()
rho, p_rho = stats.spearmanr(dg.iloc[:, 0], dg.iloc[:, 1])
uno = dg.loc[dg.index.intersection(vig.drop_duplicates("grupo_semantico_provisional").index)]
rho1, _ = stats.spearmanr(uno.iloc[:, 0], uno.iloc[:, 1])
plt.figure(figsize=(7.5, 5)); sns.scatterplot(data=dg, x=dg.columns[0], y=dg.columns[1], s=10, alpha=.3)
plt.title(f"Largo de palabra ↔ tokens por palabra (Qwen2.5)\nρ = {num(rho, 2)} ({efecto(rho)}); n = {num(len(dg))} respuestas"); guardar("5G_dispersion")
tabla(pd.DataFrame({"ρ todos": [round(rho, 2)], f"ρ un candidato por grupo (n = {len(uno)})": [round(rho1, 2)]}), "5G_diagnostico_tokenizador", index=False)
md_(f"**7. Interpretación.** *Qué representa:* relación entre el largo de las palabras y su fragmentación en tokens. *Hallazgo:* ρ = {num(rho, 2)} ({efecto(rho)}), "
    f"y {num(rho1, 2)} con un candidato por grupo provisional. *Decisión:* la fragmentación de palabras largas (aglutinación) es un costo de secuencia que se "
    "evaluará otra vez en el piloto. *Límite:* no mide comprensión ni calidad lingüística; con miles de observaciones importa la magnitud, no el p-valor.")
""")

md(r"""
### H. Aplicación de criterios de los antecedentes a los candidatos
Se aplican en cadena, **solo para medir** cuántos candidatos cumplirían cada criterio. No excluye registros ni selecciona el corpus: eso corresponde a los hablantes.
Los antecedentes motivan el tipo de control; los umbrales son los de este cuaderno y no los de esos estudios.
""")
code(r"""
al = vig["alertas"].fillna("")
cotidianos = ["Actividades cotidianas", "Alimentos y actividades domésticas", "Familia y convivencia",
              "Situaciones de la comunidad", "Saludos y relaciones sociales"]
criterios = [
    ("Candidatos vigentes", "—", pd.Series(True, index=vig.index)),
    ("Sin restos web o marcado (B9)", "Köksal et al. (2025)", ~al.str.contains("B9 ")),
    ("Sin indicios de otro idioma (B1)", "García Gilabert et al. (2024)", ~al.str.contains("B1 ")),
    ("Dentro del límite de tokens (B7, B8)", "García Gilabert et al. (2024)", ~al.str.contains("B7 |B8 ")),
    ("Sin casi duplicados ni plantillas (B4, B5)", "García Gilabert et al. (2024)", ~al.str.contains("B4 |B5 ")),
    ("Sin ninguna otra alerta", "Plan de tesis", al == ""),
    ("Dominio cotidiano propuesto", "Plan de tesis", vig["dominio_propuesto"].isin(cotidianos)),
]
quedan, filas_h = pd.Series(True, index=vig.index), []
for criterio, origen, cumple in criterios:
    quedan &= cumple
    filas_h.append((criterio, origen, int(quedan.sum()), round(100 * quedan.sum() / len(vig), 1)))
embudo_h = pd.DataFrame(filas_h, columns=["criterio acumulado", "motivado por", "candidatos que quedan", "% del total"])
display(embudo_h)
ejemplos_h = vig.loc[quedan, ["id", "pregunta_normalizada", "respuesta_breve_propuesta", "dominio_propuesto"]]
print("Cumplen todos los criterios:", len(ejemplos_h), "(pendientes de revisión humana)")
display(ejemplos_h)
""")

# =============================================================================  6. BANCO E INVENTARIO PROCESADO
seccion("## 6. Banco de candidatos, inventario procesado y plantilla de revisión",
        "Exportar, por separado y con trazabilidad completa, los candidatos de pregunta-respuesta, los textos auxiliares de todas las fuentes y el registro de recursos, junto con una plantilla para hablantes.",
        "Es el insumo del objetivo específico 1 (corpus validado). Usa los campos de la plantilla de registro del corpus (Anexo D del plan).",
        "Ningún registro está aprobado: todos quedan **pendientes de revisión**. Esto es un **banco**, no un corpus validado ni particiones de la tesis; esos se crean después de la revisión, el consentimiento y la congelación.",
        "`datasets/banco_candidatos/` y `datasets/procesados/` (ver el manifiesto de salidas al final de esta sección)")
code(r"""
hist = registro_t.groupby("id")["motivo"].apply(lambda s: "; ".join(dict.fromkeys(s)))
qa = pd.DataFrame({
    "id": cand["id"], "id_origen": cand["id_origen"], "particion_origen": cand["split"],
    "pregunta_original": cand["pregunta_original"], "respuesta_original": cand["respuesta_original"],
    "pregunta_normalizada": cand["pregunta_normalizada"], "respuesta_normalizada": cand["respuesta_normalizada"],
    "respuesta_breve_propuesta": cand["respuesta_breve_propuesta"],
    "fuente": "MURI-IT (" + cand["subdataset_name"] + ")", "url": REGISTRO.set_index("id").loc["muri", "url"], "licencia": "Apache-2.0",
    "tipo_procedencia": "sintética (pregunta generada por instrucción inversa) + nativa web (respuesta)",
    "variedad_declarada": "pendiente (la fuente solo indica 'que')",
    "source_id": "muri", "doc_origin_id": "no documentado por la fuente",
    "license_status": REGISTRO.set_index("id").loc["muri", "permiso"],
})
qa = qa.merge(vig[["id", "variedad_indicio", "dominio_propuesto", "dominio_confianza", "dominio_terminos", "intención_propuesta", "alertas",
                   "detalle_alertas", "grupo_semantico_provisional", "segmento_pie_web"]], on="id", how="left")
qa["variedad_confirmada"] = ""; qa["dominio_confirmado"] = ""; qa["grupo_final"] = ""
qa["estado_revision"] = np.where(cand["excluido"].values, "excluido", "pendiente_revision")
qa["justificacion_exclusion"] = cand["justificación_exclusión"].values; qa["ids_duplicados"] = cand["ids_duplicados"].values
qa["historial_transformaciones"] = qa["id"].map(hist).fillna("sin cambios")
qa["particion_tesis"] = "sin_asignar"; qa["version_banco"] = "0.1"
qa.to_parquet(RUTAS["banco"] / "candidatos_qa.parquet", index=False); qa.to_csv(RUTAS["banco"] / "candidatos_qa.csv", index=False, encoding="utf-8")
auxb = aux.merge(proc[["fuentes", "n_fuentes"]], left_on="clave", right_index=True, how="left")
auxb = auxb.assign(categoria="auxiliar", estado=np.where(auxb["excluido"], "excluido", "auxiliar_sin_revisar"))[
    ["uid", "fuente", "id_origen", "texto_original", "texto_normalizado", "categoria", "estado", "justificación_exclusión", "detalle_alertas", "fuentes", "n_fuentes"]]
auxb.to_parquet(RUTAS["banco"] / "textos_auxiliares.parquet", index=False)
plant = qa.loc[qa["estado_revision"] == "pendiente_revision",
              ["id", "source_id", "id_origen", "doc_origin_id", "license_status", "grupo_semantico_provisional", "pregunta_original", "respuesta_original",
               "pregunta_normalizada", "respuesta_breve_propuesta", "variedad_declarada", "variedad_indicio", "dominio_propuesto", "dominio_confianza",
               "intención_propuesta", "alertas"]].copy()
# Muestra de control: candidatos SIN alertas elegidos al azar para estimar falsos negativos de las heurísticas (no solo revisar los difíciles)
sin_al = plant.index[plant["alertas"].fillna("") == ""]
control = set(pd.Series(sin_al).sample(min(100, len(sin_al)), random_state=SEMILLA))
plant["muestra_control_sin_alertas"] = np.where(plant.index.isin(control), "si", "no")
# Prioridad de revisión (protocolo §5.2): privacidad/permiso > técnica > duplicación > contenido
def prioridad(a):
    a = a or ""
    return 1 if "B10" in a else 2 if ("B11" in a or "B9" in a or "B12" in a) else 3 if any(c in a for c in ["B3", "B4", "B5"]) else 4
plant["prioridad_revision"] = plant["alertas"].map(prioridad)
for c in ["revisor_id", "second_reviewer_id", "consent_id", "variedad_confirmada (chanka/collao/otra/no_determinable)", "comprensibilidad (0-2)",
          "pertinencia (0-2)", "correccion_linguistica (0-2)", "adecuacion_variedad (0-2)", "naturalidad (0-2)", "ambiguedad (si/no)",
          "excluido_por_alcance (si/no)", "dominio_confirmado", "intencion_confirmada", "grupo_semantico_confirmado", "pregunta_corregida",
          "respuesta_corregida", "decision (aprobar/corregir/rechazar)", "razon_decision", "observaciones", "fecha_revision", "dataset_version"]:
    plant[c] = ""
plant.to_csv(RUTAS["banco"] / "plantilla_revision_hablantes.csv", index=False, encoding="utf-8-sig")
display(qa["estado_revision"].value_counts().to_frame("candidatos"))
display(plant["prioridad_revision"].value_counts().sort_index().rename("candidatos por prioridad (1 = privacidad)").to_frame())
print(f"Muestra de control sin alertas: {len(control)} candidatos marcados en 'muestra_control_sin_alertas'.")
""")
code(r"""
# Calibración de alertas (manual §22.1 Tabla 3 y §33): muestra estratificada por código, con semilla, para medir verdaderos/falsos positivos.
# Los campos de veredicto quedan VACÍOS: los completa un revisor; no se extrapola precisión sin esa revisión.
N_POR_CODIGO = 10
muestras = []
for c in CODIGOS:
    sub = alertas_largo[alertas_largo["codigo"] == c].drop_duplicates("record_id")
    if len(sub): muestras.append(sub.sample(min(N_POR_CODIGO, len(sub)), random_state=SEMILLA))
calib = pd.concat(muestras, ignore_index=True)[["record_id", "codigo", "severidad", "campo", "evidencia"]]
calib = calib.merge(vig[["id", "pregunta_normalizada", "respuesta_breve_propuesta"]], left_on="record_id", right_on="id", how="left").drop(columns="id")
for c in ["revisor_id", "veredicto (verdadero_problema/falso_positivo/no_determinable)", "motivo", "fecha_revision"]:
    calib[c] = ""
calib.to_csv(RUTAS["banco"] / "muestra_calibracion_alertas.csv", index=False, encoding="utf-8-sig")
muestreo = pd.DataFrame({"candidatos marcados": frec_al.iloc[:, 0], "en la muestra": calib["codigo"].value_counts().reindex(CODIGOS, fill_value=0),
                         "revisados": 0, "verdaderos problemas": "pendiente", "falsos positivos": "pendiente", "no determinables": "pendiente"})
tabla(muestreo, "04_muestreo_alertas"); display(muestreo)
md_(f"**7. Interpretación.** *Qué representa:* una muestra reproducible de hasta {N_POR_CODIGO} candidatos por regla (semilla {SEMILLA}), más los "
    f"{len(control)} candidatos sin alertas de la plantilla. *Hallazgo:* {len(calib)} casos listos para calibrar; **0 revisados**. *Decisión:* conservar, ajustar "
    "o retirar cada regla según su tasa de falsos positivos, editando las regex solo con esta muestra de desarrollo. *Límite:* hasta revisarla, ninguna tasa "
    "de alerta indica cuántos textos tienen problemas reales.")
""")
code(r"""
# T7 · Estado de los candidatos por subfuente y tipo de contenido propuesto (manual §30). Hoy todo es 'pendiente' o 'excluido'.
ESTADOS = ["pendiente_revision", "corregir", "aprobado", "rechazado", "excluido"]
t7 = qa.merge(vig[["id", "tipo_contenido"]], on="id", how="left").fillna({"tipo_contenido": "— (excluido)"})
t7 = pd.crosstab([t7["fuente"], t7["tipo_contenido"]], t7["estado_revision"]).reindex(columns=ESTADOS, fill_value=0)
t7["total"] = t7.sum(axis=1)
tabla(t7, "06_estado_candidatos"); display(t7)

# Fase POSTERIOR (manual §24.2, §26): carpetas, control de fuga y cobertura validada. Si no hay aprobados, se informa PENDIENTE, nunca una figura con n = 0.
for k, txt in [("validado", "SOLO registros aprobados por hablantes, versionados (09_corpus_aprobado.parquet). Vacío hasta la revisión."),
               ("particiones", "Piloto, train, validación y prueba final construidos por grupo semántico confirmado (10_split_manifest.csv). "
                               "La prueba final se congela con hash y no se usa para elegir modelo, prompt ni hiperparámetros.")]:
    (RUTAS[k] / "README.md").write_text(f"# {k}\n\n{txt}\n", encoding="utf-8")
SPLITS = ["piloto", "train", "val", "test"]
def matriz_fuga(corpus, col_grupo="grupo_semantico_confirmado", col_split="split_tesis"):
    # Grupos compartidos entre particiones; fuera de la diagonal debe ser 0. No se ejecuta si hay grupos sin confirmar.
    assert corpus[col_grupo].notna().all() and corpus[col_grupo].ne("").all(), "hay registros sin grupo semántico confirmado"
    g = {s: set(corpus.loc[corpus[col_split].eq(s), col_grupo]) for s in SPLITS}
    m = pd.DataFrame([[len(g[a] & g[b]) for b in SPLITS] for a in SPLITS], index=SPLITS, columns=SPLITS)
    assert (m.to_numpy()[~np.eye(len(SPLITS), dtype=bool)] == 0).all(), "FUGA de grupos entre particiones"
    return m
aprob = qa[qa["estado_revision"].eq("aprobado")]
if aprob.empty:
    estado_post = pd.DataFrame([("Cobertura variedad_confirmada × dominio_confirmado", "PENDIENTE", "0 pares aprobados"),
                                ("Matriz de fuga 4×4 (piloto/train/val/test)", "PENDIENTE", "sin grupos confirmados ni particiones"),
                                ("Prueba final congelada (hash)", "PENDIENTE", "no existe todavía")], columns=["salida", "estado", "motivo"])
else:
    estado_post = pd.DataFrame([("Cobertura variedad_confirmada × dominio_confirmado", "CALCULADA", f"{len(aprob)} aprobados")], columns=["salida", "estado", "motivo"])
    tabla(pd.crosstab(aprob["variedad_confirmada"], aprob["dominio_confirmado"]), "08_cobertura_validada")
tabla(estado_post, "06_salidas_post_validacion", index=False); display(estado_post)
""")
code(r"""
# INVENTARIO PROCESADO de TODAS las fuentes (no es un corpus de entrenamiento ni particiones finales)
vig.drop(columns=["k_preg", "k_resp", "k_par"]).to_parquet(RUTAS["procesados"] / "candidatos_qa_vigentes.parquet", index=False)
aux_vig = auxb[auxb["estado"] != "excluido"]
aux_vig.to_parquet(RUTAS["procesados"] / "textos_auxiliares_vigentes.parquet", index=False)

# ARCHIVO COMPLETO: todas las filas de todas las fuentes (incluidas las excluidas) en una sola tabla.
# Es un INVENTARIO trazable, NO un dataset de entrenamiento: la columna 'categoria' separa los pares de los textos auxiliares.
LICENCIA_FUENTE = {k: REGISTRO.set_index("id").loc[v, "licencia"] for k, v in REGID.items()}
completo = pd.concat([
    pd.DataFrame({"id": qa["id"], "fuente": "MURI-IT", "subfuente": qa["fuente"], "id_origen": qa["id_origen"],
                  "categoria": "qa_candidato", "pregunta_original": qa["pregunta_original"], "texto_original": qa["respuesta_original"],
                  "pregunta_normalizada": qa["pregunta_normalizada"], "texto_normalizado": qa["respuesta_breve_propuesta"],
                  "estado": qa["estado_revision"], "justificacion_exclusion": qa["justificacion_exclusion"],
                  "alertas": qa["detalle_alertas"].fillna(""), "licencia": qa["licencia"], "otras_fuentes_con_el_mismo_texto": ""}),
    pd.DataFrame({"id": auxb["uid"], "fuente": auxb["fuente"].str.split(":").str[0], "subfuente": auxb["fuente"], "id_origen": auxb["id_origen"],
                  "categoria": "auxiliar", "pregunta_original": "", "texto_original": auxb["texto_original"], "pregunta_normalizada": "",
                  "texto_normalizado": auxb["texto_normalizado"], "estado": auxb["estado"], "justificacion_exclusion": auxb["justificación_exclusión"],
                  "alertas": auxb["detalle_alertas"].fillna(""),
                  "licencia": auxb["fuente"].str.split(":").str[0].map(LICENCIA_FUENTE),
                  "otras_fuentes_con_el_mismo_texto": auxb["fuentes"].fillna("")}),
], ignore_index=True)
completo.to_parquet(RUTAS["procesados"] / "datos_completos_todas_las_fuentes.parquet", index=False)
completo.to_csv(RUTAS["procesados"] / "datos_completos_todas_las_fuentes.csv", index=False, encoding="utf-8-sig")
resumen_completo = completo.groupby(["fuente", "subfuente", "categoria", "estado"]).size().rename("filas").reset_index()
tabla(resumen_completo, "06_datos_completos_resumen", index=False)
print(f"Archivo completo: {num(len(completo))} filas de {completo['subfuente'].nunique()} fuentes ->",
      rel(RUTAS["procesados"] / "datos_completos_todas_las_fuentes.csv"), "(y .parquet)")
display(completo.groupby(["fuente", "categoria"])["estado"].value_counts().unstack(fill_value=0))
por_fuente =pd.concat([aux_vig["fuente"].value_counts(), pd.Series({"MURI-IT (pares)": len(vig)})]).rename("filas exportadas").to_frame()
por_fuente["con alertas"] = [int((aux_vig.loc[aux_vig["fuente"] == f, "detalle_alertas"] != "").sum()) if f != "MURI-IT (pares)" else int((vig["n_alertas"] > 0).sum())
                             for f in por_fuente.index]
tabla(por_fuente, "06_datos_finales_por_fuente"); display(por_fuente)
(RUTAS["banco"] / "README.md").write_text('''# Banco de candidatos (preetapa de datos)

Generado por `datasets/eda/Limpieza_Exploracion_MURI_IT.ipynb`. **Ningún registro está validado por hablantes.**

| Archivo | Qué contiene |
|---|---|
| `candidatos_qa.parquet` / `.csv` | Pares pregunta-respuesta candidatos (MURI-IT): textos originales, normalizados, propuesta breve, alertas con justificación, grupo semántico provisional, historial de transformaciones y estado (`pendiente_revision` o `excluido`). |
| `textos_auxiliares.parquet` | Textos de apoyo (Llamacha, AmericasNLP, AmericasNLI, RosettIA). **No** son pares pregunta-respuesta. Conservan todas sus procedencias (`fuentes`). |
| `recursos.csv` | Registro de todos los recursos: candidatos, auxiliares, normativos, descartados y no disponibles. |
| `plantilla_revision_hablantes.csv` | Formulario para hablantes competentes: una fila por candidato pendiente y campos de revisión vacíos. |

## Instrucciones para revisores
1. Revise solo la variedad que domina (chanka o collao) y anote su código de revisor (seudónimo) en `revisor_id`.
2. Complete `variedad_confirmada`; si no puede determinarla, escriba `no_determinable`.
3. Puntúe de 0 a 2: comprensibilidad, pertinencia, corrección lingüística, adecuación a la variedad y naturalidad.
4. Si corrige, escriba el texto nuevo en `pregunta_corregida` o `respuesta_corregida` y no borre el original.
5. Decisión: `aprobar`, `corregir` o `rechazar`, con observaciones.
6. Confirme o cambie el grupo semántico: las paráfrasis y las versiones chanka y collao de la misma pregunta van en el mismo grupo.

Las alertas automáticas son ayudas, no decisiones. Antes de la revisión se requiere consentimiento informado y, si corresponde, autorización ética institucional.
''', encoding="utf-8")
def filas_de(p):
    if p.suffix == ".parquet": return pd.read_parquet(p).shape[0]
    if p.suffix == ".csv": return len(pd.read_csv(p, usecols=[0], encoding="utf-8-sig"))
    return None
man = [{"archivo": rel(p), "bytes": p.stat().st_size, "filas": filas_de(p), "sha256": sha256(p)}
       for carpeta in ["banco", "procesados"] for p in sorted(RUTAS[carpeta].iterdir())
       if p.is_file() and p.name != "manifiesto_salidas.csv"]
manif = pd.DataFrame(man); manif.to_csv(RUTAS["procesados"] / "manifiesto_salidas.csv", index=False, encoding="utf-8")
display(manif.assign(sha256=manif["sha256"].str[:16] + "…"))
md_(f"**7. Interpretación:** se exportaron **{len(manif)} archivos** (manifiesto: `{rel(RUTAS['procesados'] / 'manifiesto_salidas.csv')}`). "
    f"El inventario procesado incluye **todas** las fuentes: {num(len(vig))} pares candidatos de MURI-IT y {num(len(aux_vig))} textos auxiliares de "
    f"{aux_vig['fuente'].nunique()} fuentes. Hay **{num(len(plant))} candidatos pendientes de revisión**; ninguno está aprobado y la plantilla "
    "para hablantes tiene todos los campos de revisión vacíos.")
""")

# =============================================================================  7. VERIFICACIONES
seccion("## 7. Verificaciones automáticas",
        "Comprobar de forma automática la integridad de lo producido.",
        "Da trazabilidad y evita errores silenciosos antes de cualquier fase posterior.",
        "Las pruebas verifican estructura y coherencia, no calidad lingüística.",
        "`datasets/tests/test_preetapa.py` (también se ejecuta con `python -m pytest datasets/tests`)")
code(r"""
res = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(DS / "tests" / "test_preetapa.py")], cwd=RAIZ,
                     capture_output=True, text=True, env={**os.environ, "PROYECTO_RAIZ": str(RAIZ)})
print(res.stdout[-3000:] or res.stderr[-3000:])
md_("**7. Interpretación:** " + ("**todas las pruebas pasaron.**" if res.returncode == 0 else "**hay pruebas que fallaron: revisar la salida.**"))
RESULTADO_TESTS = {"fecha": FECHA_EJECUCION, "codigo_retorno": res.returncode, "version_reglas": VERSION_REGLAS, "commit": EJECUCION["commit"],
                   "resumen": (res.stdout.strip().splitlines() or [""])[-1]}
(RUTAS["reportes"] / "test_results.json").write_text(json.dumps(RESULTADO_TESTS, ensure_ascii=False, indent=2), encoding="utf-8")
if res.returncode != 0:
    raise RuntimeError("QA-11 falló: pytest devolvió un código distinto de 0. Corregir antes de usar las salidas.")
""")

# =============================================================================  8. CORRESPONDENCIA Y CONCLUSIONES
md("## 8. Correspondencia con el plan y conclusiones")
code(r"""
corresp = pd.DataFrame([
 ("Auditar fuentes (procedencia, licencia, variedad)", "Recursos lingüísticos; Procedimiento, paso 1", "3", "hecho"),
 ("No usar traducciones como respuestas", "Recursos lingüísticos", "3 y 6", "hecho"),
 ("Revisar datos personales", "Gestión de licencias", "4 (alerta B10)", "hecho; con verificación humana pendiente"),
 ("Duplicados exactos y aproximados", "Prevención de contaminación", "4 y 5E", "hecho"),
 ("Deduplicación semántica y revisión manual", "Prevención de contaminación", "5E (grupos provisionales y pares dudosos)", "pendiente: validación por un revisor independiente"),
 ("Evaluación preliminar de tokenización", "Evaluación preliminar de tokenización", "5F", "parcial: falta repetirla con el corpus piloto; sin segmentación morfológica"),
 ("Selección del modelo, criterio 3", "Tabla de selección del modelo", "5F", "hallazgo: ambos tokenizadores dan los mismos tokens"),
 ("Dominios, intención y variedad", "Construcción del corpus; estratificación", "5D", "propuestas automáticas; confirmar con hablantes"),
 ("Corpus de 680 pares validados", "Objetivo específico 1", "5D y 6", "pendiente: 0 validados"),
 ("Particiones por grupo semántico sin fuga", "Prevención de contaminación", "5E", "pendiente: posible fuga en las particiones de MURI-IT; se construirán tras confirmar grupos"),
], columns=["requisito", "sección del plan", "sección del notebook", "estado"])
tabla(corresp, "08_correspondencia_plan", index=False); display(corresp)
n_validados = int((qa["estado_revision"] == "aprobado").sum())
n_perm_pend = int((REGISTRO.loc[REGISTRO["estado"] == "descargado", "permiso"] == "pendiente").sum())
tablero = pd.DataFrame([  # puertas G1-G8 del manual §36.1
 ("G1 · Origen", "Fuentes descargadas e inventario", "APROBADO" if ok else "BLOQUEADO", f"{int(verif['sha256 coincide'].sum())}/{len(verif)} originales con sha256 correcto"),
 ("G2 · Permisos", "Derechos de los textos por fuente", "PENDIENTE" if n_perm_pend else "APROBADO",
  f"{n_perm_pend} fuentes descargadas con derechos pendientes: solo análisis interno, no corpus redistribuible"),
 ("G3 · Limpieza", "Normalización, exclusiones y alertas", "APROBADO", f"reglas versión {VERSION_REGLAS}; idempotencia comprobada; {num(len(alertas_largo))} alertas trazables"),
 ("G4 · Candidatos", "Agrupamiento semántico", "PENDIENTE", f"{int((tam > 1).sum())} grupos provisionales; 0 confirmados; {len(calib)} alertas en muestra de calibración, 0 revisadas"),
 ("G5 · Revisores", "Validación lingüística", "PENDIENTE" if n_validados == 0 else "APROBADO", f"{n_validados} pares validados por hablantes"),
 ("G6 · Separación", "Corpus piloto/train/val/test", "BLOQUEADO", "requiere pares validados, grupos confirmados y permisos; prueba final no congelada"),
 ("G7 · Piloto", "Tokenización y hardware sobre datos autorizados", "FUERA DE ESTA PREETAPA", "la tokenización actual es preliminar (candidatos MURI-IT)"),
 ("G8 · Informe", "Gráficos y pruebas automáticas", "APROBADO" if res.returncode == 0 else "BLOQUEADO",
  f"figuras con n, denominador, decisión y límite; {RESULTADO_TESTS['resumen']}"),
], columns=["puerta", "control", "estado", "evidencia"])
tabla(tablero, "08_tablero_estados", index=False); display(tablero)
md_(f'''### Conclusiones (calculadas)
* **Fuentes:** {len(REGISTRO)} recursos registrados; {int((REGISTRO['estado'] == 'descargado').sum())} conservados y descargados, y el resto descartados, normativos o no disponibles.
* **Limpieza:** de {num(len(cand))} pares de MURI-IT, solo {len(excl)} se excluyeron definitivamente (vacíos o duplicados exactos). Los {num(len(vig))} restantes quedan **pendientes de revisión**, {num(sin)} sin ninguna alerta.
* **Adecuación** (clasificación automática por diccionario, sin validar): {num(pct(enc, len(vig)), 0)} % propuesto como enciclopédico, solo {num(pct(cot, len(vig)), 1)} % con palabras de dominios cotidianos y ninguna variedad declarada. MURI-IT **no** cubre el corpus del plan.
* **Duplicados:** {num(len(multi))} textos aparecen en varias fuentes, con todas sus procedencias conservadas; {int((cruzan > 1).sum())} grupos provisionales cruzan las particiones originales de MURI-IT (**posible fuga**, sin confirmar), por lo que esas particiones no se usan.
* **Tokenización** (con instrucción de sistema explícita y provisional): los dos candidatos tokenizan igual las preguntas y respuestas; el {num(tk.loc['% respuestas de referencia > 64 tokens', 'Qwen2.5'], 0)} % de las respuestas de referencia supera 64 tokens.
* **Datos exportados:** {len(manif)} archivos con sha256, que cubren todas las fuentes.
* **Estado de la preetapa:** {"**preetapa técnica completa; corpus final pendiente**" if n_validados == 0 else "hay pares validados"}. El banco y la plantilla están listos para la revisión de hablantes. **El dataset definitivo NO está listo**: faltan la validación lingüística, los grupos semánticos confirmados, los permisos y las particiones de la tesis.
* **Alcance:** estos resultados describen datos; **no** son resultados de QLoRA ni del rendimiento de ningún modelo.
''')
""")
md(r"""
### Limitaciones y pendientes
* Las alertas, los dominios, la intención y los indicios de variedad son **heurísticas**: pueden fallar y no sustituyen a hablantes.
* Solo hay una fuente collao con procedencia documentada (lecturas MINEDU de Cusco), así que las comparaciones entre variedades son descriptivas.
* No se midió la segmentación morfológica ni se aplicó deduplicación semántica con *embeddings*.
* **Pendientes:** consentimiento y autorización ética; convocar revisores chanka y collao; aplicar la plantilla; validar los grupos semánticos; construir el corpus de preguntas cotidianas; definir las particiones de la tesis.
""")

# =============================================================================  PRESENTACIÓN
# Todo se ejecuta en el mismo orden y genera los mismos archivos; aquí solo se decide qué se muestra.
PORTADA = """# Exploración y limpieza de datos en quechua sureño

**Tesis:** *Efecto de QLoRA en la calidad de respuestas de un modelo de lenguaje compacto en quechua sureño* (chanka `quy` y collao `quz`).

**Pregunta de este cuaderno:** ¿qué datos públicos hay y cuántos podrían servir para preguntas y respuestas cotidianas?

1. Qué datos hay
2. Cómo se limpian
3. Qué problemas tienen
4. Cuántos podrían servir
5. Qué se entrega a los hablantes
6. Conclusión

Aquí **no** se entrena ningún modelo. Las alertas y clasificaciones son automáticas y no sustituyen la revisión de hablantes. El código está plegado; se puede abrir en cada celda."""

# encabezado original -> texto nuevo (None: se quita el encabezado y su código no muestra salida)
SECCIONES = {
    "## 0.": None, "## 1.": None, "## 2.": None,
    "## 3.": "## 1. Qué datos hay\\n\\nFilas capturadas de cada fuente y para qué sirve cada una.",
    "### 3.1": None,
    "### 3.2": None,
    "### 3.3": None,
    "### 3.4": None,
    "### 3.5": None,
    "### 3.6": None,
    "### 3.7": None,
    "### 3.8": "",
    "## 4.": "## 2. Cómo se limpian\\n\\nSe corrigen solo detalles técnicos (Unicode, apóstrofos, espacios). Los problemas dudosos se **marcan**, no se borran.",
    "### 4.1": "",
    "## 5.": "## 3. Qué problemas tienen",
    "### 5A": "### Fuentes y derechos de uso",
    "### 5B": "### Registros y alertas",
    "### 5C": None,
    "### 5D": "### Temas: ¿son preguntas cotidianas?",
    "### 5E": "### Textos repetidos",
    "### 5F": "### Tamaño en tokens",
    "### 5G": None,
    "### H.": "## 4. Cuántos podrían servir\\n\\nSe aplican los criterios uno tras otro, **solo para medir**. No se borra ni se selecciona el corpus: eso corresponde a los hablantes.",
    "## 6.": "## 5. Qué se entrega a los hablantes\\n\\nBanco de candidatos y plantilla de revisión en `datasets/banco_candidatos/`. Ningún par está aprobado.",
    "## 7.": None,
    "## 8.": "## 6. Conclusión",
    "### Limitaciones": "KEEP",
}

antecedentes = next(c for c in C if c.cell_type == "markdown" and c.source.startswith("## Relación con los antecedentes"))
antecedentes.source = antecedentes.source.replace("## Relación con los antecedentes", "### Relación con los antecedentes", 1)

nuevas, oculta, n_banco = [], False, 0
for i, c in enumerate(C):
    if i == 0:
        c.source = PORTADA
        nuevas.append(c)
    elif c is antecedentes:
        continue
    elif c.cell_type == "markdown":
        clave = next((k for k in SECCIONES if c.source.startswith(k)), None)
        if clave is None:
            if not oculta:
                nuevas.append(c)
            continue
        texto = SECCIONES[clave]
        oculta = texto is None or clave == "## 6."
        n_banco = 0
        if clave == "## 6.":
            oculta = False
        if texto:
            if texto != "KEEP":
                c.source = texto.replace("\\n", "\n")
            nuevas.append(c)
        if clave == "### H.":
            nuevas.append(antecedentes)
    else:
        seccion = next((x.source for x in reversed(nuevas) if x.cell_type == "markdown" and x.source.startswith("## ")), "")
        silenciar = oculta
        if seccion.startswith("## 5. Qué se entrega"):
            n_banco += 1
            silenciar = n_banco > 1
        for viejo, nuevo in (("**7. Interpretación.**", "**Qué significa.**"), ("**7. Interpretación:**", "**Qué significa:**"),
                             ("**2. Datos de entrada:**", "**Datos:**")):
            c.source = c.source.replace(viejo, nuevo)
        c.metadata["jupyter"] = {"source_hidden": True}
        c.metadata["cellView"] = "form"
        if silenciar:
            c.source = "%%capture\n" + c.source
        nuevas.append(c)
C = nuevas

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, os.path.join(os.path.dirname(os.path.abspath(__file__)), "Limpieza_Exploracion_MURI_IT.ipynb"))
print("ok")
