"""ENTRENAMIENTO DE PRÁCTICA con QLoRA. No es un resultado de la tesis.

Usa MURI-IT filtrado automáticamente, sin validar por hablantes. Dos estrategias de datos:
- comprension (corrida 2): la pregunta trae un texto y la respuesta (país o región) está dentro de él,
  así se puede contar si acierta. Las dos preguntas son plantillas sin validar por hablantes.
- originales (corrida 1): pares pregunta-respuesta de MURI-IT tal como vienen.
La prueba usa lugares (o pares) que no se usaron para entrenar; no es la prueba de la tesis.
Uso desde la raíz del proyecto:
    .venv-qlora/Scripts/python.exe datasets/scripts/entrenar_practica.py [Qwen2.5|Qwen3] [comprension|originales]
"""
import difflib
import json
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import sacrebleu
import torch
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

RAIZ = Path(__file__).resolve().parents[2]
NOMBRE = sys.argv[1] if len(sys.argv) > 1 else "Qwen2.5"
ESTRATEGIA = sys.argv[2] if len(sys.argv) > 2 else "comprension"
assert ESTRATEGIA in ("comprension", "originales"), "La estrategia es 'comprension' u 'originales'"
SEMILLA, MAX_LEN, EPOCAS, ACUM, TASA, MAX_NUEVOS = 20261117, 256, 3, 8, 2e-4, 64
cfg = json.load(open(RAIZ / "datasets/reportes/tokenizacion_config.json", encoding="utf8"))[NOMBRE]
RUTA_MODELO = RAIZ / "modelos" / cfg["modelo"].split("/")[1]
SALIDA = RAIZ / "entrenamiento_practica" / (NOMBRE if ESTRATEGIA == "originales" else f"{NOMBRE}_{ESTRATEGIA}")
# MURI-IT no declara variedad: la instrucción se usa sin ella
SISTEMA = cfg["instruccion_sistema"].replace(", en la variedad {variedad},", ",")
EXTRA = {"enable_thinking": False} if NOMBRE == "Qwen3" else {}

# Estrategia "comprension"
LUGARES = {"train": 300, "validacion": 30, "prueba": 100}  # cada lugar da dos preguntas
PREGUNTAS = {"pais": ("¿Mayqin mama llaqtapitaq?", "mama llaqtapi"), "region": ("¿Mayqin suyupitaq?", "suyupi")}
CORTE_ORACION = re.compile(r"(?<=[^A-ZÑ]\.)\s+(?=[A-ZÑÁÉÍÓÚ¿])")
DEFINICION = re.compile(r"^\s*([^().,;:\n\[\]]{2,50}?)\s*(?:,[^()]{0,60})?\s*(?:\([^)]*\))?\s*(?:,[^()]{0,40}?)?"
                        r"\s*(?:nisqaqa|nisqakunaqa)\b")
RESTOS_WEB = re.compile(r"https?://|www\.|<ref|\[\[|\]\]|\[\d|\||=|\.\.\.|…|Qhawaqkuna|Hawa t'inki|Pukyukuna")
NOMBRE_PROPIO = r"((?:[A-ZÑÁÉÍÓÚ][\w'’\-]*(?:\s+(?:de la|del|de))?\s+){1,4})"
PAIS = re.compile(NOMBRE_PROPIO + r"mama\s*-?\s*llaqtapi\b")
REGION = re.compile(NOMBRE_PROPIO + r"suyupi\b")


