from dataclasses import dataclass
from models.sparse_matrix import SparseMatrix
from models.bitset import BitSet
from models.movie import Movie, CATALOG
from models.recommender import Recommender


@dataclass
class Profile:
    id: int
    name: str
    color: str


PROFILES: list[Profile] = [
    Profile(0, "Ana", "#E50914"),       # Netflix Red
    Profile(1, "Luis", "#2F6FEB"),      # Deep Blue
    Profile(2, "Carlos", "#1A7F37"),    # Forest Green
    Profile(3, "Elena", "#8E24AA"),     # Purple
    Profile(4, "Sofía", "#D97706"),     # Amber
]


class CatalogService:
    """Manages profiles, movies catalog, SparseMatrix, and BitSet user profiles."""

    def __init__(self):
        self.profiles = PROFILES
        self.movies = CATALOG
        self.matrix = SparseMatrix(n_rows=len(self.profiles), n_cols=len(self.movies))
        self.bitsets: dict[int, BitSet] = {p.id: BitSet() for p in self.profiles}
        self.recommender = Recommender(self.matrix, self.bitsets)
        self._seed_initial_ratings()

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
        """Sets rating in SparseMatrix and sets bit in user's BitSet."""
        self.matrix.set(user_id, movie_id, rating)
        self.bitsets[user_id].add(movie_id)

    def remove_rating(self, user_id: int, movie_id: int) -> None:
        """Clears bit from user BitSet and frees the stored cell."""
        self.bitsets[user_id].remove(movie_id)
        self.matrix.remove(user_id, movie_id)

    def get_rating(self, user_id: int, movie_id: int) -> float:
        return self.matrix.get(user_id, movie_id, default=0.0)

    def get_user_ratings(self, user_id: int) -> list[tuple[Movie, float]]:
        """Returns all movies rated by user_id."""
        b = self.bitsets[user_id]
        results = []
        for movie_id in b:
            if movie_id < len(self.movies):
                score = self.get_rating(user_id, movie_id)
                results.append((self.movies[movie_id], score))
        return results

    def get_recommendations(
        self,
        user_id: int,
        k: int = 5,
    ) -> tuple[list[tuple[Movie, float, str]], list[tuple[str, float]], int]:
        """Collaborative filtering using the Recommender model."""
        raw_recs, similars, cand_count = self.recommender.recommend(user_id, k=k)

        # Map similar user ids to Profile names
        sim_names = [(self.profiles[u_id].name, sim) for u_id, sim in similars if u_id < len(self.profiles)]

        # Map recommended items to Movies and build user-friendly reasons
        results = []
        for item_id, score, source_id in raw_recs:
            if item_id < len(self.movies) and source_id < len(self.profiles):
                source_name = self.profiles[source_id].name
                # Find similarity score
                source_sim = next((sim for u_id, sim in similars if u_id == source_id), 0.0)
                reason = f"Le gustó a {source_name} ({source_sim * 100:.0f}% de gustos parecidos)"
                results.append((self.movies[item_id], score, reason))

        return results, sim_names, cand_count
