class DNode:
    """Node of a doubly linked list. Callers keep it as a handle for O(1) moves."""

    __slots__ = ("value", "prev", "next")

    def __init__(self, value):
        self.value = value
        self.prev = None
        self.next = None


class DoublyLinkedList:
    """Doubly linked list with head and tail pointers.

    Every node knows both neighbours, so a node the caller already holds can
    be unlinked or moved to the front in O(1). That is what the LRU cache
    needs: the hash table finds the node, this list moves it.
    """

    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def push_front(self, value) -> DNode:
        node = DNode(value)
        self._link_front(node)
        self._size += 1
        return node

    def remove_node(self, node: DNode) -> None:
        self._unlink(node)
        self._size -= 1

    def move_to_front(self, node: DNode) -> None:
        if node is self._head:
            return
        self._unlink(node)
        self._link_front(node)

    def pop_back(self):
        if self._tail is None:
            raise IndexError("pop_back de una lista vacía")
        node = self._tail
        self.remove_node(node)
        return node.value

    def is_empty(self) -> bool:
        return self._size == 0

    def reversed(self):
        current = self._tail
        while current is not None:
            yield current.value
            current = current.prev

    def __iter__(self):
        current = self._head
        while current is not None:
            yield current.value
            current = current.next

    def __len__(self) -> int:
        return self._size

    def _link_front(self, node: DNode) -> None:
        node.prev = None
        node.next = self._head
        if self._head is not None:
            self._head.prev = node
        self._head = node
        if self._tail is None:
            self._tail = node

    def _unlink(self, node: DNode) -> None:
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self._head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self._tail = node.prev
        node.prev = node.next = None
