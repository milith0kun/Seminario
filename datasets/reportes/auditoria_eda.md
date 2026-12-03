# Auditoría de las fuentes conservadas (generado por `scripts/auditoria_eda.py`; no editar a mano)

Tokenizador: Qwen2.5-0.5B-Instruct rev. `7ae5576`. ¿Qwen3-0.6B produce los mismos tokens?: **sí** (vocabulario compartido).
Las columnas de variedad son heurísticas no verificadas por hablantes.

## 1. Inventario y calidad

| Fuente | Clase | Filas | Vacías | Dup. | Tokens p50 / p95 | Tok/car. | Tok/palabra | Letras no quechuas | Líneas es/en | Licencia | Uso en el plan |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---|---|
| MURI-IT input | A (con reservas) | 5290 | 0 | 677 | 31 / 64 | 0.407 | 3.29 | 0.106 | 0.138 | Apache-2.0 (ficha HF) | Notebook de limpieza/EDA y prueba técnica; no es corpus de la tesis |
| MURI-IT output | A (con reservas) | 5290 | 0 | 0 | 103 / 417 | 0.43 | 3.61 | 0.088 | 0.015 | Apache-2.0 (ficha HF) | Notebook de limpieza/EDA y prueba técnica; no es corpus de la tesis |
| Llamacha/Lectura-favorita-quechua-cusco-2019 | B | 1329 | 331 | 91 | 12 / 37 | 0.436 | 4.02 | 0.033 | 0.015 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/acuerdo_nacional_2014 | B | 1613 | 249 | 305 | 33 / 45 | 0.401 | 3.7 | 0.076 | 0.037 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/amerindia_1999 | B | 1380 | 120 | 70 | 24 / 36 | 0.359 | 2.83 | 0.219 | 0.352 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/camara_comercio_2008 | B | 390 | 65 | 0 | 49 / 97 | 0.402 | 3.98 | 0.075 | 0.012 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/cc100-quechua | B | 112851 | 26601 | 17631 | 23 / 109 | 0.436 | 3.79 | 0.053 | 0.004 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/cosude2009-2011 | B | 538 | 2 | 21 | 46 / 108 | 0.421 | 4.13 | 0.038 | 0.006 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/dw_2019 | B | 854 | 0 | 11 | 37 / 84 | 0.408 | 3.83 | 0.07 | 0.015 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/focus_2007 | B | 220 | 0 | 1 | 48 / 97 | 0.418 | 4.08 | 0.017 | 0.023 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/focus_2008 | B | 492 | 249 | 0 | 51 / 101 | 0.432 | 4.25 | 0.018 | 0.004 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/fondo_monetario_internacional_2010 | B | 498 | 4 | 0 | 63 / 141 | 0.348 | 2.79 | 0.191 | 0.415 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/fundacion_aypanankuna_2008 | B | 440 | 0 | 3 | 39 / 87 | 0.405 | 3.9 | 0.079 | 0.016 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/gregorio_condori_mamani | B | 185 | 0 | 0 | 37 / 349 | 0.407 | 3.55 | 0.078 | 0.005 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/lecturas-favoritas-quechua-chanka-2019 | B | 1321 | 350 | 89 | 12 / 36 | 0.423 | 3.78 | 0.04 | 0.025 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/microsoft_2021 | B | 179 | 44 | 37 | 31 / 216 | 0.387 | 3.59 | 0.052 | 0.0 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/nanotecnologia_2016 | B | 606 | 110 | 12 | 14 / 29 | 0.344 | 2.52 | 0.227 | 0.312 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/normatividad_ana_2013 | B | 5837 | 772 | 467 | 10 / 16 | 0.319 | 2.3 | 0.298 | 0.372 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/oscar-quz | B | 491 | 0 | 66 | 65 / 99 | 0.424 | 3.42 | 0.059 | 0.006 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/poder_jucial_peru | B | 246 | 13 | 0 | 33 / 95 | 0.349 | 3.34 | 0.145 | 0.094 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/que_community_2017-sentences | B | 21139 | 0 | 134 | 31 / 78 | 0.438 | 3.79 | 0.063 | 0.025 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/tatoeba | B | 428 | 0 | 2 | 10 / 19 | 0.438 | 3.64 | 0.041 | 0.0 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/tierra_vive_religion | B | 21483 | 1353 | 1885 | 16 / 30 | 0.345 | 2.19 | 0.315 | 0.475 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/unesco_2020 | B | 2612 | 483 | 199 | 29 / 43 | 0.392 | 3.66 | 0.091 | 0.012 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| Llamacha/wikimedia | B | 276 | 0 | 3 | 26 / 109 | 0.411 | 4.09 | 0.139 | 0.069 | Apache-2.0 en HF; derechos de cada texto de origen sin documentar | Apoyo léxico/ortográfico; las lecturas MINEDU 2019 (cusco/chanka) sirven de referencia de variedad |
| AmericasNLP dev.quy | B | 996 | 0 | 0 | 22 / 57 | 0.398 | 3.5 | 0.06 | 0.009 | No declarada | Solo control de contaminación |
| AmericasNLP dict.quy | B | 9643 | 0 | 3037 | 6 / 24 | 0.457 | 3.94 | 0.012 | 0.001 | No declarada | Léxico de apoyo |
| AmericasNLP extra:Bolivian_constitution | B/D | 2193 | 0 | 2 | 37 / 106 | 0.398 | 3.8 | 0.098 | 0.008 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLP extra:Flores | B/D | 2009 | 0 | 0 | 53 / 89 | 0.404 | 3.62 | 0.055 | 0.006 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLP extra:OPUS | B/D | 718 | 0 | 11 | 14 / 71 | 0.418 | 3.59 | 0.056 | 0.0 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLP extra:Peruvian_constitution | B/D | 1276 | 0 | 70 | 31 / 100 | 0.425 | 3.83 | 0.035 | 0.003 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLP extra:udhr-quh | B/D | 91 | 11 | 0 | 36 / 86 | 0.439 | 4.04 | 0.059 | 0.0 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLP extra:udhr-quy | B/D | 91 | 11 | 0 | 36 / 86 | 0.439 | 4.04 | 0.059 | 0.0 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLP extra:udhr-quz | B/D | 91 | 11 | 0 | 36 / 86 | 0.439 | 4.04 | 0.059 | 0.0 | No declarada; la parte FLORES tiene CC BY-SA 4.0 y acceso restringido en su origen | Solo referencia; no entrenar con FLORES ni constituciones bolivianas |
| AmericasNLI quy | B | 2986 | 0 | 995 | 24 / 65 | 0.405 | 3.51 | 0.054 | 0.008 | CC BY-SA 4.0 (ficha HF) | Control de contaminación |
| RosettIA chanka | B | 1012 | 0 | 17 | 11 / 20 | 0.436 | 4.09 | 0.04 | 0.0 | CC BY 4.0 (ficha HF); la fuente permite reproducir citando | Léxico y fórmulas de saludo; dominio jurídico excluido del plan |

