# Angela — core correctness hardening

Objective: fix the confirmed correctness defects in the recommender engine and add the missing
test coverage, without changing the app's UI or its public demo behavior.
Branch: `fix/core-correctness` (base: `main` @ 03cc870). Test runner: `python -m unittest discover -s tests -t .`
Delivery: single branch, sequential work-unit commits. No remote exists, so PR chaining is N/A.

## Specs

S1 — `remove_rating` must actually free the cell. Verbatim trigger: "SparseMatrix.set(row,col,0.0) no
elimina el nodo; remove_rating solo pone 0.0, por lo que size, sparsity y memoria quedan incorrectos."
Acceptance: after any sequence of rate/remove_rating, `matrix.size()` equals the number of cells whose
stored value differs from the default (0).

S2 — `SparseMatrix.remove(row, col)` exists, unlinks the node from BOTH the row list and the column
list, decrements `_size`, prunes a header that becomes empty, and returns whether a cell was removed.
Out-of-range coordinates raise `IndexError`, consistent with `set()` and `get()`. Removing an absent
cell is a no-op that returns False and leaves `_size` unchanged.

S3 — The predicted score is the similarity-weighted mean: `Σ(rating × similarity) / Σ(similarity)`.
Verbatim trigger: "Recommender recomienda con rating*similitud y divide por cantidad de usuarios, en
vez de normalizar por suma de similitudes". Acceptance: two neighbours who both rate an item 5.0 with
similarity 0.5 each produce a score of 5.0 (currently 2.5). Adding a more similar neighbour must never
lower the score.

S4 — Similarity and candidate filtering use ONE taste policy. Verbatim context: "Jaccard solo usa
peliculas calificadas y no considera el valor de la calificacion." Decision (assumption): a rating
below the like-threshold is not taste evidence, so it must not set the profile bit. Acceptance: a user
who rates an item 1.0 and another who rates it 5.0 have Jaccard 0.0, not 0.5.

S5 — `CatalogService.rate` validates its inputs. Verbatim trigger: "CatalogService.rate no valida
user_id, movie_id ni rango de rating". Acceptance: unknown user/movie id and a rating outside
[1.0, 5.0] each raise `ValueError` with a message naming the offending argument. Valid ratings
including 4.5 keep working. Assumption: 1.0–5.0 is the valid range because the UI stars are 1..5.

S6 — Public service methods accept `Movie.id` / `Profile.id` and translate them to internal positional
indices explicitly; the code must never assume `id == index`. Acceptance: a catalog whose ids are not
0..n-1 still maps every id to the right movie.

S7 — The like-threshold is a module-level named constant, overridable per call, not a hidden default
buried in a signature.

S8 — Tests cover: real deletion, zero/invalid ratings, invalid ids, isolated user, and normalization
with two or more neighbours. Verbatim trigger: "faltan tests para eliminacion, rating cero, entradas
invalidas, usuarios aislados y normalizacion."

S9 — BLOCKED on user decision. Verbatim trigger: "datos de perfiles/catalogo estan hardcodeados." and
the orphan `data/ratings.csv`. Resolution depends on whether the legacy views are required.

S10 — BLOCKED on user decision. The five legacy views are exported in `views/__init__.py` but imported
nowhere. Delete (1,143 LOC) or rewire — cannot be both, and only the user knows the assignment.

S11 — README with install, run, architecture, and data structures. Verbatim: "no existe README con
instalacion, ejecucion, arquitectura y estructuras de datos."

S12 — Optional, unscheduled: persistence, and refreshing only the visible tab.

## Tasks

| ID | Specs | Route | Status | Evidence |
|----|-------|-------|--------|----------|
| T1 | — | inline | done | git init + baseline `03cc870`, branch `fix/core-correctness` |
| T2 | S3 | inline | pending | |
| T3 | S4 | inline | pending | |
| T4 | S1,S2 | inline | pending | |
| T5 | S6 | inline | pending | |
| T6 | S5 | inline | pending | |
| T7 | S7 | inline | pending | |
| T8 | S8 | inline | pending | |
| T9 | S9 | blocked | blocked | needs user decision |
| T10 | S10 | blocked | blocked | needs user decision |
| T11 | S11 | inline | pending | |
| T12 | S12 | inline | pending | optional |

## Log

L1 (2026-10-18, user): "ayudame a implementar todas las mejoras"

L2 (2026-10-18, user) — the authoritative diagnosis, verbatim:
"1) Prioridad alta: SparseMatrix.set(row,col,0.0) no elimina el nodo; remove_rating solo pone 0.0, por
lo que size, sparsity y memoria quedan incorrectos. 2) Prioridad alta: CatalogService.rate no valida
user_id, movie_id ni rango de rating; la UI convierte directamente int/float y puede lanzar
excepciones. 3) Prioridad alta: Recommender recomienda con rating*similitud y divide por cantidad de
usuarios, en vez de normalizar por suma de similitudes; revisar si la formula actual es consistente.
4) Prioridad media: Jaccard solo usa peliculas calificadas y no considera el valor de la
calificacion. 5) Prioridad media: faltan tests para eliminacion, rating cero, entradas invalidas,
usuarios aislados y normalizacion. 6) Prioridad media: datos de perfiles/catalogo estan hardcodeados.
7) Prioridad baja: no existe README con instalacion, ejecucion, arquitectura y estructuras de datos.
8) Prioridad baja: la UI tiene conversiones directas int/float sin manejo de errores."

L3 (2026-10-18, evidence) — audit before implementation:
- S3 reproduced: two neighbours rating item 4 at 5.0 with similarity 0.5 each yield 2.5, not 5.0.
- S4 reproduced: target 5.0 vs neighbour 1.0 on the same item yields Jaccard 0.5.
- S1 reproduced: after one `remove_rating`, `matrix.size()` = 21 with 20 cells holding a value > 0.
- S5 partially reproduced: `rate` stores rating 99.0 and -3.0 silently, but out-of-range ids DO raise
  `IndexError` via `matrix.set`. The "UI can throw" half of the diagnosis is confined to the five
  legacy views; the only live conversion is `float(i)` over `range(1, 6)` in `catalog_view.py:131`,
  which cannot fail.
- 16/16 existing tests pass. `test_recommender.py:48-53` asserts the WRONG formula
  (`5.0 * 0.5 = 2.5`), so S3 intentionally updates those two assertions and adds a two-neighbour case.
- `.venv` has no pytest; the suite runs under `unittest`.

L4 (2026-10-18, decision): delivery strategy is a single branch with work-unit commits. The ~400-line
PR-chaining guidance cannot apply because the project has no git remote, so there is nothing to chain
PRs into. Recorded rather than skipped silently.

L5 (2026-10-18, assumption): "like-threshold coherence" (S4) is resolved by applying the threshold
when the bit is set, so the profile bitset means "items this user likes", which is what the UI label
"gustos parecidos" already claims. The three seeded rating datasets are all >= 4.0, so the demo output
is unchanged by this policy. If the user prefers binary-Jaccard-over-anything-rated instead, S4 is the
spec to rewrite and T3 is the task to reopen.
