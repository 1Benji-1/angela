# Angela — core correctness hardening

Objective: fix the confirmed correctness defects in the recommender engine and add the missing
test coverage, without changing the app's UI or its public demo behavior.
Branch: `fix/core-correctness` (base: `main` @ 03cc870). Test runner: `python -m unittest discover -s tests -t .`
Delivery: single branch, sequential work-unit commits. No remote exists, so PR chaining is N/A.

## Specs

S1 — `remove_rating` must actually free the cell. Verbatim trigger: "SparseMatrix.set(row,col,0.0) no
elimina el nodo; remove_rating solo pone 0.0, por lo que size, sparsity y memoria quedan incorrectos."
Acceptance: after any sequence of rate/remove_rating, `matrix.size()` equals the number of cells whose
stored value differs from the default (0); and the raw setter honours the same rule, so
`SparseMatrix.set(r, c, 0)` stores no node and cannot create a default-valued cell. The second clause
was added during L11 verification: the first fix covered only the removal path, leaving the user's
literal trigger (`set(row, col, 0.0)`) reproducible on the raw matrix.

S2 — `SparseMatrix.remove(row, col)` exists, unlinks the node from BOTH the row list and the column
list, decrements `_size`, prunes a header that becomes empty, and returns whether a cell was removed.
Out-of-range coordinates raise `IndexError`, consistent with `set()` and `get()`. Removing an absent
cell is a no-op that returns False and leaves `_size` unchanged.

S3 — The predicted score is the similarity-weighted mean: `Σ(rating × similarity) / Σ(similarity)`.
Verbatim trigger: "Recommender recomienda con rating*similitud y divide por cantidad de usuarios, en
vez de normalizar por suma de similitudes". Acceptance: two neighbours who both rate an item 5.0 with
similarity 0.5 each produce a score of 5.0 (currently 2.5), and the value matches a hand-computed
`Σ(r·s)/Σs` for cases with differing similarities and ratings.

CORRECTION (L11, independent verification): this spec originally also demanded that "adding a more
similar neighbour must never lower the score". That clause was ARITHMETICALLY FALSE and is withdrawn.
A weighted mean cannot satisfy it: target score 5.0 from a sim-0.4 neighbour plus a MORE similar
sim-0.8 neighbour rating 3.8 yields 4.2. Pulling the mean toward a lukewarm consensus is correct
behaviour, not a defect. The true invariant is that a neighbour rating AT OR ABOVE the current score
never lowers it; the counterexample is pinned by
`tests/test_core_hardening_probes.py::TestWeightedMean::test_more_similar_lukewarm_neighbour_is_characterised`.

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

S9 — RESOLVED (L14). Verbatim trigger: "datos de perfiles/catalogo estan hardcodeados." Decision: the
legacy views were not required, so nothing would ever read `data/ratings.csv`. It duplicated
`_seed_initial_ratings` verbatim across 20 rows and was read by no code path, so it was deleted.
`PROFILES` and `CATALOG` stay module constants on purpose: they are a curated demo dataset.
`CatalogService` now accepts injection for any other dataset, which is the part that actually made the
hardcoding a problem. Reopen if the assignment requires CSV import.

S10 — RESOLVED (L14). The five legacy views were deleted (1,143 LOC): rewire was rejected because
nothing in the live app referenced them. Acceptance: the modules are no longer importable, `views/`
no longer advertises them, and the live views still construct.

S11 — README with install, run, architecture, and data structures. Verbatim: "no existe README con
instalacion, ejecucion, arquitectura y estructuras de datos."

S12 — Optional, unscheduled: persistence, and refreshing only the visible tab.

S13 — An injected catalog with duplicate ids must be rejected rather than silently collapsed. Added
during L11: making the catalog injectable (S6) introduced a path where two profiles sharing an id leave
one row unreachable through `_profile_row`. Acceptance: `CatalogService` raises `ValueError` when
`profiles` or `movies` contain a repeated id.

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
| T9 | S9 | inline | done | orphan CSV deleted; catalogs stay curated constants, service is injectable |
| T10 | S10 | inline | done | 5 legacy views deleted; 4 new import-surface tests |
| T11 | S11 | inline | done | README.md — install, run, tests, architecture, data structures, contract |
| T12 | S12 | inline | pending | optional |
| T13 | S1 | inline | done | set(r,c,0) stores nothing; added during L11 verification |
| T14 | S13 | inline | done | duplicate-id guard; added during L11 verification |
| T15 | — | delegated | done | verifier's 31 probes committed as `tests/test_core_hardening_probes.py` |

Test count went from 16 to 94: 16 baseline -> 54 after T1-T11 -> 90 after T13-T15 -> 94 after T9/T10.
All 94 pass under `python -m unittest discover -s tests -t .`. The 31 verifier probes were RED at the
baseline (the file import-errors on `LIKE_THRESHOLD`), so they are not vacuous.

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
and point 8 remains unaddressed BY DESIGN, because 20 of the 21 conversions live in the five views
blocked by T10 (the 21st is `catalog_view.py:131` `float(i)` over `range(1, 6)`, which cannot fail).
If T10 resolves to "rewire", those call sites need error handling; if it resolves to "delete", the
concern disappears with them. Both are recorded, neither is silently dropped.