def definiciones(q):
    """Primera oración de las respuestas que describen un lugar y nombran un solo país y una sola región."""
    filas = []
    for r in q.itertuples():
        texto = CORTE_ORACION.split((r.respuesta_breve_propuesta or "").strip())[0].strip()
        sujeto = DEFINICION.match(texto)
        if not sujeto or not 30 <= len(texto) <= 220 or not texto.endswith(".") or RESTOS_WEB.search(texto):
            continue
        pais, region = PAIS.findall(texto), REGION.findall(texto)
        if len(pais) == 1 and len(region) == 1:
            filas.append({"id": r.id, "lugar": sujeto.group(1).strip(), "texto": texto,
                          "pais": " ".join(pais[0].split()), "region": " ".join(region[0].split())})
    d = pd.DataFrame(filas).drop_duplicates("lugar").drop_duplicates("texto")
    # Un nombre que aparece muy pocas veces suele ser un error de extracción
    d = d[d.pais.map(d.pais.value_counts()) >= 5]
    d = d[d.region.map(d.region.value_counts()) >= 5]
    return d[[p.lower() not in g.lower() and g.lower() not in p.lower() for p, g in zip(d.pais, d.region)]]


def pares_comprension(q):
    d = definiciones(q).sample(frac=1, random_state=SEMILLA).reset_index(drop=True)
    assert len(d) >= sum(LUGARES.values()), f"solo hay {len(d)} lugares utilizables"
    conjuntos, inicio = [], 0
    for n in LUGARES.values():  # un lugar queda entero en un solo conjunto
        filas = []
        for r in d.iloc[inicio:inicio + n].itertuples():
            for tipo, (pregunta, sufijo) in PREGUNTAS.items():
                esperado, otro = (r.pais, r.region) if tipo == "pais" else (r.region, r.pais)
                filas.append({"id": f"{r.id}-{tipo}", "lugar": r.lugar, "tipo": tipo,
                              "pregunta_normalizada": f"{r.texto}\n{pregunta}",
                              "respuesta_breve_propuesta": f"{esperado} {sufijo}.", "esperado": esperado, "otro": otro})
        conjuntos.append(pd.DataFrame(filas))
        inicio += n
    return tuple(conjuntos)


def pares_originales(q):
    limpios = q[(q.estado_revision == "pendiente_revision") & (q.alertas.fillna("") == "")]
    tr = limpios[limpios.particion_origen == "train"]
    va = limpios[limpios.particion_origen == "validation"]
    # Sin fuga: validación no comparte grupo provisional ni pregunta con entrenamiento
    va = va[~va.grupo_semantico_provisional.isin(tr.grupo_semantico_provisional)
            & ~va.pregunta_normalizada.str.lower().isin(tr.pregunta_normalizada.str.lower())]
    cols = ["id", "pregunta_normalizada", "respuesta_breve_propuesta", "dominio_propuesto", "grupo_semantico_provisional"]
    te = limpios[limpios.particion_origen == "test"]
    previos = pd.concat([tr, va])
    te = te[~te.grupo_semantico_provisional.isin(previos.grupo_semantico_provisional)
            & ~te.pregunta_normalizada.str.lower().isin(previos.pregunta_normalizada.str.lower())]
    return tuple(d[cols].reset_index(drop=True) for d in (tr, va, te))


def datos():
    q = pd.read_parquet(RAIZ / "datasets/banco_candidatos/candidatos_qa.parquet")
    return pares_comprension(q) if ESTRATEGIA == "comprension" else pares_originales(q)


def prompt(tok, pregunta, ejemplos=()):
    turnos = [{"role": "system", "content": SISTEMA}]
    for p, s in ejemplos:
        turnos += [{"role": "user", "content": p}, {"role": "assistant", "content": s}]
    turnos.append({"role": "user", "content": pregunta})
    texto = tok.apply_chat_template(turnos, tokenize=False, add_generation_prompt=True, **EXTRA)
    return tok(texto, add_special_tokens=False).input_ids


def codificar(tok, df):
    items = []
    for r in df.itertuples():
        p = prompt(tok, r.pregunta_normalizada)
        s = tok(r.respuesta_breve_propuesta + tok.eos_token, add_special_tokens=False).input_ids
        if len(p) + len(s) <= MAX_LEN:  # no se trunca: lo que no cabe se omite y se cuenta
            ids = torch.tensor([p + s])
            items.append((ids, torch.tensor([[-100] * len(p) + s])))  # pérdida solo en la respuesta
    return items


