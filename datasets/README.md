# Flujo de datos del proyecto (quechua sureño, QLoRA)

Este documento explica cómo se obtuvieron, auditaron, depuraron y limpiaron los datos, y cómo reproducir cada paso. El inventario de fuentes, con licencias y lo que se eliminó, está en [LISTADO_DATASETS.md](LISTADO_DATASETS.md).

> **Estado:** la fase de datos de la tesis **no** está terminada. Todavía no existe ningún par pregunta-respuesta validado por hablantes chanka o collao. Lo que hay aquí es apoyo lingüístico, la auditoría de las fuentes y un ejercicio de limpieza y EDA sobre MURI-IT.

## Estructura

```
datasets/
├── README.md                  este flujo
├── LISTADO_DATASETS.md        inventario: conservado, eliminado, no disponible
├── PROMPT_FASE_DATOS.md       instrucciones originales de la fase
├── descargados/               fuentes originales (no se editan; 18 MB)
├── scripts/
│   ├── comun.py               normalización, alfabeto quechua, heurísticas de variedad e idioma
│   ├── descargar_fuentes.py   paso 1
│   ├── auditoria_eda.py       paso 2
│   └── solapamiento_fuentes.py paso 3
├── reportes/                  salidas de los pasos 2 y 3, y registro de eliminados
├── eda/                       paso 5: notebook de limpieza y exploración, con figuras
├── procesados/                salida del paso 5 (datos limpios y registros)
└── proyecto_anterior_sin_validar/   datos del proyecto anterior (sin uso)
```

## Pasos (ejecutar desde la raíz del repositorio)

| Paso | Comando | Qué hace | Salida |
|---|---|---|---|
| 1. Descarga | `python datasets/scripts/descargar_fuentes.py` | Baja las 5 fuentes conservadas con revisión o commit fijos. No sobrescribe nada salvo con `--forzar` | `descargados/` |
| 2. Auditoría | `python datasets/scripts/auditoria_eda.py` | Por fuente: filas, vacías, duplicados, tokens (Qwen), letras ajenas al alfabeto oficial, mezcla con español o inglés, ortografía antigua frente a oficial, rasgos de variedad y sha256 de cada archivo | `reportes/auditoria_eda.md` y `.json` |
| 3. Solapamiento | `python datasets/scripts/solapamiento_fuentes.py` | Qué porcentaje del texto quechua de cada fuente aparece en otra (detecta copias y derivados) | `reportes/solapamiento_fuentes.csv` y `.png` |
| 4. Depuración | Manual, el 17/11/2026 | Se eliminaron las fuentes redundantes, sin licencia o perjudiciales, según los pasos 2 y 3 | `reportes/archivos_eliminados.csv` |
| 5. Limpieza y EDA | `cd datasets/eda && python construir_notebook.py && python -m nbconvert --to notebook --execute --inplace Limpieza_Exploracion_MURI_IT.ipynb` | Declara las 8 fuentes investigadas (5 entran, 3 descartadas); limpia MURI-IT (principal) y las fuentes de apoyo con los mismos criterios; elimina las frases repetidas entre fuentes; explora y calcula Pearson, Spearman y mapas de calor | `eda/*.ipynb`, `eda/*.html`, `eda/figuras/`, `procesados/` |

El paso 3 se ejecutó **antes** del paso 4: su reporte es la evidencia de por qué se borraron JW300, gmezan, IWSLT2025 y `synthetic.tsv`. Si se vuelve a ejecutar ahora, esas fuentes ya no aparecen.

**Requisitos:** Python 3.11 o superior, con `pandas`, `pyarrow`, `huggingface_hub`, `tokenizers`, `jinja2`, `datasketch`, `scipy`, `matplotlib`, `seaborn`, `nbformat` y `nbconvert`. No hace falta `torch` ni `transformers`, ni se descarga ningún modelo: solo los archivos del tokenizador.

## Decisiones y hallazgos principales

1. **Derivaciones entre fuentes** (paso 3):
   - gmezan es JW300 en un 100 %.
   - El 79 % de RosettIA ya estaba en `dict.quy`.
   - El `dev` de AmericasNLP está en un 99,5 % dentro de AmericasNLI.
   - MURI-IT y Llamacha comparten texto web (el 24 % de las respuestas de MURI está en CC100, y el 57 % de "OSCAR quz" de Llamacha está en MURI).
   - Si alguna vez se usan juntas, hay que deduplicarlas entre sí.
2. **Etiquetas de variedad poco confiables.** En `extra.tsv`, la DUDH `quh`, `quy` y `quz` es el mismo texto (sha256 idéntico) con tres etiquetas. MURI usa `que` sin variedad.
3. **La heurística de variedad responde bien en textos de variedad conocida.** Las lecturas MINEDU de Cusco tienen 420 consonantes aspiradas o glotalizadas y las de Chanka, 5. Aun así, sigue siendo una heurística y **no sustituye a los hablantes**.
4. **Tokenización.** Qwen2.5-0.5B-Instruct y Qwen3-0.6B producen los mismos tokens. El criterio 3 del plan (tokenización) no distingue a los candidatos; la decisión recae en los criterios 4 y 5.
5. **Limpieza de MURI-IT** (paso 5):
   - Quedan 2 668 de 5 290 pares (50,4 %).
   - Se excluyeron pares en español o inglés, preguntas con datos inventados, plantillas repetidas y casi duplicados.
   - El dataset original tiene fuga: 64 ejemplos de validación y 76 de prueba tienen una respuesta casi idéntica en entrenamiento.
   - El 50 % de las respuestas limpias supera los 64 tokens que el plan fija para generar.

## Pendiente para la tesis

- Construir y validar con hablantes el corpus de 680 pares de preguntas cotidianas (chanka y collao), con grupos semánticos y particiones sin fuga.
- Pedir a los autores los recursos sin enlace público (ver LISTADO, sección 3).
- Decidir qué hacer con `proyecto_anterior_sin_validar/`.
