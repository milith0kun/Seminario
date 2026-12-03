# Efecto de QLoRA en la calidad de respuestas de un modelo de lenguaje compacto en quechua sureño

Plan de tesis, Seminario de Investigación II, UNSAAC. Este repositorio contiene el código para
reproducir la limpieza y exploración de datos y un entrenamiento de **práctica** con QLoRA.

## Documento

[`Plan de Tesis/PlanTesis.pdf`](Plan%20de%20Tesis/PlanTesis.pdf). El Capítulo IV (Experimentación) presenta la simulación.
Se compila desde `Plan de Tesis/` con `latexmk -pdf PlanTesis.tex` (requiere Biber).

## Contenido

| Ruta | Qué es |
|---|---|
| `datasets/scripts/descargar_fuentes.py` | Descarga las fuentes con revisiones fijas |
| `datasets/eda/Limpieza_Exploracion_MURI_IT.ipynb` | Limpieza y exploración, con resultados |
| `datasets/tests/test_preetapa.py` | Pruebas de integridad de las salidas |
| `datasets/scripts/entrenar_practica.py` | Entrenamiento QLoRA de práctica |
| `entrenamiento_practica/Entrenamiento_QLoRA_paso_a_paso.ipynb` | La simulación explicada paso a paso |

Los datos no se publican: varias fuentes tienen derechos pendientes. Se descargan desde su origen.

## 1. Limpieza y exploración

Requiere Python 3.11 e internet. Desde la raíz del repositorio:

```bash
pip install -r datasets/eda/requirements-eda.txt pytest
python datasets/scripts/descargar_fuentes.py
python -m nbconvert --to notebook --execute --inplace datasets/eda/Limpieza_Exploracion_MURI_IT.ipynb
```

El cuaderno verifica la huella SHA-256 de los 54 archivos y se detiene si alguno cambió.

## 2. Entrenamiento de práctica

Requiere GPU NVIDIA (probado en GTX 1050 Ti de 4 GB) y haber ejecutado el paso 1.

```bash
python -m venv .venv-qlora
.venv-qlora/Scripts/python -m pip install -r datasets/scripts/requirements-qlora.txt --extra-index-url https://download.pytorch.org/whl/cu126
.venv-qlora/Scripts/python -c "from huggingface_hub import snapshot_download as d; d('Qwen/Qwen2.5-0.5B-Instruct', revision='7ae557604adf67be50417f59c2c2f167def9a775', local_dir='modelos/Qwen2.5-0.5B-Instruct')"
.venv-qlora/Scripts/python datasets/scripts/entrenar_practica.py Qwen2.5 comprension
```

## Resultado de la práctica y su alcance

Prueba de 200 preguntas sobre lugares no usados al entrenar (`entrenamiento_practica/Qwen2.5_comprension/resumen.json`):

| Condición | Aciertos |
|---|---|
| Modelo base | 3 % |
| Modelo base con 4 ejemplos resueltos | 28,5 % |
| Modelo con adaptador QLoRA | 99,5 % |

**No es un resultado de la tesis.** Los datos no están validados por hablantes, y una regla simple
(copiar el nombre anterior a «suyupi» o «mama llaqtapi») acierta el 100 % de esa prueba. Muestra que
el flujo de entrenamiento funciona, no que el modelo comprenda mejor el quechua.
