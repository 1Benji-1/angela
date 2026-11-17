class _Node:
    __slots__ = ("value", "prev", "next")

    def __init__(self, value):
        self.value = value
        self.prev = None
        self.next = None


class CircularDoublyLinkedList:
    """Circular doubly linked list with a cursor.

    Moves forward and backward forever: next() after the last node lands on
    the first, previous() before the first lands on the last. Backs the
    recommendations carousel and its ← → arrows.
    """

    def __init__(self):
        self._head = None
        self._cursor = None
        self._size = 0

    def append(self, value):
        """Inserts value just before the head, i.e. at the end of the lap."""
        node = _Node(value)
        if self._head is None:
            node.prev = node.next = node
            self._head = self._cursor = node
        else:
            last = self._head.prev
            node.prev = last
            node.next = self._head
            last.next = node
            self._head.prev = node
        self._size += 1

    def current(self):
        self._require_items()
        return self._cursor.value

    def next(self):
        self._require_items()
        self._cursor = self._cursor.next
        return self._cursor.value

    def previous(self):
        self._require_items()
        self._cursor = self._cursor.prev
        return self._cursor.value

    def window(self, k: int) -> list:
        """The k values starting at the cursor, wrapping, never repeating."""
        values = []
        node = self._cursor
        for _ in range(min(k, self._size)):
            values.append(node.value)
            node = node.next
        return values

    def __iter__(self):
        node = self._head
        for _ in range(self._size):
            yield node.value
            node = node.next

    def __len__(self) -> int:
        return self._size

    def _require_items(self):
        if self._cursor is None:
            raise IndexError("lista circular doble vacía")
