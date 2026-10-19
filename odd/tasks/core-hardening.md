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
| T2 | S3 | inline | done | `49e793b` — RED 3 fails (2.5 != 5.0) -> GREEN 18/18 |
| T3 | S4 | inline | done | `7006b0a` — RED 3 -> GREEN 21/21; Jaccard + candidates byte-identical to baseline |
| T4 | S1,S2 | inline | done | `aec763f` — RED 7 errors + 2 fails -> GREEN 32/32 |
| T5 | S6 | inline | done | `4ea919c` — RED 9 errors -> GREEN 41/41; full flow byte-identical to baseline |
| T6 | S5 | inline | done | `8bf2322` — RED 6 fails (ValueError not raised) -> GREEN 50/50 |
| T7 | S7 | inline | done | `c8b47d1` — RED 1 import error -> GREEN 54/54 |
| T8 | S8 | inline | done | satisfied by the tests added in T2-T7; no separate commit |
| T9 | S9 | blocked | blocked | needs user decision |
| T10 | S10 | blocked | blocked | needs user decision |
| T11 | S11 | inline | done | README.md — install, run, tests, architecture, data structures, contract |
| T12 | S12 | inline | pending | optional |

Test count went from 16 to 54. All 54 pass under
`python -m unittest discover -s tests -t .`.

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

L5 (2026-10-18, assumption): "like-threshold coherence" (S4) is resolved by computing similarity over
the LIKED SUBSET of each profile, derived by filtering the matrix value, while the bitset keeps meaning
"items rated". The first plan (only set the bit when rating >= threshold) was rejected during design
because it would have dropped low-rated movies from `get_user_ratings`, and therefore from the "Mis
Calificaciones" tab, while their rating badge still rendered. The chosen fix changes no stored
semantics. All three seeded datasets rate >= 4.0, so the demo is unaffected (verified by differential
check, L7).

L6 (2026-10-18, evidence, T2+T3): RED observed before each fix — 3 failures reading `2.5 != 5.0`, then
3 failures including `AttributeError` for the not-yet-existing `like_threshold` kwarg. GREEN 18/18 then
21/21. Differential check against `03cc870` in a `mktemp -d` scratch copy: Jaccard values and candidate
counts identical for all five seeded profiles; only scores moved from the diluted 0.57-1.67 band onto
the 1-5 rating scale (e.g. Ana 1.666667 -> 5.0), and ranking order changed accordingly. That order
change is the intended consequence of fixing S3.

L7 (2026-10-18, evidence, T4+T5): RED 7 errors (`no attribute 'remove'`) + 2 failures, then 9 errors
(`unexpected keyword argument 'profiles'`). GREEN 32/32 then 41/41. Second differential check covering
similarities, candidate counts, rated title lists and their order: byte-identical to the baseline. The
first run of that check failed for a self-inflicted reason — the script called `rated_count()`, which
only exists after T5 — so it was rewritten to use only the baseline API. Recorded because a
differential check that errors out proves nothing.

L8 (2026-10-18, evidence, T6+T7): RED 6 failures all "ValueError not raised", then 1 import error.
GREEN 50/50 then 54/54. A layered smoke test confirmed the real UI paths end to end: imports resolve,
`CatalogView` constructs against a live service, `rate`/`remove_rating` round-trip correctly, and
rating 9.0, movie 999 and user 999 each raise `ValueError`.

L9 (2026-10-18, note): T8 required no separate commit. S8's cases — real deletion, zero rating, invalid
rating, invalid ids, isolated user, normalisation with two or more neighbours — were each written as
the RED test of the task that fixed them, which is the point of the test-first policy. Counting them
as a separate task would have been ceremony.

L10 (2026-10-18, open): the "UI converts int/float without error handling" half of the user's point 2
and point 8 remains unaddressed BY DESIGN, because all 22 conversions live in the five views blocked
by T10. If T10 resolves to "rewire", those call sites need error handling; if it resolves to "delete",
the concern disappears with them. Both are recorded, neither is silently dropped.
