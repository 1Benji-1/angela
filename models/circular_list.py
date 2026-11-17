class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class CircularList:
    """Singly linked circular list with a cursor.

    The last node points back to the first, so advance() never needs an
    end-of-list check. Backs the featured banner, which only moves forward.
    """

    def __init__(self):
        self._tail = None    # tail.next is the first node
        self._cursor = None
        self._size = 0

    def append(self, value):
        node = _Node(value)
        if self._tail is None:
            node.next = node
            self._cursor = node
        else:
            node.next = self._tail.next
            self._tail.next = node
        self._tail = node
        self._size += 1

    def current(self):
        if self._cursor is None:
            raise IndexError("lista circular vacía")
        return self._cursor.value

    def advance(self):
        """Moves the cursor one step and returns the new current value."""
        if self._cursor is None:
            raise IndexError("lista circular vacía")
        self._cursor = self._cursor.next
        return self._cursor.value

    def __iter__(self):
        """One full lap starting at the cursor."""
        node = self._cursor
        for _ in range(self._size):
            yield node.value
            node = node.next

    def __len__(self) -> int:
        return self._size