@torch.no_grad()
def perdida(modelo, items):
    modelo.eval()
    total, n = 0.0, 0
    for ids, lab in items:
        with torch.autocast("cuda", dtype=torch.float16):
            valor = modelo(input_ids=ids.to(0), labels=lab.to(0), use_cache=False).loss.item()
        k = int((lab != -100).sum())
        total, n = total + valor * k, n + k
    return total / n


@torch.no_grad()
def generar(modelo, tok, pregunta, ejemplos=()):
    modelo.eval()
    ids = torch.tensor([prompt(tok, pregunta, ejemplos)]).to(0)
    with torch.autocast("cuda", dtype=torch.float16):
        o = modelo.generate(input_ids=ids, attention_mask=torch.ones_like(ids), max_new_tokens=MAX_NUEVOS, do_sample=False,
                            temperature=None, top_p=None, top_k=None, use_cache=True, pad_token_id=tok.eos_token_id)
    nuevo = o[0, ids.shape[1]:]
    return tok.decode(nuevo, skip_special_tokens=True).strip(), bool(nuevo[-1].item() != tok.eos_token_id)


def normalizar(texto):
    t = unicodedata.normalize("NFD", texto.lower().replace("’", "'"))
    return " ".join(re.findall(r"[\w']+", "".join(c for c in t if unicodedata.category(c) != "Mn")))


def nombra(salida, lugar):
    return " " + normalizar(lugar) in " " + normalizar(salida)  # admite sufijos: "Limapi" nombra Lima


def acierta(salida, esperado, otro):
    """Nombra el lugar pedido, no nombra el otro y es corta (copiar todo el texto no cuenta)."""
    return nombra(salida, esperado) and not nombra(salida, otro) and len(normalizar(salida).split()) <= 12


def parte_copiada(salida, pregunta):
    """Proporción de la respuesta tomada de la pregunta en trozos de 8 caracteres o más."""
    bloques = difflib.SequenceMatcher(None, salida.lower(), pregunta.lower(), autojunk=False).get_matching_blocks()
    return sum(b.size for b in bloques if b.size >= 8) / max(len(salida), 1)


def intervalo(diferencias):
    """IC95 por remuestreo (bootstrap) de las diferencias por lugar."""
    v = np.asarray(diferencias, dtype=float)
    rng = np.random.default_rng(SEMILLA)
    medias = v[rng.integers(0, len(v), (10000, len(v)))].mean(axis=1)
    return [round(float(x), 1) for x in np.quantile(medias, [0.025, 0.975])]


