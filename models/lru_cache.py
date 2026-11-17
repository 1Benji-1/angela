from models.hash_table import HashTable
from models.doubly_linked_list import DoublyLinkedList


class LRUCache:
    """Least-recently-used cache: a hash table plus a doubly linked list.

    The list keeps entries from most to least recent. The hash table maps
    each key to its list node, so an access finds the node in O(1) and the
    list moves it to the front in O(1). When the cache is full the tail (the
    least recent entry) is evicted. Backs "Vistos recientemente".
    """

    def __init__(self, capacity: int):
        if capacity < 1:
            raise ValueError("la capacidad debe ser al menos 1")
        self.capacity = capacity
        self._nodes = HashTable()
        self._order = DoublyLinkedList()

    def access(self, key, value):
        """Records a use of key: inserts it or moves it to the front."""
        node = self._nodes.get(key)
        if node is not None:
            node.value = (key, value)
            self._order.move_to_front(node)
            return
        if len(self._order) == self.capacity:
            evicted_key, _ = self._order.pop_back()
            self._nodes.remove(evicted_key)
        self._nodes.put(key, self._order.push_front((key, value)))

    def recent(self) -> list:
        """Stored values, most recent first."""
        return [value for _, value in self._order]

    def __contains__(self, key) -> bool:
        return key in self._nodes

    def __len__(self) -> int:
        return len(self._order)
