# Grafo de temarios: normas, peso en el examen y búsqueda inversa

Orden de ejecución (necesita acceso a www.boe.es):

1. `python3 scripts/grafo/normas.py` — enlace tema → norma (números y diccionario `referencia/normas_alias.csv`), con tramo (títulos, artículos).
2. `python3 scripts/grafo/normas_boe.py` — ficha oficial de cada norma en la legislación consolidada del BOE, vigencia y norma que la deroga.
3. `python3 scripts/grafo/examen.py` — estructura del examen leída de las bases (BOE) y peso de cada tema en la nota de la oposición. `examen.py BOE-A-…` imprime el análisis de una convocatoria.
   Después, `python3 scripts/grafo/pesos_externos.py`: peso de los temarios externos (`referencia/pesos_externos.csv`), que no están en el BOE.
4. `python3 scripts/grafo/construir.py` — ley → convocatorias con peso, fuente y aviso de derogada.

Fuente del peso: `bases` (las bases reparten las preguntas por parte o bloque), `estimado` (las bases dicen qué ejercicios puntúan y qué parte del temario cubren; dentro, reparto igual entre temas), `sin_peso` (el tema está en el temario pero ningún ejercicio que puntúa lo examina), `sin_bases` (no se han podido leer: hoy, temarios que no vienen del BOE).

Fase 2 (contenidos y coincidencias, sin red):

5. `python3 scripts/grafo/contenidos.py` — agrupa los temas que dicen lo mismo con otras palabras en contenidos canónicos (MinHash + agrupación por líder, Jaccard ≥ 0,6, sin encadenar).
6. `python3 scripts/grafo/coincidencias.py [--puestos data/puestos/asignaciones.csv.gz]` — afinidad entre temarios a tres niveles (contenido, norma, materia) ponderada por el peso en el examen; familias de temario (se cubren mutuamente ≥ 60 %); núcleo de normas y contenidos por puesto del catálogo (PR #4: el fichero de asignaciones está en esa rama).