Clases: A = candidata a pregunta-respuesta; B = auxiliar lingüística; C = referencia; D = restringida o inadecuada.

## 2. Ortografía y rasgos de variedad (heurístico)

| Fuente | -kuna | -cuna (antiguo) | w- | hu+vocal (antiguo) | Aspiradas/glotalizadas | -chka- (quy) | -sha- (quz) | Variedad heurística por línea |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MURI-IT input | 937 | 0 | 2401 | 70 | 1704 | 608 | 166 | indeterminada 3524, mixta? 21, quy? 505, quz? 1240 |
| MURI-IT output | 14036 | 11 | 13209 | 278 | 18329 | 584 | 22 | indeterminada 1117, quy? 99, quz? 4074 |
| Llamacha/Lectura-favorita-quechua-cusco-2019 | 76 | 0 | 203 | 1 | 420 | 70 | 0 | indeterminada 641, quy? 49, quz? 308 |
| Llamacha/acuerdo_nacional_2014 | 449 | 0 | 339 | 3 | 3 | 11 | 0 | indeterminada 1350, quy? 11, quz? 3 |
| Llamacha/amerindia_1999 | 28 | 0 | 132 | 18 | 34 | 3 | 0 | indeterminada 1230, quy? 3, quz? 27 |
| Llamacha/camara_comercio_2008 | 71 | 0 | 244 | 0 | 270 | 59 | 0 | indeterminada 138, quy? 18, quz? 169 |
| Llamacha/cc100-quechua | 28210 | 10 | 46172 | 431 | 89858 | 3452 | 706 | indeterminada 41037, mixta? 2, quy? 1198, quz? 44013 |
| Llamacha/cosude2009-2011 | 237 | 0 | 428 | 0 | 650 | 70 | 0 | indeterminada 173, quy? 16, quz? 347 |
| Llamacha/dw_2019 | 157 | 0 | 652 | 0 | 505 | 126 | 0 | indeterminada 448, quy? 51, quz? 355 |
| Llamacha/focus_2007 | 108 | 0 | 146 | 0 | 331 | 25 | 0 | indeterminada 55, quy? 7, quz? 158 |
| Llamacha/focus_2008 | 83 | 0 | 135 | 0 | 445 | 50 | 0 | indeterminada 53, quy? 2, quz? 188 |
| Llamacha/fondo_monetario_internacional_2010 | 199 | 0 | 216 | 0 | 658 | 77 | 0 | indeterminada 250, quy? 5, quz? 239 |
| Llamacha/fundacion_aypanankuna_2008 | 140 | 0 | 329 | 0 | 344 | 31 | 0 | indeterminada 220, quy? 17, quz? 203 |
| Llamacha/gregorio_condori_mamani | 68 | 0 | 230 | 0 | 478 | 0 | 41 | indeterminada 65, quz? 120 |
| Llamacha/lecturas-favoritas-quechua-chanka-2019 | 68 | 0 | 174 | 1 | 5 | 78 | 0 | indeterminada 891, quy? 75, quz? 5 |
| Llamacha/microsoft_2021 | 146 | 0 | 251 | 0 | 40 | 33 | 0 | indeterminada 94, quy? 12, quz? 29 |
| Llamacha/nanotecnologia_2016 | 40 | 0 | 31 | 2 | 140 | 0 | 2 | indeterminada 400, quz? 96 |
| Llamacha/normatividad_ana_2013 | 156 | 0 | 46 | 1 | 32 | 2 | 4 | indeterminada 5028, quy? 2, quz? 35 |
| Llamacha/oscar-quz | 155 | 0 | 330 | 16 | 264 | 48 | 0 | indeterminada 301, quy? 41, quz? 149 |
| Llamacha/poder_jucial_peru | 61 | 0 | 87 | 1 | 84 | 9 | 0 | indeterminada 156, quy? 7, quz? 70 |
| Llamacha/que_community_2017-sentences | 1734 | 4 | 16447 | 101 | 12975 | 1319 | 10 | indeterminada 12236, quy? 882, quz? 8021 |
| Llamacha/tatoeba | 18 | 0 | 78 | 0 | 22 | 7 | 3 | indeterminada 397, quy? 7, quz? 24 |
| Llamacha/tierra_vive_religion | 272 | 0 | 912 | 35 | 1672 | 0 | 3 | indeterminada 18701, quz? 1429 |
| Llamacha/unesco_2020 | 640 | 0 | 509 | 0 | 129 | 196 | 2 | indeterminada 1826, quy? 182, quz? 121 |
| Llamacha/wikimedia | 70 | 0 | 97 | 1 | 105 | 15 | 0 | indeterminada 206, quy? 5, quz? 65 |
| AmericasNLP dev.quy | 129 | 0 | 280 | 0 | 21 | 199 | 0 | indeterminada 797, quy? 180, quz? 19 |
| AmericasNLP dict.quy | 291 | 0 | 2236 | 7 | 173 | 622 | 1 | indeterminada 8878, quy? 595, quz? 170 |
| AmericasNLP extra:Bolivian_constitution | 437 | 0 | 812 | 1 | 3494 | 0 | 0 | indeterminada 421, quz? 1772 |
| AmericasNLP extra:Flores | 950 | 3 | 1480 | 1 | 228 | 428 | 7 | indeterminada 1497, mixta? 2, quy? 321, quz? 189 |
| AmericasNLP extra:OPUS | 142 | 0 | 184 | 0 | 205 | 53 | 2 | indeterminada 543, quy? 36, quz? 139 |
| AmericasNLP extra:Peruvian_constitution | 294 | 0 | 635 | 2 | 1385 | 0 | 0 | indeterminada 466, quz? 810 |
| AmericasNLP extra:udhr-quh | 4 | 0 | 28 | 0 | 35 | 0 | 0 | indeterminada 55, quz? 25 |
| AmericasNLP extra:udhr-quy | 4 | 0 | 28 | 0 | 35 | 0 | 0 | indeterminada 55, quz? 25 |
| AmericasNLP extra:udhr-quz | 4 | 0 | 28 | 0 | 35 | 0 | 0 | indeterminada 55, quz? 25 |
| AmericasNLI quy | 348 | 0 | 943 | 0 | 55 | 620 | 0 | indeterminada 2384, quy? 551, quz? 51 |
| RosettIA chanka | 35 | 0 | 238 | 7 | 4 | 104 | 1 | indeterminada 905, quy? 102, quz? 5 |

