from dataclasses import dataclass

# Bitmask definitions for movie genres
GENRE_ACTION = 1 << 0       # 1
GENRE_COMEDY = 1 << 1       # 2
GENRE_DRAMA = 1 << 2        # 4
GENRE_SCIFI = 1 << 3        # 8
GENRE_THRILLER = 1 << 4     # 16
GENRE_ROMANCE = 1 << 5      # 32
GENRE_ANIMATION = 1 << 6    # 64
GENRE_HORROR = 1 << 7       # 128

GENRE_MAP = {
    GENRE_ACTION: ("Acción", "#8B1E1E"),        # Dark Crimson
    GENRE_COMEDY: ("Comedia", "#9C6B17"),       # Dark Amber
    GENRE_DRAMA: ("Drama", "#1D477C"),          # Deep Navy
    GENRE_SCIFI: ("Ciencia Ficción", "#1B5E50"),# Dark Teal
    GENRE_THRILLER: ("Suspenso", "#3E2763"),    # Deep Purple
    GENRE_ROMANCE: ("Romance", "#8A2A56"),      # Wine
    GENRE_ANIMATION: ("Animación", "#256338"),  # Forest
    GENRE_HORROR: ("Terror", "#31353D"),        # Charcoal
}


# Posters are loaded from TMDB's image CDN at runtime; w342 is enough for cards.
POSTER_BASE_URL = "https://image.tmdb.org/t/p/w342/"


@dataclass
class Movie:
    id: int
    title: str
    genre_mask: int
    year: int
    description: str
    poster_url: str | None = None

    def has_genre(self, genre_bit: int) -> bool:
        """Bitwise AND to verify if movie contains a specific genre."""
        return (self.genre_mask & genre_bit) == genre_bit

    def has_any_genre(self, mask: int) -> bool:
        """Bitwise OR/AND to check if movie matches any genre in mask."""
        return (self.genre_mask & mask) > 0

    def get_genre_labels(self) -> list[str]:
        """Returns readable genre names present in genre_mask."""
        return [label for bit, (label, _) in GENRE_MAP.items() if (self.genre_mask & bit) != 0]

    def get_primary_color(self) -> str:
        """Returns the color representing the movie's primary genre."""
        for bit, (_, color) in GENRE_MAP.items():
            if (self.genre_mask & bit) != 0:
                return color
        return "#21262D"


# Sample curated catalog
CATALOG: list[Movie] = [
    Movie(0, "Inception", GENRE_SCIFI | GENRE_THRILLER, 2010, "Un ladrón que roba secretos corporativos a través de los sueños recibe una tarea inversa.", POSTER_BASE_URL + "xlaY2zyzMfkhk0HSC5VUwzoZPU1.jpg"),
    Movie(1, "The Dark Knight", GENRE_ACTION | GENRE_THRILLER | GENRE_DRAMA, 2008, "Batman enfrenta al Joker en una batalla por el alma de Gotham.", POSTER_BASE_URL + "qJ2tW6WMUDux911r6m7haRef0WH.jpg"),
    Movie(2, "Interstellar", GENRE_SCIFI | GENRE_DRAMA, 2014, "Un equipo de exploradores viaja a través de un agujero de gusano para salvar a la humanidad.", POSTER_BASE_URL + "yQvGrMoipbRoddT0ZR8tPoR7NfX.jpg"),
    Movie(3, "The Matrix", GENRE_SCIFI | GENRE_ACTION, 1999, "Un hacker descubre la verdadera naturaleza de su realidad y su rol en la guerra.", POSTER_BASE_URL + "dXNAPwY7VrqMAo51EKhhCJfaGb5.jpg"),
    Movie(4, "Pulp Fiction", GENRE_THRILLER | GENRE_DRAMA, 1994, "Las vidas de dos matones, una esposa de gángster y un boxeador se entrelazan.", POSTER_BASE_URL + "vQWk5YBFWF4bZaofAbv0tShwBvQ.jpg"),
    Movie(5, "Forrest Gump", GENRE_DRAMA | GENRE_ROMANCE, 1994, "Las presidencias de Kennedy y Johnson a través de los ojos de un hombre de buen corazón.", POSTER_BASE_URL + "saHP97rTPS5eLmrLQEcANmKrsFl.jpg"),
    Movie(6, "The Grand Budapest Hotel", GENRE_COMEDY | GENRE_DRAMA, 2014, "Las aventuras de un conserje legendario en un famoso hotel europeo.", POSTER_BASE_URL + "eWdyYQreja6JGCzqHWXpWHDrrPo.jpg"),
    Movie(7, "Spirited Away", GENRE_ANIMATION | GENRE_DRAMA, 2001, "Una niña ingresa a un mundo de dioses, brujas y espíritus.", POSTER_BASE_URL + "39wmItIWsg5sZMyRUHLkWBcuVCM.jpg"),
    Movie(8, "Superbad", GENRE_COMEDY, 2007, "Dos amigos intentan comprar alcohol para una fiesta antes de graduarse.", POSTER_BASE_URL + "ek8e8txUyUwd2BNqj6lFEerJfbq.jpg"),
    Movie(9, "Alien", GENRE_SCIFI | GENRE_HORROR, 1979, "La tripulación de una nave comercial se encuentra con una forma de vida letal.", POSTER_BASE_URL + "vfrQk5IPloGg1v9Rzbh2Eg3VGyM.jpg"),
    Movie(10, "Parasite", GENRE_THRILLER | GENRE_DRAMA, 2019, "Una familia sin trabajo se infiltra astutamente en la vida de una familia rica.", POSTER_BASE_URL + "7IiTTgloJzvGI1TAYymCfbfl3vT.jpg"),
    Movie(11, "Whiplash", GENRE_DRAMA, 2014, "Un joven baterista de jazz es llevado al límite por un instructor despiadado.", POSTER_BASE_URL + "7fn624j5lj3xTme2SgiLCeuedmO.jpg"),
    Movie(12, "Spider-Man: Into the Spider-Verse", GENRE_ANIMATION | GENRE_ACTION, 2018, "Miles Morales se convierte en Spider-Man y une fuerzas con héroes de otras dimensiones.", POSTER_BASE_URL + "iiZZdoQBEYBv6id8su7ImL0oCbD.jpg"),
    Movie(13, "Get Out", GENRE_HORROR | GENRE_THRILLER, 2017, "Un joven afroamericano visita la misteriosa finca familiar de su novia.", POSTER_BASE_URL + "tFXcEccSQMf3lfhfXKSU9iRBpa3.jpg"),
    Movie(14, "La La Land", GENRE_ROMANCE | GENRE_DRAMA | GENRE_COMEDY, 2016, "Un pianista y una aspirante a actriz navegan sus carreras en Los Ángeles.", POSTER_BASE_URL + "qEXy82LN57vO6OCey6HAdkBCiCH.jpg"),
]
