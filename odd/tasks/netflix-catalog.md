# Netflix-style catalog built on hand-made data structures

Objective: turn the recommender into a Netflix-like app where every feature is solved by a hand-written data structure from the course.
Branch: feat/netflix-catalog · Delivery: ask-on-risk · Test runner: `.venv/bin/python -m unittest`

## Specs

- S1 Every structure is implemented by hand in `models/`; no `dict`, `deque` or `list` shortcuts for the structure's own logic (a fixed array of slots is allowed as raw storage). "aprovechando lo maximo de cada estructura de datos, no es obligatorio que todas esten en el proyecto".
- S2 Hash table: title search and id → movie index.
- S3 Doubly linked list + hash table: "Vistos recientemente" as an LRU cache.
- S4 Singly linked list: "Mi lista" (save for later, any order).
- S5 Vector: Top 10 sorted by score.
- S6 Circular list: featured banner that rotates on its own.
- S7 Circular doubly linked list: recommendations carousel with ← → arrows.
- S8 Stack: "Atrás" navigation history and undo last rating.
- S9 Queue: "Cola de reproducción" (renamed from "Ver a continuación"); FIFO, plays the first one added. Each movie has "Reproducir ahora" (bypasses the queue) and "Agregar a la cola". Playback is simulated: player screen with poster/title and a progress bar; "Siguiente" dequeues the next one; finishing a movie feeds the LRU and asks for a rating.
- S10 Polynomial is out of scope (no natural use).
- S11 Keep the responsive layout (bottom bar under 720 px); images/posters are deferred ("despues vemos lo de las imagenes").

## Tasks

- T0 [x] Responsive layout + Spanish genre label · inline · 6473789
- T1 [x] Stage 1: base structures with tests (S1-S9 models) · inline · b6603c4
- T2 [x] Stage 2: controller logic (search, LRU, Mi lista, Top 10, queue, undo, history) · inline
- T3 [ ] Stage 3: Netflix-style screens (banner, carousel, search, back, player) keeping the responsive layout · inline

## Log

- L1 2026-11-16 user: "hagamos esto: Hagamosla reponsiva, que este en español el proyecto, ademas es posible agregar imagenes al proyecto o no, ademas al final dime una cosa, es posible mejorar el proyecto o no (ya que tenemos un recomendador de peliculas, podriamos hacer como tal una app mas o menos como Netflix, pero manteniendo la logica de los archivos que tenemos ahora ya que es para la materia de estructuras de datos)"
- L2 user: structures seen in class: "listas(puntero, vector, circulares, doblemente encadenadas y circulares doblemente encadenada), pilas, cola, tablas hash, matriz dispersa, conjunto y polinomio".
- L3 user: "no, solo me pidio que use todas las que vaya a usar, aprovechando lo maximo de cada estructura de datos, no es obligatorio que todas esten en el proyecto" → polynomial dropped.
- L4 user accepted the 10-structure table, simulated playback, and the "Cola de reproducción" naming: "ok, entonces hagamoslo asi".
- L5 T0 committed as 6473789 on feat/netflix-catalog; suite 127 OK.
- L6 T1 committed b6603c4 (47 tests). Native assess: medium, review_due=false (under_budget).
- L7 T2: search = hash table of title-word prefixes -> BitSet of columns (intersection for several words); top_rated walks SparseMatrix.column (new) into a Vector; banner CircularList; carousel CircularDoublyLinkedList; ProfileSession (LinkedList, LinkedQueue, LRUCache, LinkedStack undo); Navigator (LinkedStack). CatalogService id maps moved from dict to HashTable; differential check found None/1.5 ids raised TypeError instead of ValueError -> fixed (lookups of unsupported key types are absent) and pinned. Suite 207 OK.