## 3. Manifiesto de archivos (tamaño y sha256)

| Archivo | Bytes | sha256 |
|---|---:|---|
| americas_nli_quy/README.md | 18220 | `a4aec189277a0a862b5410f384efb0c1346ab692b449d0eba3a4975ceb56563b` |
| americas_nli_quy/quy/test-00000-of-00001.parquet | 40858 | `741df884950981010ec64e4826fb6a990d336ca0b1ccf936d8789dc1fd5fc474` |
| americas_nli_quy/quy/validation-00000-of-00001.parquet | 44815 | `d8475ad23b027008dadba25a0b209a78e89994e8385e7eb1d9e76110f07b3c3f` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/README.md | 3651 | `f13c76618c6ff5d8d32cdaf89825cab7e9c0036ed6bb1fa2d7d5bf9d016e10dc` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/dev.es | 65632 | `a09f2c7d93bf2e3b9e9b18d71b279e5554c7cc02db6363f85abdbb231db04da5` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/dev.quy | 65872 | `0a3af37e96e923e874a1239ce181864bc71ed743f5520c50daaf66111e1e57a0` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/dict.es | 226252 | `abe24b4f79c4f0307729c717f8af4d96641a94324029ac9484de7348949ee854` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/dict.quy | 206518 | `525f0c6db9094cf434df2169f685bc1b21d27c65e6d737e0c39b82bfadce737b` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/extra.tsv | 1620009 | `36bfc27ce872124630a839ff4bad53b5750b4ee68efe75da700dc600c33f7a61` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/parallel_data/es-quy/dict_misc.quy-es.es | 201884 | `046718eb637ebb72abdc0bfcab1d8059c624bd84c98163f9e7701bf281dec240` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/parallel_data/es-quy/dict_misc.quy-es.quy | 184996 | `ffa68412ad3ab3d32b84f3460137b91c10e342f2125894c710253e81d5e5d513` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/parallel_data/es-quy/minedu.quy-es.es | 24368 | `92b589ad2d995894cccdaf5878631729f1075a21f34dd38050c7a3e163c7b3f1` |
| americasnlp2025/ST1_MachineTranslation/data/quechua-spanish/parallel_data/es-quy/minedu.quy-es.quy | 21521 | `be4379112e87bdfac9efac07919d1bc9faed434b66c00d21a37ed54f3efdf7c1` |
| llamacha_por_fuente/.gitattributes | 1174 | `40e650854e43f5d4a0efaa68f487161e1226e22bc5480bd0effa0a8dadb5b848` |
| llamacha_por_fuente/Lectura-favorita-quechua-cusco-2019.txt | 36238 | `24377b5336e11807b4ae902a80fa204fd574e00f973d883777dd608c8f1faf49` |
| llamacha_por_fuente/README.md | 4676 | `2def8d758843b46a89659c7a16c8b8356c7f79ad8699efb489691d79490b29ff` |
| llamacha_por_fuente/acuerdo_nacional_2014.txt | 92157 | `56156c07d1cd4853d4d28ee0efe748a9d3ed89aaa9580dbc5b19cb4fffa62aba` |
| llamacha_por_fuente/amerindia_1999.txt | 78422 | `1a01de4a9a44ba63b828df069d112da0cd93eaea0a9ab0d68535d0b63486c95a` |
| llamacha_por_fuente/camara_comercio_2008.txt | 43339 | `845e223a539a36672339de53c1bc1454b767e2fde359783e3e9f711020e427b5` |
| llamacha_por_fuente/cc100-quechua.txt | 7791169 | `838281ca6bce621dc9d70558267b6d7afa67e8fa92ecb1ca291e79f303267afd` |
| llamacha_por_fuente/cosude2009-2011.txt | 65115 | `bff23bef72cd0c1e47df5c478cb091a4934de4374756c6e1343b92da2fcf157f` |
| llamacha_por_fuente/dw_2019.txt | 86893 | `c608c8bbd27458ca87a89021b60956fd6f9dc14162b9e02fcc8dfc55ba5eb6ef` |
| llamacha_por_fuente/focus_2007.txt | 26893 | `5fb3e06ce87dd267ba283fdd63c91e9a3ce880eec1ceb90f0ec8f01c6fa77d85` |
| llamacha_por_fuente/focus_2008.txt | 30880 | `fded1c76c788e7adfccd663be3432af3464e8e9578c61dc80adc08a2a4b628df` |
| llamacha_por_fuente/fondo_monetario_internacional_2010.txt | 100543 | `0c00681d3e4243a958b52a403c5f504f7927e157a834d4926aa5c1a9b3ee356d` |
| llamacha_por_fuente/fundacion_aypanankuna_2008.txt | 49212 | `8c0f73051cc66d59b6553d53fd1d0afc86381f47b1f2594c42d01bb1a1f7369f` |
| llamacha_por_fuente/gregorio_condori_mamani.txt | 40007 | `d7030f6f901dc292bd3837de4771b5017eae91faa053e8c3de72c8d5766a2457` |
| llamacha_por_fuente/lecturas-favoritas-quechua-chanka-2019.txt | 34819 | `e1126d25dc8795a4950ecaab61f707b68a8dc8a1e99a97c23a1661ce29c6c823` |
| llamacha_por_fuente/microsoft_2021.txt | 24054 | `330db8978f2e21b606fbfff66ae27237c4d36e470e63711803867974e0e44b3f` |
| llamacha_por_fuente/nanotecnologia_2016.txt | 22304 | `8f75b25479f639dd84be76573fe05761338af051cdf23ac8f919714a734d1421` |
| llamacha_por_fuente/normatividad_ana_2013.txt | 170875 | `59586cd1be0840bc3bbfb13af53dbc20b9cdc74e5ff3593894b13c9287033eda` |
| llamacha_por_fuente/oscar-quz.txt | 79141 | `5cacea01130c02d46653637e6bdb958714961b4ce644c75698aa8b34c5f6f241` |
| llamacha_por_fuente/poder_jucial_peru.txt | 28948 | `1cccbf94fb5c4c4e6a07f8e31391b03e8487c439470bcc018ac7acd5ecd6934e` |
| llamacha_por_fuente/que_community_2017-sentences.txt | 1732696 | `1e01bdd3f630032a0ad2dd967b445997f8d1ee8004d481e6798e77adad6b67d9` |
| llamacha_por_fuente/tatoeba.txt | 11307 | `da144cda96a7e37373bc1e0bc17b748a7ff671d8993dfd7d2c7bf5fc16bbc2a7` |
| llamacha_por_fuente/tierra_vive_religion.txt | 936916 | `603ddbfb517b7e83043d474b5a0cc86706ae47fd872805bd673d353458c9c147` |
| llamacha_por_fuente/unesco_2020.txt | 137662 | `52c69b882462e13481aa7f83ae2886f3882cdbcd76d7dca773b7f30d80c73a37` |
| llamacha_por_fuente/wikimedia.txt | 28906 | `0cb96605fd4c05c873f3f42cc54c1d4fc52cc1022bff5453617ecacc5a59b0b7` |
| muri_it_quechua.jsonl | 3534967 | `01766512362b42dafa60a35d1556d0b5851e667e4908390ff0d97e143f0358f0` |
| rosettia_chanka/.gitattributes | 2567 | `71a003904f22e95f845e001bb67f81f06a3c6697bfc65c9cba0c8a9b09518982` |
| rosettia_chanka/README.md | 7062 | `51eed5a645d29fcaed67eec7be18ca0591d1480bc3239311e8441eb63ac3320a` |
| rosettia_chanka/clean_chanka/manual_quechua_chanka_glossary_entries.parquet | 29451 | `0bcb754c217948f2bcf70503af37709b5c9665a310d590072067370f640e5a37` |
| rosettia_chanka/clean_chanka/manual_quechua_chanka_glossary_simple_terms.parquet | 13894 | `344a147874ff12f8b1f809b29b4938966592209e564035229820cff97f5e13a0` |
| rosettia_chanka/clean_chanka/manual_quechua_chanka_parallel_alternative_splits.parquet | 19183 | `ca303c0e20440858691e05bb31da81937b7bdc0d3eca579bd75647b95706bda3` |
| rosettia_chanka/clean_chanka/manual_quechua_chanka_parallel_reviewed.parquet | 86832 | `e14014d1f5f7b406c133ddb71a0cc7164b4ec2e8e352e73d339d465521f07060` |
| rosettia_chanka/clean_chanka/manual_quechua_chanka_parallel_training_ready_augmented.parquet | 88858 | `39b9f21501f9f9de65b21a8b9111376497e155a2d465f6fca5ade38672e0b437` |
| rosettia_chanka/metadata/americasnlp_quechua_spanish.md | 1915 | `0e9ebc9d590e803fb401e67ddc2f422af7d366f67d95851d655dcdcc232c15a3` |
| rosettia_chanka/metadata/americasnlp_quechua_spanish_preprocess_report.md | 896 | `f69f35ef6839d411e98c964fd6ce3d108b07c428fa044890e029a05062147d2e` |
| rosettia_chanka/metadata/dataset_building.md | 6283 | `8ae1ab04a7e0788507580deb95ace638652749bbad045f23af19538208446887` |
| rosettia_chanka/metadata/manual_quechua_chanka_administracion_justicia_2014.md | 3656 | `973b914bbfbd0481dbde3428770a80d5963a747068ff2555cc65760bb6b5e1f8` |
| rosettia_chanka/metadata/manual_review_report.md | 787 | `389061173551b9f14c98eebba42300d3e1fbb1e68bb636e0f8d75feeb8fee940` |
| rosettia_chanka/metadata/somosnlp_dirty_preprocess_report.md | 748 | `e0866213caa4d462b3e3c8421782eea9e6626988525374c188d34c9ecb957861` |
| rosettia_chanka/metadata/somosnlp_spanish_to_quechua_dirty.md | 2293 | `92b04de45f92deac553c7fb2fb56610f82f66c1585a0dceae2f3a6613861d8ea` |
| rosettia_chanka/metadata/source_inventory_chanka.md | 11190 | `a9d11829e2c770eded1b5aec3aeafd90c2a6def4000474e16240d54a3f371b7e` |
