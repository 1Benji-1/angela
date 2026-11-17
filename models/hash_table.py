class _Entry:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, next_entry):
        self.key = key
        self.value = value
        self.next = next_entry


class HashTable:
    """Hash table with separate chaining.

    Each bucket is a linked chain of entries, so colliding keys coexist. When
    the load factor (entries / buckets) passes 0.75 the bucket array doubles
    and every entry is rehashed, which keeps put, get and remove O(1) on
    average. Backs title search and the id → movie index.
    """

    MAX_LOAD_FACTOR = 0.75

    def __init__(self, capacity: int = 16):
        self._capacity = max(1, capacity)
        self._buckets = [None] * self._capacity
        self._size = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    @staticmethod
    def _hash_key(key) -> int:
        """Polynomial rolling hash for strings; integers hash to themselves.

        Strings are hashed here rather than with hash() so buckets do not
        change between runs (Python randomizes string hashes per process).
        """
        if isinstance(key, int):
            return abs(key)
        if isinstance(key, str):
            h = 0
            for ch in key:
                h = (h * 31 + ord(ch)) & 0xFFFFFFFF
            return h
        raise TypeError(f"clave no soportada: {type(key).__name__}")

    def _index(self, key) -> int:
        return self._hash_key(key) % self._capacity

    def put(self, key, value):
        i = self._index(key)
        entry = self._buckets[i]
        while entry is not None:
            if entry.key == key:
                entry.value = value
                return
            entry = entry.next
        self._buckets[i] = _Entry(key, value, self._buckets[i])
        self._size += 1
        if self.load_factor() > self.MAX_LOAD_FACTOR:
            self._resize(self._capacity * 2)

    def get(self, key, default=None):
        """Value for key; a key of an unsupported type can never be stored, so it is absent."""
        try:
            entry = self._buckets[self._index(key)]
        except TypeError:
            return default
        while entry is not None:
            if entry.key == key:
                return entry.value
            entry = entry.next
        return default

    def remove(self, key) -> bool:
        try:
            i = self._index(key)
        except TypeError:
            return False
        previous = None
        entry = self._buckets[i]
        while entry is not None:
            if entry.key == key:
                if previous is None:
                    self._buckets[i] = entry.next
                else:
                    previous.next = entry.next
                self._size -= 1
                return True
            previous = entry
            entry = entry.next
        return False

    def load_factor(self) -> float:
        return self._size / self._capacity

    def items(self):
        for head in self._buckets:
            entry = head
            while entry is not None:
                yield entry.key, entry.value
                entry = entry.next

    def keys(self):
        for key, _ in self.items():
            yield key

    def values(self):
        for _, value in self.items():
            yield value

    def __contains__(self, key) -> bool:
        sentinel = _MISSING
        return self.get(key, sentinel) is not sentinel

    def __len__(self) -> int:
        return self._size

    def _resize(self, new_capacity: int):
        old_buckets = self._buckets
        self._capacity = new_capacity
        self._buckets = [None] * new_capacity
        for head in old_buckets:
            entry = head
            while entry is not None:
                i = self._index(entry.key)
                self._buckets[i] = _Entry(entry.key, entry.value, self._buckets[i])
                entry = entry.next


_MISSING = object()
