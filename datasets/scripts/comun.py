"""Funciones compartidas por auditoria_eda.py y preparar_datos.py.

Todas las reglas lingüísticas aquí son heurísticas de superficie: sirven para
auditar y filtrar ruido, no para identificar la variedad con certeza. Cualquier
etiqueta de variedad derivada de ellas debe tratarse como "no verificada".
"""
import hashlib
import re
import unicodedata

SEMILLA = 20261117

# Revisiones exactas de los tokenizadores (registradas el 17/11/2026).
TOKENIZADORES = {
    "qwen25_05b": ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775"),
    "qwen3_06b": ("Qwen/Qwen3-0.6B", "c1899de289a04d12100db370d81485cdf75e47ca"),
}

# Variantes tipográficas del apóstrofo de las consonantes glotalizadas.
_APOSTROFOS = dict.fromkeys(map(ord, "’‘´`ʼʻ′"), "'")
_CONTROL = re.compile(r"[\u0000-\u0008\u000b-\u001f\u007f-\u009f​-‏﻿]")


def normalizar(texto: str) -> str:
    """NFC, apóstrofo único, sin caracteres de control y espacios colapsados por línea."""
    t = unicodedata.normalize("NFC", texto).translate(_APOSTROFOS)
    t = _CONTROL.sub(" ", t)
    lineas = [re.sub(r"[ \t ]+", " ", l).strip() for l in t.split("\n")]
    return "\n".join(lineas).strip()


def clave(texto: str) -> str:
    """Clave para deduplicación exacta: minúsculas, sin puntuación ni espacios repetidos."""
    t = normalizar(texto).lower()
    t = re.sub(r"[^\w']+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def sha256_archivo(ruta, bloque=1 << 20) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        while True:
            b = f.read(bloque)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


PALABRA = re.compile(r"[a-záéíóúüñ']+", re.IGNORECASE)


def palabras(texto: str):
    return PALABRA.findall(texto.lower())


# --- Ortografía -----------------------------------------------------------
# Alfabeto oficial del quechua sureño (MINEDU): a ch chh ch' h i k kh k' l ll m n ñ
# p ph p' q qh q' r s t th t' u w y. Las letras b c(sin h) d e f g j o v x z y las
# vocales tildadas no pertenecen a él (aparecen en préstamos, nombres o en la
# ortografía pentavocálica antigua).
_NO_QUECHUA = set("bdefgjovxzáéíóúü")


def proporcion_letras_no_quechuas(texto: str) -> float:
    t = texto.lower().replace("ch", "")
    letras = [c for c in t if c.isalpha()]
    if not letras:
        return 0.0
    malas = sum(1 for c in letras if c in _NO_QUECHUA or c == "c")
    return malas / len(letras)


MARCAS_ORTOGRAFIA = {
    # ortografía antigua o hispanizante frente a la oficial
    "plural_cuna_antiguo": re.compile(r"\w+cuna\b"),
    "plural_kuna_oficial": re.compile(r"\w+kuna\b"),
    "hu_mas_vocal_antiguo": re.compile(r"\bhu[aei]"),
    "w_oficial": re.compile(r"\bw[ai]"),
    "qu_c_antiguo": re.compile(r"\b\w*(?:qu[ei]|c[aou])\w*"),
}

# --- Variedad (heurística, no verificada) --------------------------------
# Collao (quz) usa consonantes aspiradas y glotalizadas y el progresivo -sha-;
# chanka (quy) carece de aspiradas/glotalizadas y usa -chka-.
_ASP_GLOT = re.compile(r"(?:chh|ph|th|kh|qh|ch'|p'|t'|k'|q')")
_PROG_CHKA = re.compile(r"\w+chka\w*")
_PROG_SHA = re.compile(r"\w+sha(?:n|nki|ni|nchik|nku|yku|nkichik|sqa)\b")


def rasgos_variedad(texto: str) -> dict:
    t = normalizar(texto).lower()
    return {
        "asp_glot": len(_ASP_GLOT.findall(t)),
        "chka": len(_PROG_CHKA.findall(t)),
        "sha": len(_PROG_SHA.findall(t)),
    }


def variedad_heuristica(texto: str) -> str:
    r = rasgos_variedad(texto)
    collao = r["asp_glot"] > 0 or r["sha"] > 0
    chanka = r["chka"] > 0 and r["asp_glot"] == 0
    if collao and not chanka:
        return "quz?"
    if chanka and not collao:
        return "quy?"
    if collao and chanka:
        return "mixta?"
    return "indeterminada"


# --- Mezcla con español e inglés -----------------------------------------
FUNCIONALES_ES = set(
    "de la el los las y en que por para con del una un es se al como su sus lo "
    "más mas pero este esta son fue ha hay muy sobre entre también desde".split()
)
FUNCIONALES_EN = set(
    "the of and is to in what which are was were describe list how who where "
    "this that with for from by an".split()
)


def proporcion_funcionales(texto: str, conjunto) -> float:
    p = palabras(texto)
    if not p:
        return 0.0
    return sum(1 for w in p if w in conjunto) / len(p)


def parece_no_quechua(texto: str, umbral=0.15) -> bool:
    """True si la proporción de palabras funcionales del español o del inglés es alta."""
    p = palabras(texto)
    if len(p) < 3:
        return False
    es = sum(1 for w in p if w in FUNCIONALES_ES)
    en = sum(1 for w in p if w in FUNCIONALES_EN)
    return (es >= 2 and es / len(p) >= umbral) or (en >= 2 and en / len(p) >= umbral)


# --- Ruido específico de MURI-IT -----------------------------------------
NUMERACION_INICIAL = re.compile(r"^\s*\d{1,3}\s*(?:\.\s*-|\.-|-|\.|\)|:)\s*")
NUMERACION_FINAL = re.compile(r"\s+\d{1,3}\s*\.?\s*$")
# Secciones de pie de artículo de Wikipedia en quechua: se corta desde aquí.
PIE_WIKIPEDIA = re.compile(
    r"\n\s*(?:Pukyukuna|Pukyu|Hawa t'inkikuna|Hawa t'inki|Kaypipas qhaway|"
    r"Kaypas qhaway|Qillqakuna|Willakuna|Referencias|Enlaces externos|Ima tukusqakuna)\b.*",
    re.DOTALL,
)

TEMAS = {
    "geografia_politica": r"distritu|pruwinsya|provincia|suyu|llaqta|munisipyu|kitilli|departamento",
    "hidrografia_relieve": r"\bmayu|qucha|urqu|lamar|wayq'u|pampa",
    "biologia": r"\byura\b|uywa|rikch'a|challwa|pisqu|sach'a|qura\b|kuru\b|genus",
    "calendario_historia": r"\b\d{3,4} wata|killapi|p'unchaypi|watapi",
    "personas": r"paqarisqa|wañusqa|runam?\b|qillqaq|takiq|kamachiq",
}


def tema_heuristico(texto: str) -> str:
    t = texto.lower()
    puntos = {k: len(re.findall(v, t)) for k, v in TEMAS.items()}
    mejor = max(puntos, key=puntos.get)
    return mejor if puntos[mejor] > 0 else "otros"


def cuantiles(valores, qs=(0.5, 0.9, 0.95, 0.99)):
    if not valores:
        return {}
    v = sorted(valores)
    n = len(v)
    out = {"min": v[0], "max": v[-1], "media": round(sum(v) / n, 2)}
    for q in qs:
        out[f"p{int(q * 100)}"] = v[min(n - 1, int(q * (n - 1) + 0.5))]
    return out
