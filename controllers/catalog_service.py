import unicodedata
from dataclasses import dataclass
from models.sparse_matrix import SparseMatrix
from models.bitset import BitSet
from models.hash_table import HashTable
from models.vector import Vector
from models.circular_list import CircularList
from models.circular_doubly_linked_list import CircularDoublyLinkedList
from models.movie import Movie, CATALOG
from models.recommender import LIKE_THRESHOLD, Recommender
from controllers.profile_session import ProfileSession


@dataclass
class Profile:
    id: int
    name: str
    color: str


# Ratings live on the 1-5 star scale the UI exposes.
MIN_RATING = 1.0
MAX_RATING = 5.0


PROFILES: list[Profile] = [
    Profile(0, "Ana", "#E50914"),       # Netflix Red
    Profile(1, "Luis", "#2F6FEB"),      # Deep Blue
    Profile(2, "Carlos", "#1A7F37"),    # Forest Green
    Profile(3, "Elena", "#8E24AA"),     # Purple
    Profile(4, "Sofía", "#D97706"),     # Amber
]


class CatalogService:
    """Manages profiles, movies catalog, SparseMatrix, and BitSet user profiles.

    The matrix and the recommender are POSITIONAL: a row is a slot in
    ``profiles`` and a column is a slot in ``movies``. Public methods speak in
    ``Profile.id`` and ``Movie.id``, and every crossing goes through ``_row``
    and ``_col``, so nothing depends on an id happening to equal its index.
    """

    def __init__(self, profiles=None, movies=None, initial_ratings=None):
        self.profiles = list(PROFILES if profiles is None else profiles)
        self.movies = list(CATALOG if movies is None else movies)

        # id -> matrix slot, and id -> object, all in hand-made hash tables.
        self._profile_row = HashTable()
        for row, profile in enumerate(self.profiles):
            self._profile_row.put(profile.id, row)
        self._movie_col = HashTable()
        self._movies_by_id = HashTable()
        for col, movie in enumerate(self.movies):
            self._movie_col.put(movie.id, col)
            self._movies_by_id.put(movie.id, movie)

        # A duplicated id would make one of the two rows unreachable through the
        # maps, which is silent data loss rather than a visible error.
        if len(self._profile_row) != len(self.profiles):
            raise ValueError("profiles contiene ids duplicados")
        if len(self._movie_col) != len(self.movies):
            raise ValueError("movies contiene ids duplicados")

        self.matrix = SparseMatrix(n_rows=len(self.profiles), n_cols=len(self.movies))
        # Keyed by matrix row, matching the positional matrix and recommender.
        self.bitsets: dict[int, BitSet] = {
            row: BitSet() for row in range(len(self.profiles))
        }
        self.recommender = Recommender(self.matrix, self.bitsets)

        self._title_index = self._build_title_index()
        self._sessions = HashTable()  # profile id -> ProfileSession

        if initial_ratings is None:
            self._seed_initial_ratings()
        else:
            for user_id, movie_id, rating in initial_ratings:
                self.rate(user_id, movie_id, rating)

    def _row(self, user_id: int) -> int:
        """Translates a Profile.id into its matrix row. Never assume id == index."""
        row = self._profile_row.get(user_id)
        if row is None:
            raise ValueError(f"user_id desconocido: {user_id!r}")
        return row

    def _col(self, movie_id: int) -> int:
        """Translates a Movie.id into its matrix column. Never assume id == index."""
        col = self._movie_col.get(movie_id)
        if col is None:
            raise ValueError(f"movie_id desconocido: {movie_id!r}")
        return col

    def _seed_initial_ratings(self):
        """Pre-seeds ratings so recommendations and Jaccard similarity work immediately."""
        seeds = [
            # Ana (SciFi & Thriller lover)
            (0, 0, 5.0),  # Inception
            (0, 1, 4.5),  # The Dark Knight
            (0, 2, 5.0),  # Interstellar
            (0, 3, 4.0),  # The Matrix
            # Luis (Similar to Ana, also rated Pulp Fiction & Parasite)
            (1, 0, 4.5),  # Inception
            (1, 2, 4.0),  # Interstellar
            (1, 4, 5.0),  # Pulp Fiction
            (1, 10, 5.0), # Parasite
            # Carlos (Animation & Drama)
            (2, 5, 4.5),  # Forrest Gump
            (2, 6, 4.0),  # Grand Budapest Hotel
            (2, 7, 5.0),  # Spirited Away
            (2, 12, 4.5), # Spider-Man Spider-Verse
            # Elena (Drama, Romance & Horror)
            (3, 5, 4.0),  # Forrest Gump
            (3, 9, 4.5),  # Alien
            (3, 13, 5.0), # Get Out
            (3, 14, 4.0), # La La Land
            # Sofía (Eclectic: Thriller & Animation)
            (4, 1, 4.0),  # The Dark Knight
            (4, 7, 4.5),  # Spirited Away
            (4, 10, 4.0), # Parasite
            (4, 11, 5.0), # Whiplash
        ]
        for u, m, r in seeds:
            self.rate(u, m, r)

    def rate(self, user_id: int, movie_id: int, rating: float) -> None:
        """Validates the rating, then stores it and sets the bit in the user's BitSet.

        Validation runs before any mutation, so a rejected rating leaves the
        matrix and the bitset exactly as they were.
        """
        if not isinstance(rating, (int, float)):
            raise ValueError(f"rating debe ser numérico: {rating!r}")
        if not MIN_RATING <= rating <= MAX_RATING:
            raise ValueError(
                f"rating fuera del rango [{MIN_RATING}, {MAX_RATING}]: {rating!r}"
            )

        row = self._row(user_id)
        col = self._col(movie_id)
        self.matrix.set(row, col, rating)
        self.bitsets[row].add(col)

    def remove_rating(self, user_id: int, movie_id: int) -> None:
        """Clears bit from user BitSet and frees the stored cell."""
        row = self._row(user_id)
        col = self._col(movie_id)
        self.bitsets[row].remove(col)
        self.matrix.remove(row, col)

    def get_rating(self, user_id: int, movie_id: int) -> float:
        return self.matrix.get(self._row(user_id), self._col(movie_id), default=0.0)

    def rated_count(self, user_id: int) -> int:
        """Number of movies this user has rated."""
        return self.bitsets[self._row(user_id)].count()

    def get_user_ratings(self, user_id: int) -> list[tuple[Movie, float]]:
        """Returns all movies rated by user_id."""
        row = self._row(user_id)
        results = []
        for col in self.bitsets[row]:
            score = self.matrix.get(row, col, default=0.0)
            results.append((self.movies[col], score))
        return results

    def get_recommendations(
        self,
        user_id: int,
        k: int = 5,
        like_threshold: float = LIKE_THRESHOLD,
    ) -> tuple[list[tuple[Movie, float, str]], list[tuple[str, float]], int]:
        """Collaborative filtering using the Recommender model.

        ``like_threshold`` is the taste policy shared by similarity and
        candidate filtering; it is a named default rather than a hidden one.
        """
        row = self._row(user_id)
        raw_recs, similars, cand_count = self.recommender.recommend(
            row, k=k, like_threshold=like_threshold
        )

        # The recommender works in matrix slots; translate back to the domain.
        # Map similar user rows to Profile names
        sim_names = [(self.profiles[sim_row].name, sim) for sim_row, sim in similars]

        # Map recommended items to Movies and build user-friendly reasons
        results = []
        for col, score, source_row in raw_recs:
            source_name = self.profiles[source_row].name
            # Find similarity score
            source_sim = next((sim for sim_row, sim in similars if sim_row == source_row), 0.0)
            reason = f"Le gustó a {source_name} ({source_sim * 100:.0f}% de gustos parecidos)"
            results.append((self.movies[col], score, reason))

        return results, sim_names, cand_count

    # ------------------------------------------------------------------
    # Lookup and search (hash table + set)
    # ------------------------------------------------------------------

    def movie_by_id(self, movie_id: int) -> Movie | None:
        return self._movies_by_id.get(movie_id)

    def _build_title_index(self) -> HashTable:
        """Maps every prefix of every title word to the set of its columns.

        "the matrix" stores "t", "th", "the", "m", "ma", ... each pointing to a
        BitSet of movie columns. Typing a prefix is then one hash lookup
        instead of a scan over every title.
        """
        index = HashTable()
        for col, movie in enumerate(self.movies):
            for word in _words(movie.title):
                for end in range(1, len(word) + 1):
                    prefix = word[:end]
                    columns = index.get(prefix)
                    if columns is None:
                        columns = BitSet()
                        index.put(prefix, columns)
                    columns.add(col)
        return index

    def search(self, query: str) -> list[Movie]:
        """Movies whose title has a word starting with each query word.

        Each query word is one hash lookup; several words intersect their
        sets, so "the gra" keeps only titles matching both. Results follow
        catalog order. Case and accents are ignored.
        """
        terms = _words(query)
        if not terms:
            return []
        matches = None
        for term in terms:
            columns = self._title_index.get(term)
            if columns is None:
                return []
            matches = columns if matches is None else matches.intersection(columns)
        return [self.movies[col] for col in matches]

    # ------------------------------------------------------------------
    # Rankings (matrix columns + vector, circular lists)
    # ------------------------------------------------------------------

    def top_rated(self, k: int = 10) -> Vector:
        """The k best movies as (movie, average, votes), in a Vector.

        Each average walks one column of the sparse matrix, touching only the
        users who rated that movie. Unrated movies are left out. Ties on the
        average go to the movie with more votes, then to catalog order.
        """
        ranking = Vector(capacity=len(self.movies))
        for col, movie in enumerate(self.movies):
            total, votes = 0.0, 0
            for _, value in self.matrix.column(col):
                total += value
                votes += 1
            if votes:
                ranking.append((movie, total / votes, votes))
        # Two stable passes: votes first, then average, so votes break ties.
        ranking.sort(key=lambda entry: entry[2], reverse=True)
        ranking.sort(key=lambda entry: entry[1], reverse=True)
        return ranking.first(k)

    def featured_banner(self, k: int = 5) -> CircularList:
        """The top k movies on a circular list the banner rotates through."""
        banner = CircularList()
        for movie, _, _ in self.top_rated(k):
            banner.append(movie)
        return banner

    def recommendation_carousel(self, user_id: int, k: int = 8) -> CircularDoublyLinkedList:
        """Recommendations on a circular doubly linked list for the ← → carousel."""
        carousel = CircularDoublyLinkedList()
        for movie, _, _ in self.get_recommendations(user_id, k=k)[0]:
            carousel.append(movie)
        return carousel

    # ------------------------------------------------------------------
    # Per-profile sessions
    # ------------------------------------------------------------------

    def session(self, user_id: int) -> ProfileSession:
        """The profile's session (Mi lista, cola, recientes, deshacer), created once."""
        self._row(user_id)  # rejects unknown profiles
        current = self._sessions.get(user_id)
        if current is None:
            current = ProfileSession(self, user_id)
            self._sessions.put(user_id, current)
        return current


def _words(text: str) -> list[str]:
    """Lowercase, accent-free alphanumeric words of text."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    plain = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    words, current = [], ""
    for ch in plain:
        if ch.isalnum():
            current += ch
        elif current:
            words.append(current)
            current = ""
    if current:
        words.append(current)
    return words

