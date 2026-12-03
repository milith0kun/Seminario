"""Prueba tecnica (no es resultado de tesis). Uso desde la raiz:
.venv-qlora/Scripts/python.exe datasets/scripts/prueba_qlora.py datasets Qwen2.5|Qwen3
"""
import sys, os, time, json, re, torch, pandas as pd, psutil
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import BitsAndBytesConfig
ds = sys.argv[1]; nombre = sys.argv[2] if len(sys.argv) > 2 else "Qwen2.5"; torch.manual_seed(42)
cfg = json.load(open(ds + "/reportes/tokenizacion_config.json", encoding="utf8"))[nombre]
M = os.path.join(os.path.dirname(os.path.abspath(ds)), "modelos", cfg["modelo"].split("/")[1]); extra = {"enable_thinking": False} if nombre == "Qwen3" else {}
print("MODELO", M)
sistema = cfg["instruccion_sistema"].replace(", en la variedad {variedad},", ",")
tok = AutoTokenizer.from_pretrained(M)
t0 = time.time(); m = AutoModelForCausalLM.from_pretrained(M, quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16), device_map={"": 0}).eval()
print("carga_s", round(time.time() - t0, 1), "parametros", sum(p.numel() for p in m.parameters()))
q = pd.read_parquet(ds + "/banco_candidatos/candidatos_qa.parquet")
print(q.dominio_propuesto.value_counts().to_dict())
enc = q.dominio_propuesto.fillna("").str.lower()
cot = q[~enc.str.contains("enciclop|fuera|sin |^$", regex=True) & (q.pregunta_normalizada.str.len() < 120)]
print("candidatos cotidianos cortos", len(cot))
filas = []
for r in cot.sample(10, random_state=20261117).itertuples():
    x = tok.apply_chat_template([{"role": "system", "content": sistema}, {"role": "user", "content": r.pregunta_normalizada}],
                                add_generation_prompt=True, **extra, return_tensors="pt", return_dict=True).to(0)
    t = time.time()
    with torch.no_grad(): o = m.generate(**x, max_new_tokens=64, do_sample=False, temperature=None, top_p=None, top_k=None)
    n = o[0, x["input_ids"].shape[1]:]
    filas.append(dict(id=r.id, pregunta=r.pregunta_normalizada, respuesta_base=tok.decode(n, skip_special_tokens=True),
                      tokens=len(n), cortada=bool(n[-1].item() != tok.eos_token_id), segundos=round(time.time() - t, 1)))
    f = filas[-1]; print(f["id"], f["tokens"], f["cortada"], f["segundos"], "\n  P:", f["pregunta"], "\n  R:", f["respuesta_base"][:300].replace("\n", " "), flush=True)
pd.DataFrame(filas).to_csv(ds + f"/reportes/prueba_{nombre}_4bit_sin_ajuste.csv", index=False, encoding="utf-8-sig")
# Ciclo minimo de entrenamiento con LoRA (CPU, sin cuantizar): solo comprueba que el proceso corre
m = prepare_model_for_kbit_training(m, use_gradient_checkpointing=True)
m = get_peft_model(m, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"))
m.print_trainable_parameters(); m.train(); opt = torch.optim.AdamW([p for p in m.parameters() if p.requires_grad], lr=2e-4)
r = cot[cot.respuesta_breve_propuesta.str.len() < 200].iloc[0]
p = tok.apply_chat_template([{"role": "system", "content": sistema}, {"role": "user", "content": r.pregunta_normalizada}], add_generation_prompt=True, **extra, tokenize=False)
a = tok(p, add_special_tokens=False).input_ids; b = tok(r.respuesta_breve_propuesta + tok.eos_token, add_special_tokens=False).input_ids
ids = torch.tensor([(a + b)[:256]]).to(0); lab = torch.tensor([([-100] * len(a) + b)[:256]]).to(0)
for i in range(4):
    t = time.time(); 
    with torch.autocast("cuda", dtype=torch.float16): L = m(input_ids=ids, labels=lab).loss
    L.backward(); opt.step(); opt.zero_grad()
    print("paso", i + 1, "loss", round(L.item(), 4), "s", round(time.time() - t, 1), flush=True)
mi = psutil.Process().memory_info(); print("RAM_pico_GB", round(getattr(mi, "peak_wset", mi.rss) / 1024**3, 2))

print("VRAM_pico_GB", round(torch.cuda.max_memory_allocated() / 1024**3, 2))