def evaluar_prueba(modelo, tok, tr, te):
    """Preguntas no usadas para entrenar ni para elegir la época."""
    items_te = codificar(tok, te)
    with modelo.disable_adapter():
        perdidas = {"A": perdida(modelo, items_te)}
    perdidas["B"] = perdida(modelo, items_te)
    columnas = {"A": "A_sin_adaptador", "B": "B_con_adaptador"}
    ejemplos = []
    if ESTRATEGIA == "comprension":  # A+: sin entrenar, con 4 preguntas ya resueltas en la conversación
        ejemplos = list(zip(tr.pregunta_normalizada.iloc[:4], tr.respuesta_breve_propuesta.iloc[:4]))
        columnas = {"A": "A_sin_adaptador", "A+": "A_mas_ejemplos", "B": "B_con_adaptador"}
    filas = []
    for n, r in enumerate(te.itertuples(), 1):
        fila = {"id": r.id, "pregunta": r.pregunta_normalizada, "referencia_sin_validar": r.respuesta_breve_propuesta}
        if ejemplos:
            fila.update(lugar=r.lugar, tipo=r.tipo, esperado=r.esperado, otro=r.otro)
        with modelo.disable_adapter():
            fila["A_sin_adaptador"], fila["A_cortada"] = generar(modelo, tok, r.pregunta_normalizada)
            if ejemplos:
                fila["A_mas_ejemplos"], fila["A+_cortada"] = generar(modelo, tok, r.pregunta_normalizada, ejemplos)
        fila["B_con_adaptador"], fila["B_cortada"] = generar(modelo, tok, r.pregunta_normalizada)
        filas.append(fila)
        if n % 25 == 0:
            print(f"prueba {n}/{len(te)}", flush=True)
    res = pd.DataFrame(filas)
    refs = [res.referencia_sin_validar.tolist()]
    prueba = {"pares": len(res)}
    for cond, col in columnas.items():
        salidas = res[col].tolist()
        m = {"chrF++": round(sacrebleu.corpus_chrf(salidas, refs, word_order=2).score, 2),
             "cortadas": int(res[f"{cond}_cortada"].sum())}
        if cond in perdidas:
            m["perdida"] = round(perdidas[cond], 4)
        if ESTRATEGIA == "comprension":
            res[f"acierta_{cond}"] = [acierta(s, e, o) for s, e, o in zip(salidas, res.esperado, res.otro)]
            m["aciertos %"] = round(100 * res[f"acierta_{cond}"].mean(), 1)
            m["aciertos país %"] = round(100 * res.loc[res.tipo == "pais", f"acierta_{cond}"].mean(), 1)
            m["aciertos región %"] = round(100 * res.loc[res.tipo == "region", f"acierta_{cond}"].mean(), 1)
            m["nombra los dos lugares"] = int(sum(nombra(s, e) and nombra(s, o) for s, e, o in zip(salidas, res.esperado, res.otro)))
        else:
            m["copian_la_pregunta"] = int(sum(parte_copiada(s, q) >= 0.6 for s, q in zip(salidas, res.pregunta)))
        prueba[cond] = m
    if ESTRATEGIA == "comprension":
        frecuente = {t: tr.loc[tr.tipo == t, "esperado"].mode()[0] for t in PREGUNTAS}
        prueba["sin_modelo"] = {
            "elegir al azar uno de los dos lugares del texto %": 50.0,
            "responder siempre el nombre más frecuente %": round(100 * float(np.mean(res.tipo.map(frecuente) == res.esperado)), 1)}
        for base in ("A", "A+"):
            dif = 100 * (res["acierta_B"].astype(float) - res[f"acierta_{base}"].astype(float)).groupby(res.lugar).mean()
            prueba[f"B menos {base}"] = {"puntos": round(float(dif.mean()), 1), "IC95": intervalo(dif)}
    res.to_csv(SALIDA / "prueba_A_B.csv", index=False, encoding="utf-8-sig")
    return prueba


