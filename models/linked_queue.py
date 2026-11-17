class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class LinkedQueue:
    """FIFO queue on linked nodes with front and rear pointers.

    enqueue adds at the rear and dequeue removes from the front, both O(1).
    Backs "Cola de reproducción": movies play in the order they were added.
    """

    def __init__(self):
        self._front = None
        self._rear = None
        self._size = 0

    def enqueue(self, value):
        node = _Node(value)
        if self._rear is None:
            self._front = self._rear = node
        else:
            self._rear.next = node
            self._rear = node
        self._size += 1

    def dequeue(self):
        if self._front is None:
            raise IndexError("dequeue de una cola vacía")
        node = self._front
        self._front = node.next
        if self._front is None:
            self._rear = None
        self._size -= 1
        return node.value

    def peek(self):
        if self._front is None:
            raise IndexError("peek de una cola vacía")
        return self._front.value

    def is_empty(self) -> bool:
        return self._front is None

    def __contains__(self, value) -> bool:
        node = self._front
        while node is not None:
            if node.value == value:
                return True
            node = node.next
        return False

    def __iter__(self):
        """From front to rear: the order movies will play in."""
        node = self._front
        while node is not None:
            yield node.value
            node = node.next

    def __len__(self) -> int:
        return self._size
