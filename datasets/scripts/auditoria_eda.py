"""Auditoría de las fuentes conservadas en datasets/descargados/.

Uso (desde la raíz del repositorio):
    python datasets/scripts/auditoria_eda.py

Lee datasets/descargados/ sin modificarlo y escribe:
    datasets/reportes/auditoria_eda.md    tabla por fuente + ortografía/variedad + sha256
    datasets/reportes/auditoria_eda.json  los mismos datos en bruto
Usa la librería `tokenizers` directamente (solo tokenizer.json, sin pesos de modelos).
"""
import collections
import glob
import json
import os
import sys

import pandas as pd
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # datasets/
DESC = os.path.join(RAIZ, "descargados")
REP = os.path.join(RAIZ, "reportes")
Q = os.path.join(DESC, "americasnlp2025", "ST1_MachineTranslation", "data", "quechua-spanish")

# (licencia, procedencia, variedad declarada, clase A/B/C/D, uso en el plan)
META = {
    "muri": ("Apache-2.0 (ficha HF)", "Wikipedia y CulturaX/OSCAR; preguntas generadas por instrucción inversa",
             "`que` sin distinguir", "A (con reservas)", "Notebook de limpieza/EDA y prueba técnica; no es corpus de la tesis"),
    "llamacha": ("Apache-2.0 en HF; derechos de cada texto de origen sin documentar",
                 "Llamacha/monolingual-quechua-iic rev. db42e5b", "quechua sureño (declarado)", "B",
                 "Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad"),
    "dev": ("No declarada", "AmericasNLP dev = traducción de XNLI (99,5 % presente en AmericasNLI)",
            "quechua sureño estándar", "B", "Solo control de contaminación"),
    "dict": ("No declarada", "Diccionario MINEDU (quy) + dict_misc (D. Huarcaya)", "quy (declarado)", "B",
             "Léxico de apoyo"),
    "extra": ("No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen",
              "De Gibert et al. (2023): constituciones, FLORES, OPUS, DUDH", "mixta por etiqueta (incluye quh boliviano)",
              "B/D", "Solo referencia; no entrenar con FLORES ni constituciones bolivianas"),
    "nli": ("CC BY-SA 4.0 (ficha HF)", "nala-cub/americas_nli rev. 1f3f4fa; traducción de XNLI", "quy (declarado)",
            "B", "Control de contaminación"),
    "rosettia": ("CC BY 4.0 (ficha HF); la fuente permite reproducir citando",
                 "Manual quechua chanka para la administración de justicia (2014); 79 % ya en dict.quy",
                 "quy (declarado)", "B", "Léxico y fórmulas de saludo; dominio jurídico excluido del plan"),
}


def lineas(ruta):
    with open(ruta, encoding="utf8") as f:
        return [l.rstrip("\n") for l in f]


def fuentes():
    F = {}
    muri = [json.loads(l) for l in open(os.path.join(DESC, "muri_it_quechua.jsonl"), encoding="utf8")]
    F["MURI-IT input"] = ("muri_it_quechua.jsonl", [r["input"] for r in muri], "muri")
    F["MURI-IT output"] = ("muri_it_quechua.jsonl", [r["output"] for r in muri], "muri")
    for p in sorted(glob.glob(os.path.join(DESC, "llamacha_por_fuente", "*.txt"))):
        F["Llamacha/" + os.path.basename(p)[:-4]] = (os.path.relpath(p, DESC), lineas(p), "llamacha")
    F["AmericasNLP dev.quy"] = ("americasnlp2025/.../dev.quy", lineas(os.path.join(Q, "dev.quy")), "dev")
    F["AmericasNLP dict.quy"] = ("americasnlp2025/.../dict.quy", lineas(os.path.join(Q, "dict.quy")), "dict")
    extra = [l.split("\t") for l in lineas(os.path.join(Q, "extra.tsv"))]
    for et in sorted({f[0].strip() for f in extra}):
        F[f"AmericasNLP extra:{et}"] = ("americasnlp2025/.../extra.tsv",
                                        [f[2] for f in extra if len(f) > 2 and f[0].strip() == et], "extra")
    nli = pd.concat(pd.read_parquet(p) for p in glob.glob(os.path.join(DESC, "americas_nli_quy", "quy", "*.parquet")))
    F["AmericasNLI quy"] = ("americas_nli_quy/quy/*.parquet", list(nli["premise"]) + list(nli["hypothesis"]), "nli")
    ros = pd.read_parquet(os.path.join(DESC, "rosettia_chanka", "clean_chanka", "manual_quechua_chanka_parallel_reviewed.parquet"))
    F["RosettIA chanka"] = ("rosettia_chanka/clean_chanka/..._parallel_reviewed.parquet", list(ros["chanka_quechua"]), "rosettia")
    return F


def tokenizadores():
    return {k: Tokenizer.from_file(hf_hub_download(m, "tokenizer.json", revision=r))
            for k, (m, r) in C.TOKENIZADORES.items()}