L11 (2026-10-18, verification): an independent verifier ran the whole feature against the baseline in a
scratch copy. Result: NO BLOCKERS; S1-S8 and S11 PASS; S9/S10 not implemented by design. It reproduced
54/54, and showed that against unmodified `03cc870` source exactly 15 of the 54 tests pass and all 15
are pre-existing, so the 39 added/changed tests are genuinely RED. It confirmed the differential check
independently: similarities, similarity names, candidate counts and each profile's rated title list
and order are byte-identical; only scores/ranking moved. It wrote 31 additional probe tests covering
mid-list unlink, header pruning at head/middle/tail, 300-op interleaved remove/set fuzz, and hand-
computed `Σ(r·s)/Σs` values; those are committed as `tests/test_core_hardening_probes.py` (T15).

L12 (2026-10-18, corrections — the verifier caught four of MY errors, all recorded rather than
quietly edited):
1. S3's monotonicity clause was arithmetically false. Withdrawn and corrected in place above; the
   counterexample is now a committed test.
2. S1 was only half-fixed. `set(r, c, 0.0)` still created a node, so the user's literal trigger was
   reproducible on the raw matrix even though the service path was clean. Fixed in T13.
3. The T5 and T6 commits are contaminated: L7 claims "GREEN 41/41" but the tree at `4ea919c` runs 50
   tests with 6 failures, because T6's validation tests were staged into T5's commit. Root cause: the
   T5 `git add -A`/commit and the T6 test-file edit were issued in the same batch, so the edit landed
   before the commit captured the tree. The RED/GREEN sequence still holds (6x "ValueError not raised"
   at `4ea919c` -> 50/50 at `8bf2322`), but the commit boundary is not the one the Log claimed.
   Lesson: never batch a `git add -A` with an edit that belongs to the next work unit.
4. Smaller factual errors in the Log: L6 said "3 failures including AttributeError" for T3, it was
   TypeError; L7 said "RED 9 errors" for T5, the verifier observed 18; L10 said "all 22 conversions",
   the real count is 21. None change a verdict, all were wrong as written.
The Log is left readable end to end, with the wrong numbers visible here rather than rewritten, so the
correction is auditable.

L13 (2026-10-18, advisory accepted): writes of unknown ids now raise `ValueError` where the baseline
returned a default (`get_rating(12345, 100)`: 0.0 -> ValueError). Unavoidable consequence of S6's
explicit translation and documented in the README. Unreachable from the live UI, which only passes
service-owned ids. Named so the change is not discovered later as a surprise.

L14 (2026-10-18, user decision): asked whether the five legacy views were required by the assignment
or were leftovers. User, verbatim: "las puedes eliminar nomas". Deleting them made `data/ratings.csv`
unambiguous: with no `DataView` there is no CSV-import path, and the file was read by nothing, so it
went too (recoverable from `03cc870` if needed).

Test-first note for T9/T10: there is no meaningful runnable RED for a pure deletion. The proportionate
substitute was a structural check — 4 tests in `tests/test_view_imports.py` asserting the modules are
gone, the package no longer advertises them, the live exports survive, and the live views still
construct. Two of them were RED before the deletion and GREEN after, so the change is pinned rather
than merely asserted.

Structural evidence for T9/T10 after the deletion (commit f79f4d9):
- Zero residual references across every file type, not just `.py`. The five module names and the five
  class names survive only in `tests/test_view_imports.py`, the README and this log, on purpose.
- `data/` no longer exists; nothing ever read the CSV.
- All 14 source modules import.
- The composition root composes with a fake page: `AppView` builds a container, starts on
  `profile_select`, moves to `catalog` on profile selection (overlay gets the detail dialog), toggles
  theme (`dark_mode` flips, `bgcolor` follows) and returns to `profile_select`. `CatalogView` builds and
  reports 4 rated movies. `main.main` is importable.
This is a structural check, NOT an independent verification. The verifier ran on the pre-deletion state;
the deletion itself was checked here with the commands above, so the verified state and the final state
differ by exactly this one reviewed-by-evidence deletion.

Risk line for f79f4d9: item 3 (removed exports from `views/__init__.py`) and item 1 (deleted
`data/ratings.csv`) were both considered on their letter and both ruled out in substance, not by
default: nothing consumes the removed exports (grep-proven across all file types) and the deletion was
the user's explicit request, which item 3 excludes; the CSV was an unused verbatim duplicate of
`_seed_initial_ratings`, recoverable with `git show 03cc870:data/ratings.csv`. Native assess over
03cc870..f79f4d9 returned `medium` / `under_budget`, so no native review is due. Declared as
`Risk: none` with the candidates named, rather than silently omitted.

Consequence measured, NOT acted on: once the views were gone, 17 of the 19 symbols in `views/theme.py`
had zero consumers (7 uses of `safe_update` and 6 of `FONT_MONO` are the only live ones). The cause is
that `CatalogView` writes its colours as inline literals instead of consuming the palette. Trimming the
palette or wiring `CatalogView` to it are both design decisions with visible UI consequences, and
neither was authorized, so both are recorded in the README under "Pendientes conocidos" instead of being
taken silently. `models/metrics.py` was already dead before this change for the same reason.
