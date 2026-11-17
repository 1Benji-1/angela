from models.linked_list import LinkedList
from models.linked_queue import LinkedQueue
from models.linked_stack import LinkedStack
from models.lru_cache import LRUCache

RECENTLY_WATCHED_CAPACITY = 10


class ProfileSession:
    """Per-profile state: Mi lista, the play queue, history and undo.

    Every collection stores movie ids and resolves them through the service,
    so a movie is never duplicated across structures.

    - Mi lista            -> LinkedList  (save in any order, remove anywhere)
    - Cola de reproducción -> LinkedQueue (plays in arrival order)
    - Vistos recientemente -> LRUCache    (hash table + doubly linked list)
    - Deshacer calificación -> LinkedStack (last rating is undone first)
    """

    def __init__(self, service, profile_id: int):
        self._service = service
        self.profile_id = profile_id
        self._my_list = LinkedList()
        self._queue = LinkedQueue()
        self._recent = LRUCache(RECENTLY_WATCHED_CAPACITY)
        self._undo = LinkedStack()
        self._now_playing_id = None

    # Mi lista
    def toggle_my_list(self, movie_id: int) -> bool:
        """Adds the movie, or removes it if already saved. True means added."""
        if self._my_list.remove(movie_id):
            return False
        self._my_list.append(movie_id)
        return True

    def in_my_list(self, movie_id: int) -> bool:
        return movie_id in self._my_list

    def my_list(self) -> list:
        return [self._service.movie_by_id(i) for i in self._my_list]

    # Cola de reproducción
    def enqueue(self, movie_id: int) -> bool:
        """Adds the movie at the end of the queue. False if already queued."""
        if movie_id in self._queue:
            return False
        self._queue.enqueue(movie_id)
        return True

    def queue(self) -> list:
        return [self._service.movie_by_id(i) for i in self._queue]

    def play_next(self):
        """Dequeues the first movie added and starts it; None if the queue is empty."""
        if self._queue.is_empty():
            return None
        self._now_playing_id = self._queue.dequeue()
        return self.now_playing

    def play_now(self, movie_id: int):
        """Starts a movie directly, leaving the queue untouched."""
        self._now_playing_id = movie_id
        return self.now_playing

    @property
    def now_playing(self):
        if self._now_playing_id is None:
            return None
        return self._service.movie_by_id(self._now_playing_id)

    def finish_playback(self):
        """Ends the current movie and records it in Vistos recientemente."""
        if self._now_playing_id is None:
            return None
        movie_id = self._now_playing_id
        self._now_playing_id = None
        self._recent.access(movie_id, movie_id)
        return self._service.movie_by_id(movie_id)

    # Vistos recientemente
    def recently_watched(self) -> list:
        return [self._service.movie_by_id(i) for i in self._recent.recent()]

    # Calificaciones con deshacer
    def rate(self, movie_id: int, rating: float) -> None:
        previous = self._service.get_rating(self.profile_id, movie_id)
        self._service.rate(self.profile_id, movie_id, rating)
        self._undo.push((movie_id, previous))

    def can_undo(self) -> bool:
        return not self._undo.is_empty()

    def undo_last_rating(self) -> bool:
        """Restores the rating that the last rate() replaced."""
        if self._undo.is_empty():
            return False
        movie_id, previous = self._undo.pop()
        if previous > 0:
            self._service.rate(self.profile_id, movie_id, previous)
        else:
            self._service.remove_rating(self.profile_id, movie_id)
        return True
