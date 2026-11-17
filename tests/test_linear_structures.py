import unittest

from models.linked_list import LinkedList
from models.doubly_linked_list import DoublyLinkedList
from models.circular_list import CircularList
from models.circular_doubly_linked_list import CircularDoublyLinkedList
from models.linked_stack import LinkedStack
from models.linked_queue import LinkedQueue
from models.vector import Vector


class TestLinkedList(unittest.TestCase):
    """Singly linked list behind "Mi lista"."""

    def test_append_keeps_insertion_order(self):
        items = LinkedList()
        for value in ("a", "b", "c"):
            items.append(value)

        self.assertEqual(list(items), ["a", "b", "c"])
        self.assertEqual(len(items), 3)

    def test_prepend_puts_value_first(self):
        items = LinkedList()
        items.append("b")
        items.prepend("a")

        self.assertEqual(list(items), ["a", "b"])

    def test_remove_from_head_middle_and_tail(self):
        items = LinkedList()
        for value in (1, 2, 3, 4):
            items.append(value)

        self.assertTrue(items.remove(1))
        self.assertTrue(items.remove(3))
        self.assertTrue(items.remove(4))
        self.assertEqual(list(items), [2])
        self.assertEqual(len(items), 1)

    def test_append_after_removing_the_tail_still_links(self):
        items = LinkedList()
        items.append(1)
        items.append(2)
        items.remove(2)
        items.append(3)

        self.assertEqual(list(items), [1, 3])

    def test_remove_missing_value_returns_false(self):
        items = LinkedList()
        items.append(1)

        self.assertFalse(items.remove(99))
        self.assertEqual(len(items), 1)

    def test_contains(self):
        items = LinkedList()
        items.append("x")

        self.assertIn("x", items)
        self.assertNotIn("y", items)

    def test_empty_list(self):
        items = LinkedList()

        self.assertEqual(list(items), [])
        self.assertEqual(len(items), 0)
        self.assertTrue(items.is_empty())


class TestDoublyLinkedList(unittest.TestCase):
    """Doubly linked list that the LRU cache moves nodes around in."""

    def test_push_front_and_iterate_both_ways(self):
        items = DoublyLinkedList()
        for value in (1, 2, 3):
            items.push_front(value)

        self.assertEqual(list(items), [3, 2, 1])
        self.assertEqual(list(items.reversed()), [1, 2, 3])

    def test_remove_node_relinks_neighbours(self):
        items = DoublyLinkedList()
        items.push_front(1)
        middle = items.push_front(2)
        items.push_front(3)

        items.remove_node(middle)

        self.assertEqual(list(items), [3, 1])
        self.assertEqual(list(items.reversed()), [1, 3])
        self.assertEqual(len(items), 2)

    def test_move_to_front(self):
        items = DoublyLinkedList()
        oldest = items.push_front("a")
        items.push_front("b")
        items.push_front("c")

        items.move_to_front(oldest)

        self.assertEqual(list(items), ["a", "c", "b"])
        self.assertEqual(list(items.reversed()), ["b", "c", "a"])

    def test_pop_back_returns_the_oldest(self):
        items = DoublyLinkedList()
        items.push_front("a")
        items.push_front("b")

        self.assertEqual(items.pop_back(), "a")
        self.assertEqual(list(items), ["b"])
        self.assertEqual(items.pop_back(), "b")
        self.assertTrue(items.is_empty())

    def test_pop_back_on_empty_raises(self):
        with self.assertRaises(IndexError):
            DoublyLinkedList().pop_back()


class TestCircularList(unittest.TestCase):
    """Circular list that rotates the featured banner."""

    def test_advance_wraps_around(self):
        banner = CircularList()
        for value in ("a", "b", "c"):
            banner.append(value)

        seen = [banner.current()]
        for _ in range(4):
            seen.append(banner.advance())

        self.assertEqual(seen, ["a", "b", "c", "a", "b"])

    def test_iteration_is_one_lap_from_the_cursor(self):
        banner = CircularList()
        for value in (1, 2, 3):
            banner.append(value)
        banner.advance()

        self.assertEqual(list(banner), [2, 3, 1])
        self.assertEqual(len(banner), 3)

    def test_single_element_points_to_itself(self):
        banner = CircularList()
        banner.append("solo")

        self.assertEqual(banner.advance(), "solo")

    def test_empty_current_raises(self):
        with self.assertRaises(IndexError):
            CircularList().current()


