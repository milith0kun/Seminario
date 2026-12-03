# Inventario de datasets del plan de tesis (QLoRA en quechua sureño)

Plan: efecto de QLoRA en respuestas breves a preguntas cotidianas en quechua sureño (chanka `quy`, collao `quz`).
Estado verificado el **17 de noviembre de 2026**. No se inventó ningún enlace; lo no verificado se indica como tal.
El flujo de trabajo (descarga → auditoría → solapamiento → depuración → limpieza y EDA) está en [README.md](README.md).

**Conclusión principal:** ninguna fuente pública es un corpus de preguntas y respuestas cotidianas en quechua validado por hablantes. Ese corpus (meta de 680 pares) hay que construirlo. Las fuentes de abajo son solo **apoyo lingüístico** o **práctica técnica**, como establece la Tabla de recursos del Capítulo III.

Clases: **A** = candidata a pregunta-respuesta · **B** = auxiliar lingüística · **C** = referencia metodológica · **D** = restringida o inadecuada.

---

## 1. Fuentes conservadas en `descargados/` (18 MB)

Se vuelven a descargar con `python datasets/scripts/descargar_fuentes.py` (revisiones fijas, verificado byte a byte el 17/11/2026). Los sha256 de cada archivo están en [reportes/auditoria_eda.md](reportes/auditoria_eda.md), sección 3.

| Carpeta / archivo | Origen y revisión | Contenido | Licencia | Clase | Uso en este proyecto |
|---|---|---|---|---|---|
| `muri_it_quechua.jsonl` (3,4 MB) | HF `akoksal/muri-it-language-split`, config `que`, rev. `4987fc8` | 5 290 pares `input`/`output`; las respuestas vienen de Wikipedia y CulturaX/OSCAR, y las preguntas se generaron por instrucción inversa (Köksal et al., 2025) | Apache-2.0 | A (con reservas) | Notebook de limpieza y EDA, y prueba técnica. **No** es el corpus de la tesis: es enciclopédico, no está validado y `que` no distingue la variedad (la heurística lo ubica mayoritariamente como collao) |
| `llamacha_por_fuente/` (12 MB) | HF `Llamacha/monolingual-quechua-iic`, rev. `db42e5b` | 23 archivos `.txt` por fuente (CC100, Leipzig, religión, Wikipedia, OSCAR, Tatoeba, lecturas MINEDU 2019 de Cusco y Chanka, documentos institucionales) | Apache-2.0 en HF; los derechos de cada texto de origen no están documentados | B | Apoyo léxico y ortográfico. Las lecturas MINEDU 2019 sirven de referencia de variedad (Cusco = `quz`, Chanka = `quy`) |
| `americasnlp2025/.../quechua-spanish/` (2,6 MB) | GitHub `AmericasNLP/americasnlp2025`, commit `6adf0e4` | `dev` (996), `dict` (9 643: MINEDU `quy` + dict_misc), `extra.tsv` (6 469: constituciones, FLORES, OPUS, DUDH) | No declarada | B / D | Léxico de apoyo y control de contaminación. No se entrena con FLORES ni con la constitución boliviana (`quh`) |
| `americas_nli_quy/` (104 KB) | HF `nala-cub/americas_nli`, config `quy`, rev. `1f3f4fa` | Validación y prueba de NLI (traducción de XNLI) | CC BY-SA 4.0 | B | Control de contaminación (contiene el 99,5 % del `dev` de AmericasNLP) |
| `rosettia_chanka/` (312 KB) | HF `somosnlp-hackathon-2026/rosettia-chanka-data`, rev. `f8f40b8` | 1 012 pares español–chanka y un glosario, extraídos del *Manual de quechua chanka para la administración de justicia* (2014) | CC BY 4.0; la fuente permite reproducir citando | B | Léxico y fórmulas de saludo. Es dominio jurídico, que el plan excluye. El 79 % ya estaba en `dict.quy` |

Tokenizadores (solo `tokenizer.json` y `tokenizer_config.json`, sin pesos), en la caché de Hugging Face:
Qwen2.5-0.5B-Instruct rev. `7ae5576` y Qwen3-0.6B rev. `c1899de`, ambos Apache-2.0. **Comparten vocabulario y producen exactamente los mismos tokens**, verificado en todas las fuentes.

