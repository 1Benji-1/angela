class Vector:
    """Dynamic array over a fixed block of slots.

    Indexing is O(1). When the block is full it doubles and copies, so append
    is O(1) amortized. sort() is a stable merge sort, O(n log n). Backs the
    Top 10, which needs ordering and access by position.
    """

    def __init__(self, capacity: int = 8):
        self._capacity = max(1, capacity)
        self._slots = [None] * self._capacity
        self._size = 0

    @property
    def capacity(self) -> int:
        return self._capacity

    def append(self, value):
        if self._size == self._capacity:
            self._grow()
        self._slots[self._size] = value
        self._size += 1

    def first(self, k: int) -> "Vector":
        """A new vector with the first k values (fewer if there are fewer)."""
        result = Vector(capacity=max(1, k))
        for i in range(min(k, self._size)):
            result.append(self._slots[i])
        return result

    def sort(self, key=None, reverse: bool = False):
        """Stable merge sort in place."""
        if key is None:
            key = _identity
        buffer = [None] * self._size
        self._merge_sort(0, self._size, key, reverse, buffer)

    def __getitem__(self, index: int):
        self._check(index)
        return self._slots[index]

    def __setitem__(self, index: int, value):
        self._check(index)
        self._slots[index] = value

    def __iter__(self):
        for i in range(self._size):
            yield self._slots[i]

    def __len__(self) -> int:
        return self._size

    def _check(self, index: int):
        if not 0 <= index < self._size:
            raise IndexError("índice fuera de rango")

    def _grow(self):
        self._capacity *= 2
        new_slots = [None] * self._capacity
        for i in range(self._size):
            new_slots[i] = self._slots[i]
        self._slots = new_slots

    def _merge_sort(self, lo, hi, key, reverse, buffer):
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        self._merge_sort(lo, mid, key, reverse, buffer)
        self._merge_sort(mid, hi, key, reverse, buffer)

        left, right, out = lo, mid, lo
        while left < mid and right < hi:
            a, b = key(self._slots[left]), key(self._slots[right])
            # Taking from the left on ties keeps the sort stable.
            take_right = a < b if reverse else b < a
            if take_right:
                buffer[out] = self._slots[right]
                right += 1
            else:
                buffer[out] = self._slots[left]
                left += 1
            out += 1
        while left < mid:
            buffer[out] = self._slots[left]
            left += 1
            out += 1
        while right < hi:
            buffer[out] = self._slots[right]
            right += 1
            out += 1
        for i in range(lo, hi):
            self._slots[i] = buffer[i]


def _identity(value):
    return value
