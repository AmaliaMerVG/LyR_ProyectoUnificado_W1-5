# Lógica y Representación II — Proyecto Unificado (Workshops 1 al 5)
## Tema 2: Airline Baggage Tracking & Logistics

Este repositorio integra de forma unificada los cinco talleres del curso sobre el sistema de rastreo y logística de equipaje aeroportuario:

- **`workshop1/`**: Generación de registros de equipaje (`baggage_dataset.json`), estimación de volumen/almacenamiento, QuickSort aleatorizado, Hashing Universal (`UniversalHash`), comparación Chaining vs Power-of-Two-Choices, cota de Markov (`is_priority`) y Panel C.
- **`workshop2/`**: Flujo continuo de escaneos (`baggage_stream_dataset.json`), consultas continuas y ad-hoc, Bloom Filter, muestreo Min-wise, HyperLogLog, AMS Sketch ($F_2$) y Paneles A, B, C.
- **`workshop3/`**: Grafo de rutas entre aeropuertos (`baggage_graph_dataset.json`), matriz de transición $M$, clasificación de estados recurrentes/transitorios, distribución estacionaria $\pi$, PageRank ($d=0.85$), caminata aleatoria no dirigida, 2-SAT (Papadimitriou) y Panel D.
- **`workshop4/`**: Procesamiento distribuido con MapReduce (`mapreduce_runner.py`), Jobs 1 y 2 sobre $\ge 8$ fragmentos y $\ge 2$ workers con validación contra Unit 3, Natural Join S11, análisis de Shuffle con/sin Combiner ($1\times, 2\times, 4\times \to 10\times$), cálculo de $r$ y $q$ ($R=1,2,4,8$), mitigación de *skewed hot key* mediante *salting* ($P=1,2,4,8$) y Paneles E–F.
- **`workshop5/`**: Representación de vuelos mediante $k$-shingles ($k=5$) y vectores de ocupación z-score (`flight_similarity_dataset.json`), distancias (Jaccard, Cosine, L1, L2) y correlación con LCS (Unit 5), Random Hyperplanes ($n=16,32,64,128$), Hashed Shingles S23 ($B=2^8, 2^{10}, 2^{12}$) reutilizando el Hashing Universal de Unit 1, diseño de umbrales S25 ($b=20, r=5$) sobre el runner MapReduce de Unit 4, vecinos Top-5 por método con prueba de desenlace `lost_frac` y Paneles G–J.
- **`unified_pipeline.py`**: Orquestador maestro que genera los datos (si aún no existen) y ejecuta en cadena W1 -> W2 -> W3 -> W4 -> W5.
- **`unified_dashboard.py`**: Genera `unified_dashboard_panels_A_to_J.png` integrando los Paneles A hasta J con los datos reales de todas las unidades.

### Ejecución rápida
```bash
pip install -r requirements.txt
python unified_pipeline.py
```
