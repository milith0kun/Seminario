"""¿Qué datasets se derivan de otros? Solapamiento exacto del texto quechua entre fuentes.

Para cada par (A, B) calcula el % de líneas únicas de A (normalizadas, >= 20 caracteres)
que aparecen también en B. Un valor alto indica que A copia o se deriva de B.

Uso (desde la raíz del repositorio):
    python datasets/scripts/solapamiento_fuentes.py
Salidas: datasets/reportes/solapamiento_fuentes.csv y .png

IMPORTANTE: el reporte guardado se generó el 17/11/2026 ANTES de borrar JW300, gmezan,
IWSLT2025 y synthetic.tsv; es la evidencia de por qué se eliminaron (ver
reportes/archivos_eliminados.csv). Si se vuelve a ejecutar ahora, esas fuentes ya no
existen, se omiten y el reporte se sobrescribe sin ellas.
"""
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(RAIZ, "descargados")
REP = os.path.join(RAIZ, "reportes")
Q = os.path.join(D, "americasnlp2025", "ST1_MachineTranslation", "data", "quechua-spanish")
SIN = os.path.join(D, "solo_auditoria_sin_licencia")
MIN_CHARS = 20


def lineas(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf8") as f:
        return [l.rstrip("\n") for l in f]


def conj(textos):
    out = set()
    for t in textos:
        for par in C.normalizar(str(t)).split("\n"):
            if len(par) >= MIN_CHARS:
                out.add(C.clave(par))
    return out


def fuentes():
    S = {}
    muri = [json.loads(l) for l in open(os.path.join(D, "muri_it_quechua.jsonl"), encoding="utf8")]
    S["MURI-IT output"] = conj(r["output"] for r in muri)
    grupos = {
        "Llamacha: Wikipedia (wikimedia)": ["wikimedia"],
        "Llamacha: OSCAR quz": ["oscar-quz"],
        "Llamacha: CC100": ["cc100-quechua"],
        "Llamacha: Leipzig/comunidad 2017": ["que_community_2017-sentences"],
        "Llamacha: religión": ["tierra_vive_religion"],
        "Llamacha: Tatoeba": ["tatoeba"],
        "Llamacha: MINEDU lecturas 2019": ["Lectura-favorita-quechua-cusco-2019", "lecturas-favoritas-quechua-chanka-2019"],
    }
    usados = set()
    for nombre, archivos in grupos.items():
        S[nombre] = conj(t for a in archivos for t in lineas(os.path.join(D, "llamacha_por_fuente", a + ".txt")))
        usados.update(archivos)
    resto = [p for p in glob.glob(os.path.join(D, "llamacha_por_fuente", "*.txt"))
             if os.path.basename(p)[:-4] not in usados]
    S["Llamacha: institucionales (resto)"] = conj(t for p in resto for t in lineas(p))

    S["AmericasNLP JW300 quy"] = conj(lineas(os.path.join(Q, "train.quy")))
    S["AmericasNLP JW300 quz"] = conj(lineas(os.path.join(Q, "parallel_data", "es-quz", "jw300.es-quz.quz")))
    S["AmericasNLP dev"] = conj(lineas(os.path.join(Q, "dev.quy")))
    S["AmericasNLP dict (MINEDU+misc)"] = conj(lineas(os.path.join(Q, "dict.quy")))
    extra = [l.split("\t") for l in lineas(os.path.join(Q, "extra.tsv"))]
    for etiqueta in ["Flores", "OPUS", "Peruvian_constitution", "Bolivian_constitution"]:
        S[f"AmericasNLP extra: {etiqueta}"] = conj(f[2] for f in extra if len(f) > 2 and f[0].strip() == etiqueta)
    S["AmericasNLP synthetic (Wikipedia)"] = conj(f.split("\t")[2] for f in lineas(os.path.join(Q, "synthetic.tsv"))
                                                  if len(f.split("\t")) > 2)
    nli = [pd.read_parquet(p) for p in glob.glob(os.path.join(D, "americas_nli_quy", "quy", "*.parquet"))]
    S["AmericasNLI quy"] = conj(pd.concat(nli)[["premise", "hypothesis"]].values.ravel()) if nli else set()
    ros = os.path.join(D, "rosettia_chanka", "clean_chanka", "manual_quechua_chanka_parallel_reviewed.parquet")
    if os.path.exists(ros):
        S["RosettIA chanka (manual justicia)"] = conj(pd.read_parquet(ros)["chanka_quechua"])
    gm = glob.glob(os.path.join(SIN, "gmezan_quechua_spanish_parallel", "data", "*.parquet"))
    if gm:
        g = pd.concat(pd.read_parquet(p, columns=["text_quz", "source"]) for p in gm)
        S["gmezan: parte JW300"] = conj(g.loc[g["source"].str.contains("jw300"), "text_quz"])
        S["gmezan: parte pollitoconpapass"] = conj(g.loc[~g["source"].str.contains("jw300"), "text_quz"])
    iw = os.path.join(SIN, "iwslt2025_quechua_texto")
    if os.path.isdir(iw):
        S["IWSLT2025: JW300"] = conj(t for s in ["train", "validate", "test"]
                                     for t in lineas(os.path.join(iw, "additional_mt_text", "opus_jw_300", f"{s}.qu")))
        S["IWSLT2025: Siminchik (habla)"] = conj(
            lineas(os.path.join(iw, "que_spa_unconstrained", "train", "txt", "train.que")) +
            lineas(os.path.join(iw, "que_spa_unconstrained", "valid", "txt", "valid.que")))
    return {k: v for k, v in S.items() if v}


def main():
    os.makedirs(REP, exist_ok=True)
    S = fuentes()
    nombres = list(S)
    M = pd.DataFrame(0.0, index=nombres, columns=nombres)
    for a in nombres:
        for b in nombres:
            if a != b:
                M.loc[a, b] = 100 * len(S[a] & S[b]) / len(S[a])
    M.insert(0, "lineas_unicas", [len(S[n]) for n in nombres])
    M.round(2).to_csv(os.path.join(REP, "solapamiento_fuentes.csv"), encoding="utf-8")
    H = M.drop(columns="lineas_unicas")
    plt.figure(figsize=(17, 13))
    sns.heatmap(H, annot=True, fmt=".0f", cmap="Reds", vmin=0, vmax=100, annot_kws={"size": 7},
                cbar_kws={"label": "% de líneas de la fila presentes en la columna"})
    plt.title("Solapamiento exacto de texto quechua entre fuentes\n(fila A, columna B: % de las líneas únicas de A que están en B)")
    plt.tight_layout()
    plt.savefig(os.path.join(REP, "solapamiento_fuentes.png"), dpi=120)
    print(M.round(1).to_string())


if __name__ == "__main__":
    main()