def perfil(nombre, archivo, textos, meta, tok):
    lic, proc, var, clase, uso = META[meta]
    nv = [C.normalizar(str(t)) for t in textos if str(t).strip()]
    claves = collections.Counter(C.clave(t) for t in nv)
    p = {"fuente": nombre, "archivo": archivo, "filas": len(textos), "vacias": len(textos) - len(nv),
         "dup_exactos": sum(v - 1 for v in claves.values() if v > 1), "licencia": lic, "procedencia": proc,
         "variedad_declarada": var, "clase": clase, "uso": uso}
    if not nv:
        return p
    n = [len(e.ids) for e in tok.encode_batch(nv, add_special_tokens=False)]
    p["tokens"] = C.cuantiles(n)
    p["tok_por_caracter"] = round(sum(n) / sum(map(len, nv)), 3)
    p["tok_por_palabra"] = round(sum(n) / max(1, sum(len(C.palabras(t)) for t in nv)), 2)
    total = "\n".join(nv)
    p["letras_no_quechuas"] = round(C.proporcion_letras_no_quechuas(total), 3)
    p["lineas_es_en"] = round(sum(map(C.parece_no_quechua, nv)) / len(nv), 3)
    p["vocabulario"] = len(set(w for t in nv for w in C.palabras(t)))
    low = total.lower()
    p["ortografia"] = {k: len(r.findall(low)) for k, r in C.MARCAS_ORTOGRAFIA.items()}
    p["rasgos"] = C.rasgos_variedad(total)
    p["variedad_heuristica"] = dict(collections.Counter(map(C.variedad_heuristica, nv)))
    return p


def main():
    os.makedirs(REP, exist_ok=True)
    toks = tokenizadores()
    # Ambos candidatos comparten vocabulario: se verifica en vez de suponerlo.
    muestra = ["Allillanchu, imaynam kachkanki?", "Wasiyta rishani, mamaywan mikhunaypaq."]
    iguales = all(toks["qwen25_05b"].encode(t).ids == toks["qwen3_06b"].encode(t).ids for t in muestra)
    tok = toks["qwen25_05b"]
    perfiles = [perfil(n, a, t, m, tok) for n, (a, t, m) in fuentes().items()]

    archivos = {}
    for raiz, _, fs in os.walk(DESC):
        for f in fs:
            r = os.path.join(raiz, f)
            archivos[os.path.relpath(r, DESC).replace(os.sep, "/")] = (os.path.getsize(r), C.sha256_archivo(r))

    with open(os.path.join(REP, "auditoria_eda.json"), "w", encoding="utf8") as f:
        json.dump({"tokenizadores": C.TOKENIZADORES, "tokenizacion_identica_qwen25_qwen3": iguales,
                   "perfiles": perfiles, "archivos": archivos}, f, ensure_ascii=False, indent=1)

    L = ["# Auditoría de las fuentes conservadas (generado por `scripts/auditoria_eda.py`; no editar a mano)", "",
         f"Tokenizador: Qwen2.5-0.5B-Instruct rev. `{C.TOKENIZADORES['qwen25_05b'][1][:7]}`. "
         f"¿Qwen3-0.6B produce los mismos tokens?: **{'sí' if iguales else 'no'}** (vocabulario compartido).",
         "Las columnas de variedad son heurísticas no verificadas por hablantes.", "",
         "## 1. Inventario y calidad", "",
         "| Fuente | Clase | Filas | Vacías | Dup. | Tokens p50 / p95 | Tok/car. | Tok/palabra | Letras no quechuas | Líneas es/en | Licencia | Uso en el plan |",
         "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|"]
    for p in perfiles:
        t = p.get("tokens", {})
        L.append(f"| {p['fuente']} | {p['clase']} | {p['filas']} | {p['vacias']} | {p['dup_exactos']} | "
                 f"{t.get('p50', '')} / {t.get('p95', '')} | {p.get('tok_por_caracter', '')} | {p.get('tok_por_palabra', '')} | "
                 f"{p.get('letras_no_quechuas', '')} | {p.get('lineas_es_en', '')} | {p['licencia']} | {p['uso']} |")
    L += ["", "Clases: A = candidata a pregunta-respuesta; B = auxiliar lingüística; C = referencia; D = restringida o inadecuada.", "",
          "## 2. Ortografía y rasgos de variedad (heurístico)", "",
          "| Fuente | -kuna | -cuna (antiguo) | w- | hu+vocal (antiguo) | Aspiradas/glotalizadas | -chka- (quy) | -sha- (quz) | Variedad heurística por línea |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for p in perfiles:
        if "ortografia" in p:
            o, r = p["ortografia"], p["rasgos"]
            vh = ", ".join(f"{k} {v}" for k, v in sorted(p["variedad_heuristica"].items()))
            L.append(f"| {p['fuente']} | {o['plural_kuna_oficial']} | {o['plural_cuna_antiguo']} | {o['w_oficial']} | "
                     f"{o['hu_mas_vocal_antiguo']} | {r['asp_glot']} | {r['chka']} | {r['sha']} | {vh} |")
    L += ["", "## 3. Manifiesto de archivos (tamaño y sha256)", "", "| Archivo | Bytes | sha256 |", "|---|---:|---|"]
    L += [f"| {k} | {b} | `{h}` |" for k, (b, h) in sorted(archivos.items())]
    with open(os.path.join(REP, "auditoria_eda.md"), "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    print("Escrito datasets/reportes/auditoria_eda.{md,json}; fuentes:", len(perfiles), "| archivos:", len(archivos))


if __name__ == "__main__":
    main()
