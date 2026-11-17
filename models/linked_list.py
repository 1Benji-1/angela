class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class LinkedList:
    """Singly linked list with head and tail pointers.

    Backs "Mi lista": movies are saved in any order and removed from any
    position by relinking one pointer, without shifting the rest.
    append and prepend are O(1); remove and contains are O(n).
    """

    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def append(self, value):
        node = _Node(value)
        if self._tail is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def prepend(self, value):
        node = _Node(value)
        node.next = self._head
        self._head = node
        if self._tail is None:
            self._tail = node
        self._size += 1

    def remove(self, value) -> bool:
        """Unlinks the first node holding value. Returns False if absent."""
        previous = None
        current = self._head
        while current is not None:
            if current.value == value:
                if previous is None:
                    self._head = current.next
                else:
                    previous.next = current.next
                if current is self._tail:
                    self._tail = previous
                self._size -= 1
                return True
            previous = current
            current = current.next
        return False

    def is_empty(self) -> bool:
        return self._size == 0

    def __contains__(self, value) -> bool:
        current = self._head
        while current is not None:
            if current.value == value:
                return True
            current = current.next
        return False

    def __iter__(self):
        current = self._head
        while current is not None:
            yield current.value
            current = current.next

    def __len__(self) -> int:
        return self._size