## 2. Eliminado el 17/11/2026 y por qué

El detalle archivo por archivo (ruta, bytes, sha256 y motivo, 342 archivos) está en [reportes/archivos_eliminados.csv](reportes/archivos_eliminados.csv). La evidencia de las derivaciones está en [reportes/solapamiento_fuentes.csv](reportes/solapamiento_fuentes.csv) y [.png](reportes/solapamiento_fuentes.png), generados **antes** de borrar.

| Eliminado | Motivo |
|---|---|
| `americasnlp2021/` completo | Sus archivos de quechua son copias idénticas de los de 2025 (sha256 igual); el resto son otras lenguas |
| De `americasnlp2025/`: otras 12 lenguas, ST2, ST3 y `.git` | No son quechua. ST2 (materiales educativos) no tiene quechua |
| JW300 (`train.*` y `parallel_data/*/jw300.*`, `quy` y `quz`) | Texto religioso de los Testigos de Jehová, sin licencia declarada. Ya no se distribuye en OPUS (`opus.nlpl.eu/JW300.php` da 404 y no figura en la API; motivo no verificado). No sirve para preguntas cotidianas |
| `synthetic.tsv` | Retrotraducción automática: es sintética |
| `llamacha_monolingual_quechua.jsonl` | Las mismas 144 662 líneas que `llamacha_por_fuente/`, pero sin indicar la fuente |
| HF `gmezan/quechua-spanish-parallel` | El 100 % de su texto es JW300 `quz`; además, no declara licencia |
| GitHub `Llamacha/IWSLT2025_Quechua_data` (solo se había bajado el texto) | Licencia CC BY-NC-ND 3.0 (no permite obras derivadas), JW300 y transcripciones de habla (Siminchik) |

## 3. No descargado (y qué hacer)

| Recurso | Situación verificada | Acción |
|---|---|---|
| FLORES+ `quy_Latn` (HF `openlanguagedata/flores_plus`) | Acceso restringido: exige aceptar condiciones y no redistribuir; CC BY-SA 4.0 | No se descarga. `extra.tsv` ya contiene 2 009 filas de FLORES, que **no deben usarse para evaluar** (posible contaminación) |
| HF `saillab/alpaca_quechua_taco` | Alpaca traducido automáticamente (TaCo), sin licencia declarada | Descartado (D) |
| Huamán et al. (2026), quechua de Puno `qxp` (Common Voice) | Es habla, de otra variedad (`qxp`) | Fuera del alcance del plan (D) |
| QuBERT, Zevallos et al. (2022) | El corpus no se publica en el repositorio | Ya está cubierto por Llamacha |
| Orcotoma et al. (2025), corpus collao por OCR (`aclanthology.org/2025.globalnlp-1.1`) | Artículo sin enlace a los datos | Pedirlo a los autores o a la Academia Mayor de la Lengua Quechua |
| Duran y Silberztein (2026), diccionario de verbos | Sin enlace | Pedirlo a los autores |
| Pocco y Oncevay (2026), transformaciones en collao | No publicado | Pedirlo a los autores |
| Quispe Callañaupa et al. (2026), 22 891 pares chanka y collao | Sin enlace | Pedirlo a los autores |
| Chen et al. (2024), QueEn | Sin datos ni modelo publicados | — |
| MINEDU (2021), *Manual de escritura quechua sureño* | Documento normativo (https://repositorio.minedu.gob.pe/handle/20.500.12799/7190), no es un dataset | Usarlo como referencia ortográfica |
| `proyecto_anterior_sin_validar/` | Datos de la versión anterior del proyecto (RAG), sin validar; **no se pueden volver a descargar** | Se conserva sin usar; decisión pendiente del autor |

**Texto sugerido para pedir datos a los autores:** "Estimado/a Dr./Dra. …: soy tesista de la UNSAAC y estudio la adaptación QLoRA de modelos compactos para responder preguntas cotidianas en quechua chanka y collao. Su trabajo «…» describe [recurso]. ¿Sería posible acceder a él con fines de investigación no comercial? Respetaré la licencia que indiquen, citaré el trabajo y no redistribuiré los datos sin su permiso."
