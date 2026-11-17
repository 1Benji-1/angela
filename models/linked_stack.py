class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class LinkedStack:
    """LIFO stack on linked nodes; push and pop work on the top in O(1).

    Backs the "Atrás" navigation history and undoing the last rating.
    """

    def __init__(self):
        self._top = None
        self._size = 0

    def push(self, value):
        node = _Node(value)
        node.next = self._top
        self._top = node
        self._size += 1

    def pop(self):
        if self._top is None:
            raise IndexError("pop de una pila vacía")
        node = self._top
        self._top = node.next
        self._size -= 1
        return node.value

    def peek(self):
        if self._top is None:
            raise IndexError("peek de una pila vacía")
        return self._top.value

    def is_empty(self) -> bool:
        return self._top is None

    def __iter__(self):
        """From the top down."""
        node = self._top
        while node is not None:
            yield node.value
            node = node.next

    def __len__(self) -> int:
        return self._size
