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
        theme.py        Paleta, tarjetas y utilidades de UI.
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
`Metrics` expone esa comparación y el porcentaje de ahorro.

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

Queda código sin consumidores, conservado a propósito:

- `models/metrics.py` — cálculo de dispersión, memoria densa vs. dispersa y
  ahorro. No lo usa ninguna vista hoy; es la base para volver a mostrar el
  panel de memoria.
- `views/theme.py` — las constantes de paleta y las factorías
  `create_technical_card` / `create_status_badge`. `CatalogView` escribe sus
  colores como literales en lugar de consumir la paleta, así que hoy están sin
  usar. Unificarlos es un refactor de UI, no una corrección.
