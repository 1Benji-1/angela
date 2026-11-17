# Angela — Plataforma de Recomendación de Películas

Aplicación de escritorio en Python con Flet que recomienda películas mediante
filtrado colaborativo basado en usuarios. El motor de recomendación está
construido sobre dos estructuras de datos propias —una **matriz dispersa
ortogonal** y un **BitSet**— en lugar de librerías numéricas, de modo que la
complejidad algorítmica y el consumo de memoria son inspeccionables.

## Requisitos

- Python 3.10 o superior (desarrollado y verificado con 3.13.5)
- Las dependencias de `requirements.txt`:
  - `flet==0.84.0` — framework de UI
  - `dex-framework==84.0.2` — envoltorio de componentes Flet

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`dex-framework` se distribuye en PyPI, por lo que `pip install -r
requirements.txt` funciona en una máquina limpia.

## Ejecución

```bash
python main.py
```

Los pósters se descargan en tiempo de ejecución desde el CDN de imágenes de
[TMDB](https://www.themoviedb.org) (`image.tmdb.org`), así que necesitan
conexión a internet. Sin conexión, cada tarjeta muestra el color de su género
en lugar del póster y la app sigue funcionando.

## Tests

La suite usa `unittest` de la biblioteca estándar; no requiere dependencias
adicionales.

```bash
python -m unittest discover -s tests -t .
```

## Arquitectura

Separación en tres capas, con las dependencias apuntando siempre hacia los
modelos:

```
main.py
  └── views/            Presentación (Flet). No contiene lógica de negocio.
        app_view.py     Raíz: elige entre selector de perfil y catálogo.
        profile_view.py Pantalla "¿Quién está viendo?".
        catalog_view.py Catálogo, recomendaciones y calificaciones.
        theme.py        Utilidades de UI (fuente monoespaciada y safe_update).
  └── controllers/      Orquestación y contrato de la aplicación.
        catalog_service.py  Fachada entre la UI y los modelos.
  └── models/           Estructuras de datos y algoritmos. Sin dependencia de Flet.
        sparse_matrix.py  Matriz dispersa ortogonal.
        bitset.py         Vector de bits.
        movie.py          Película, catálogo y máscaras de género.
        recommender.py    Filtrado colaborativo.
        metrics.py        Métricas de ocupación y memoria.
```

`views/` nunca importa `models/` directamente: todo pasa por
`CatalogService`, que es el único punto donde se validan las entradas.

## Estructuras de datos

### `SparseMatrix` — matriz dispersa ortogonal

Representa la matriz usuarios × películas sin almacenar los ceros. Cada fila y
cada columna con al menos una celda tiene un `Header`; cada `Header` encabeza
una lista enlazada ordenada por índice. Un mismo `Node` participa de **dos**
listas a la vez mediante sus punteros `right` (siguiente columna de la misma
fila) y `down` (siguiente fila de la misma columna).

- `set(row, col, value)` — inserta o sobrescribe, manteniendo el orden.
- `get(row, col, default=0)` — consulta; devuelve `default` si la celda no existe.
- `remove(row, col)` — desenlaza el nodo de **ambas** listas, decrementa el
  contador y descarta el encabezado que quede vacío. Devuelve si la celda existía.
- `size()` — cantidad de celdas ocupadas.

Las coordenadas fuera de rango lanzan `IndexError` en las tres operaciones.

La ventaja frente a una matriz densa es el costo: una matriz densa de
`U × P` celdas pasa a `O(U + P)` encabezados más `O(celdas ocupadas)` nodos.
`Metrics` expone esa comparación y el porcentaje de ahorro; la barra lateral
del catálogo lo muestra para la matriz en uso.

### `BitSet` — vector de bits

Un entero de precisión arbitraria de Python usado como vector de bits, sin
límite práctico de tamaño. Cada usuario mantiene un `BitSet` con las películas
que calificó.

- `add(i)` / `remove(i)` / `contains(i)`
- `intersection` / `union` / `difference` / `symmetric_difference`
- `count()` — cantidad de bits encendidos
- `jaccard(other)` — `|A ∩ B| / |A ∪ B|`

### Máscaras de bits de género

Cada `Movie` guarda sus géneros como una máscara de 8 bits, con un bit por
género. `has_genre()` y `has_any_genre()` resuelven la pertenencia con un solo
AND bit a bit, en lugar de recorrer listas de etiquetas.

## Algoritmo de recomendación

1. **Perfil de gustos.** Para cada usuario se toman las películas que calificó
   con `rating >= LIKE_THRESHOLD` (por defecto `3.5`). La calificación vive en
   la matriz dispersa; el `BitSet` registra qué se calificó.
2. **Similitud.** Se calcula el coeficiente de Jaccard entre el perfil del
   usuario objetivo y el de cada otro usuario, sobre los conjuntos de gustos.
3. **Candidatos.** Se recorren los gustos de los vecinos con similitud > 0 y se
   descartan las películas que el usuario objetivo ya calificó.
4. **Puntaje.** Cada candidato se puntúa con la **media ponderada por
   similitud**:

   ```
   score(p) = Σ (rating(vecino, p) × similitud(vecino)) / Σ similitud(vecino)
   ```

   Normalizar por la masa de similitud mantiene el puntaje en la escala de
   calificación (1–5) y evita que un vecino adicional diluya el resultado.
5. **Ordenamiento.** Se devuelven las `k` mejores, junto con el usuario más
   similar que aportó cada una, para poder explicar la recomendación en la UI.

`LIKE_THRESHOLD` es un único valor compartido por la similitud y el filtro de
candidatos: aplicarlo en un solo lado haría que ambos criterios se
contradijeran.

## Contrato de `CatalogService`

- Los métodos públicos hablan en `Profile.id` y `Movie.id`. Internamente la
  matriz y el recomendador son **posicionales**; la traducción pasa siempre por
  `_row()` / `_col()`. Nada depende de que un id coincida con su índice.
- Un id desconocido lanza `ValueError`.
- `rate()` valida la calificación antes de modificar cualquier estado y rechaza
  lo que quede fuera de la escala `1.0`–`5.0` (`MIN_RATING` / `MAX_RATING`) con
  `ValueError`. Una llamada rechazada no deja cambios.
- `remove_rating()` libera la celda de verdad: no deja una celda en cero, por
  lo que `size()` y las métricas de ocupación no cuentan calificaciones borradas.

## Pendientes conocidos

Cinco vistas de una versión anterior (`data_view`, `ratings_view`,
`sparse_matrix_view`, `bitset_view`, `recommendations_view`) ya fueron
eliminadas: `CatalogView` las había reemplazado y no las importaba nadie.

La paleta y las factorías de tarjetas que quedaban sin consumidores en
`views/theme.py` también se eliminaron. No eran "la paleta que la UI ignora":
solo tres de sus quince constantes coincidían con un color realmente en uso, y
por casualidad. Las otras doce eran tokens de GitHub Primer (`#0D1117`,
`#2F6FEB`, `#CF222E`, …) de un diseño anterior más sobrio, mientras
`CatalogView` usa una paleta estilo Netflix con literales Tailwind/slate
(`#111827`, `#2563EB`, `#E50914`). Cablearlas no habría sido una limpieza sino
repintar la aplicación entera, así que el módulo quedó reducido a `FONT_MONO` y
`safe_update`.

`models/metrics.py` ya tiene consumidor: la barra lateral del catálogo muestra
ocupación, memoria densa contra dispersa y el ahorro. Con los datos de demo
actuales (5 usuarios × 15 películas, 20 celdas ocupadas) el resultado es
**negativo**: 1120 B en dispersa contra 600 B en densa, porque el costo por
nodo todavía no se amortiza y la matriz no es lo bastante dispersa. Es una
propiedad de los datos de demo, y el propio panel lo aclara en pantalla.

Queda un refactor de UI sin hacer: `CatalogView` escribe sus colores como
literales en vez de consumir una fuente única. Unificarlos sigue siendo un
refactor, no una corrección.