def main():
    random.seed(SEMILLA)
    torch.manual_seed(SEMILLA)
    SALIDA.mkdir(parents=True, exist_ok=True)
    tr, va, te = datos()
    tr.to_csv(SALIDA / "practica_train.csv", index=False, encoding="utf-8-sig")
    va.to_csv(SALIDA / "practica_validacion.csv", index=False, encoding="utf-8-sig")
    tok = AutoTokenizer.from_pretrained(RUTA_MODELO)
    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                             bnb_4bit_compute_dtype=torch.float16)
    base = AutoModelForCausalLM.from_pretrained(RUTA_MODELO, quantization_config=bnb, device_map={"": 0})
    base = prepare_model_for_kbit_training(base, use_gradient_checkpointing=True)
    modelo = get_peft_model(base, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, target_modules=["q_proj", "v_proj"],
                                             task_type="CAUSAL_LM"))
    modelo.print_trainable_parameters()
    items_tr, items_va = codificar(tok, tr), codificar(tok, va)
    print(f"estrategia={ESTRATEGIA} entrenamiento={len(items_tr)}/{len(tr)} validacion={len(items_va)}/{len(va)}", flush=True)

    params = [p for p in modelo.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=TASA)
    escala = torch.amp.GradScaler("cuda")
    with modelo.disable_adapter():
        historia = [{"epoca": 0, "perdida_train": None, "perdida_validacion": perdida(modelo, items_va)}]
    print(f"A (sin adaptador) perdida_validacion={historia[0]['perdida_validacion']:.4f}", flush=True)
    mejor, inicio = float("inf"), time.time()
    for epoca in range(1, EPOCAS + 1):
        modelo.train()
        orden = random.sample(range(len(items_tr)), len(items_tr))
        suma = 0.0
        for paso, i in enumerate(orden, 1):
            ids, lab = items_tr[i]
            resto = len(orden) % ACUM
            divisor = resto if resto and paso > len(orden) - resto else ACUM
            with torch.autocast("cuda", dtype=torch.float16):
                valor = modelo(input_ids=ids.to(0), labels=lab.to(0), use_cache=False).loss
            escala.scale(valor / divisor).backward()
            suma += valor.item()
            if paso % ACUM == 0 or paso == len(orden):
                escala.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                escala.step(opt)
                escala.update()
                opt.zero_grad(set_to_none=True)
            if paso % 100 == 0:
                print(f"epoca {epoca} ejemplo {paso}/{len(orden)} perdida_media={suma / paso:.4f}", flush=True)
        pv = perdida(modelo, items_va)
        historia.append({"epoca": epoca, "perdida_train": suma / len(orden), "perdida_validacion": pv})
        print(f"EPOCA {epoca} perdida_train={suma / len(orden):.4f} perdida_validacion={pv:.4f}", flush=True)
        if pv < mejor:  # se guarda la época con menor pérdida de validación
            mejor = pv
            modelo.save_pretrained(SALIDA / "adaptador")
    pd.DataFrame(historia).to_csv(SALIDA / "perdidas.csv", index=False)

    modelo.load_adapter(SALIDA / "adaptador", adapter_name="mejor")
    modelo.set_adapter("mejor")
    modelo.config.use_cache = True
    modelo.gradient_checkpointing_disable()
    filas = []
    for r in va.itertuples():
        with modelo.disable_adapter():
            a, corta_a = generar(modelo, tok, r.pregunta_normalizada)
        b, corta_b = generar(modelo, tok, r.pregunta_normalizada)
        filas.append({"id": r.id, "pregunta": r.pregunta_normalizada, "referencia_sin_validar": r.respuesta_breve_propuesta,
                      "A_sin_adaptador": a, "A_cortada": corta_a, "B_con_adaptador": b, "B_cortada": corta_b})
    pd.DataFrame(filas).to_csv(SALIDA / "comparacion_A_B.csv", index=False, encoding="utf-8-sig")
    prueba = evaluar_prueba(modelo, tok, tr, te)
    print("PRUEBA", json.dumps(prueba, ensure_ascii=False), flush=True)
    resumen = {"prueba": prueba, "aviso": "Practica con datos sin validar; no es resultado de tesis", "estrategia": ESTRATEGIA,
               "modelo": cfg["modelo"], "revision": cfg["revision"],
               "ejemplos_train": len(items_tr), "ejemplos_validacion": len(items_va), "semilla": SEMILLA, "epocas": EPOCAS,
               "acumulacion": ACUM, "tasa": TASA, "modulos": ["q_proj", "v_proj"], "r": 8, "alpha": 16, "dropout": 0.05,
               "instruccion_sistema": SISTEMA, "minutos": round((time.time() - inicio) / 60, 1),
               "vram_pico_gb": round(torch.cuda.max_memory_allocated() / 1024 ** 3, 2)}
    json.dump(resumen, open(SALIDA / "resumen.json", "w", encoding="utf8"), indent=2, ensure_ascii=False)
    print("TERMINADO", json.dumps(resumen, ensure_ascii=False))


if __name__ == "__main__":
    main()