class TestCircularDoublyLinkedList(unittest.TestCase):
    """Circular doubly linked list behind the ← → carousel."""

    def setUp(self):
        self.carousel = CircularDoublyLinkedList()
        for value in (1, 2, 3, 4):
            self.carousel.append(value)

    def test_next_and_previous_wrap_both_ways(self):
        self.assertEqual(self.carousel.current(), 1)
        self.assertEqual(self.carousel.previous(), 4)
        self.assertEqual(self.carousel.previous(), 3)
        self.assertEqual(self.carousel.next(), 4)
        self.assertEqual(self.carousel.next(), 1)

    def test_window_returns_k_items_from_the_cursor_and_wraps(self):
        self.carousel.previous()  # cursor on 4

        self.assertEqual(self.carousel.window(3), [4, 1, 2])

    def test_window_never_repeats_when_k_exceeds_size(self):
        self.assertEqual(self.carousel.window(10), [1, 2, 3, 4])

    def test_iteration_and_len(self):
        self.assertEqual(list(self.carousel), [1, 2, 3, 4])
        self.assertEqual(len(self.carousel), 4)

    def test_empty_carousel(self):
        empty = CircularDoublyLinkedList()

        self.assertEqual(empty.window(3), [])
        with self.assertRaises(IndexError):
            empty.next()


class TestLinkedStack(unittest.TestCase):
    """Stack behind the back button and undo."""

    def test_last_in_first_out(self):
        stack = LinkedStack()
        for value in ("catalog", "detail", "player"):
            stack.push(value)

        self.assertEqual(stack.peek(), "player")
        self.assertEqual(stack.pop(), "player")
        self.assertEqual(stack.pop(), "detail")
        self.assertEqual(len(stack), 1)

    def test_pop_and_peek_on_empty_raise(self):
        stack = LinkedStack()

        self.assertTrue(stack.is_empty())
        with self.assertRaises(IndexError):
            stack.pop()
        with self.assertRaises(IndexError):
            stack.peek()

    def test_iteration_goes_from_top_to_bottom(self):
        stack = LinkedStack()
        for value in (1, 2, 3):
            stack.push(value)

        self.assertEqual(list(stack), [3, 2, 1])


class TestLinkedQueue(unittest.TestCase):
    """Queue behind "Cola de reproducción"."""

    def test_first_in_first_out(self):
        queue = LinkedQueue()
        for value in ("a", "b", "c"):
            queue.enqueue(value)

        self.assertEqual(queue.peek(), "a")
        self.assertEqual(queue.dequeue(), "a")
        self.assertEqual(queue.dequeue(), "b")
        self.assertEqual(list(queue), ["c"])
        self.assertEqual(len(queue), 1)

    def test_enqueue_after_draining_relinks_head_and_tail(self):
        queue = LinkedQueue()
        queue.enqueue(1)
        queue.dequeue()
        queue.enqueue(2)
        queue.enqueue(3)

        self.assertEqual(list(queue), [2, 3])

    def test_dequeue_and_peek_on_empty_raise(self):
        queue = LinkedQueue()

        self.assertTrue(queue.is_empty())
        with self.assertRaises(IndexError):
            queue.dequeue()
        with self.assertRaises(IndexError):
            queue.peek()

    def test_contains(self):
        queue = LinkedQueue()
        queue.enqueue("x")

        self.assertIn("x", queue)
        self.assertNotIn("y", queue)


class TestVector(unittest.TestCase):
    """Dynamic array behind the Top 10."""

    def test_append_grows_past_initial_capacity(self):
        vector = Vector(capacity=2)
        for value in range(5):
            vector.append(value)

        self.assertEqual(len(vector), 5)
        self.assertGreaterEqual(vector.capacity, 5)
        self.assertEqual(list(vector), [0, 1, 2, 3, 4])

    def test_get_and_set_by_index(self):
        vector = Vector()
        vector.append("a")
        vector.append("b")
        vector[1] = "z"

        self.assertEqual(vector[0], "a")
        self.assertEqual(vector[1], "z")

    def test_out_of_range_index_raises(self):
        vector = Vector()
        vector.append(1)

        with self.assertRaises(IndexError):
            vector[1]
        with self.assertRaises(IndexError):
            vector[-1]

    def test_sort_descending_by_key_is_stable(self):
        vector = Vector()
        for item in [("a", 3), ("b", 5), ("c", 3), ("d", 1)]:
            vector.append(item)

        vector.sort(key=lambda item: item[1], reverse=True)

        self.assertEqual([name for name, _ in vector], ["b", "a", "c", "d"])

    def test_sort_ascending_default(self):
        vector = Vector()
        for value in (4, 1, 3, 2):
            vector.append(value)

        vector.sort()

        self.assertEqual(list(vector), [1, 2, 3, 4])

    def test_slice_first_returns_a_new_vector(self):
        vector = Vector()
        for value in range(15):
            vector.append(value)

        top = vector.first(10)

        self.assertEqual(list(top), list(range(10)))
        self.assertEqual(len(vector), 15)
        self.assertEqual(list(vector.first(50)), list(range(15)))


if __name__ == "__main__":
    unittest.main()
