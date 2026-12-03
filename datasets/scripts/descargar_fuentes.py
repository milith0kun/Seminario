"""Paso 1 del flujo: descarga reproducible de las fuentes conservadas, con revisiones fijas.

Uso (desde la raíz del repositorio):
    python datasets/scripts/descargar_fuentes.py                 # descarga a datasets/descargados/
    python datasets/scripts/descargar_fuentes.py --destino tmp/x # descarga a otra carpeta (para verificar)

No sobrescribe archivos existentes salvo con --forzar. Solo descarga datos (texto y
parquet); no descarga pesos de modelos. Los tokenizadores se bajan aparte, al usarlos
(solo tokenizer.json y tokenizer_config.json).
"""
import argparse
import json
import os
import urllib.request

import pandas as pd
from huggingface_hub import hf_hub_download, snapshot_download

# repositorio, revisión exacta y licencia declarada (verificadas el 17/11/2026)
MURI = ("akoksal/muri-it-language-split", "4987fc82a54145caf778efec6a682863591be1f2")       # Apache-2.0
LLAMACHA = ("Llamacha/monolingual-quechua-iic", "db42e5b3fc768e45fb1376dce4367f8f692143cf")  # Apache-2.0
NLI = ("nala-cub/americas_nli", "1f3f4fa57acb59b2f352031de45ba08227d972c0")                  # CC BY-SA 4.0
ROSETTIA = ("somosnlp-hackathon-2026/rosettia-chanka-data", "f8f40b82c0d552fb3e1a0d3972add8fbe0806c0e")  # CC BY 4.0
ANLP_COMMIT = "6adf0e48492857d7bf4dfd7707dbc3ebf3fd8f08"                                     # sin licencia declarada
ANLP_RUTA = "ST1_MachineTranslation/data/quechua-spanish"
# Solo lo conservado: se excluyen JW300 (train.*, parallel_data/*/jw300.*) y synthetic.tsv.
ANLP_ARCHIVOS = ["README.md", "dev.es", "dev.quy", "dict.es", "dict.quy", "extra.tsv",
                 "parallel_data/es-quy/dict_misc.quy-es.es", "parallel_data/es-quy/dict_misc.quy-es.quy",
                 "parallel_data/es-quy/minedu.quy-es.es", "parallel_data/es-quy/minedu.quy-es.quy"]


def muri(destino, forzar):
    """Configuración `que` de MURI-IT -> un jsonl con las tres particiones."""
    salida = os.path.join(destino, "muri_it_quechua.jsonl")
    if os.path.exists(salida) and not forzar:
        return print("existe, se omite:", salida)
    filas = []
    for split in ("train", "validation", "test"):
        p = hf_hub_download(MURI[0], f"que/{split}-00000-of-00001.parquet", repo_type="dataset", revision=MURI[1])
        df = pd.read_parquet(p)
        for r in df.to_dict("records"):
            filas.append({"split_hf": split, **r})
    with open(salida, "w", encoding="utf8") as f:
        for r in filas:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("MURI-IT que:", len(filas), "filas ->", salida)


def hf(repo, rev, carpeta, patrones, destino, forzar):
    d = os.path.join(destino, carpeta)
    if os.path.isdir(d) and os.listdir(d) and not forzar:
        return print("existe, se omite:", d)
    snapshot_download(repo, repo_type="dataset", revision=rev, local_dir=d, allow_patterns=patrones)
    print(repo, "->", d)


def americasnlp(destino, forzar):
    base = os.path.join(destino, "americasnlp2025", *ANLP_RUTA.split("/"))
    for a in ANLP_ARCHIVOS:
        sal = os.path.join(base, *a.split("/"))
        if os.path.exists(sal) and not forzar:
            continue
        os.makedirs(os.path.dirname(sal), exist_ok=True)
        url = f"https://raw.githubusercontent.com/AmericasNLP/americasnlp2025/{ANLP_COMMIT}/{ANLP_RUTA}/{a}"
        urllib.request.urlretrieve(url, sal)
    print("AmericasNLP 2025 (quechua, sin JW300 ni synthetic) ->", base)


def main():
    ap = argparse.ArgumentParser()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--destino", default=os.path.join(raiz, "descargados"))
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.destino, exist_ok=True)
    muri(a.destino, a.forzar)
    hf(*LLAMACHA, "llamacha_por_fuente", ["*.txt", "README.md", ".gitattributes"], a.destino, a.forzar)
    hf(*NLI, "americas_nli_quy", ["quy/*", "README.md"], a.destino, a.forzar)
    hf(*ROSETTIA, "rosettia_chanka", None, a.destino, a.forzar)
    americasnlp(a.destino, a.forzar)


if __name__ == "__main__":
    main()
