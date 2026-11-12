# Aplicación del seminario a la introducción del plan de tesis

Esta carpeta conserva la extracción de las 37 diapositivas de `main.pdf`, sus imágenes y la presentación que aplica los seis bloques al plan vigente: evaluación del efecto de QLoRA en respuestas breves en quechua sureño, con distinción de las variedades chanka y collao. La introducción aparece como Capítulo I con sus apartados numerados; la presentación hace visible esa estructura y los criterios APA 7 aplicados al manuscrito. La aplicación no incorpora SLM--RAG, que no forma parte del plan actual.

## Archivos

- `extraccion_37_diapositivas.md`: texto y descripción visual de las 37 diapositivas, con enlaces a cada imagen.
- `seminario_extraido.txt`: extracción textual del PDF, conservada como referencia.
- `diapositivas/`: imágenes PNG de las páginas 01 a 37.
- `aplicacion_intro_plan_tesis.tex`: fuente vigente de la presentación; su vista previa se recompila en el editor. La presentación resume la secuencia, no reemplaza la introducción redactada.
- `aplicacion_intro_plan_tesis.pdf`: copia guardada anterior; la fuente `.tex` y la vista previa del editor son las referencias vigentes.
- `introduccion_plan_tesis_fragmento.tex`: esquema de referencia de los apartados de la introducción del plan.
- `build_extraction_report.py`: script para regenerar el informe de extracción.

## Aplicación integrada

La fuente canónica de la introducción es `../Plan de Tesis - Estructura/partes/04Introduccion.tex`, con apoyo de `../Plan de Tesis - Estructura/partes/04AspectosGenerales.tex` y `04Hipotesis.tex`. El esquema aplicado es: 1.1 contexto y problema general; 1.2 tecnología o método; 1.3 vacío; 1.4 problema específico; 1.5 propuesta, objetivos, hipótesis, justificación y alcances; y 1.6 organización de la tesis.

La pregunta, los objetivos y la hipótesis se contrastaron con los apartados del Capítulo I; las variables y la evaluación se alinearon con el Capítulo III, Metodología. La organización vigente es: I Introducción, II Marco teórico y estado del arte, III Metodología y IV Estudio de factibilidad (solo estructura). El contenido desarrollado llega hasta Metodología.

La brecha de investigación permanece provisional hasta completar una búsqueda bibliográfica actualizada. QFT y CKKS se conservan como ejemplos didácticos del seminario y no se presentan como tema de la tesis. La presentación muestra ejemplos de citas narrativas y parentéticas; las referencias citadas aparecen en orden alfabético con sangría francesa. El manuscrito aplica APA 7; las diapositivas conservan su formato visual de presentación.

El plan incluye un resumen en español y un *abstract* en inglés como versión complementaria. APA 7 no obliga a que un trabajo escrito en español tenga el resumen en inglés; la normativa mostrada en el seminario contempla un resumen en castellano y/o en idioma extranjero o nativo. La versión inglesa puede mantenerse como complemento si la facultad la acepta o requiere.

## Fuente de extracción

La extracción proviene de `C:/Users/PC/Downloads/main.pdf`.

Para regenerar el informe, ejecutar desde esta carpeta:

```bash
python build_extraction_report.py
```
