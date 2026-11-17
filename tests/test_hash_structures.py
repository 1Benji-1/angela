import unittest

from models.hash_table import HashTable
from models.lru_cache import LRUCache


class TestHashTable(unittest.TestCase):
    """Separate-chaining hash table behind search and the id index."""

    def test_put_and_get(self):
        table = HashTable()
        table.put("inception", 0)
        table.put(7, "seven")

        self.assertEqual(table.get("inception"), 0)
        self.assertEqual(table.get(7), "seven")
        self.assertEqual(len(table), 2)

    def test_put_existing_key_replaces_without_growing(self):
        table = HashTable()
        table.put("k", 1)
        table.put("k", 2)

        self.assertEqual(table.get("k"), 2)
        self.assertEqual(len(table), 1)

    def test_get_missing_returns_default(self):
        table = HashTable()

        self.assertIsNone(table.get("missing"))
        self.assertEqual(table.get("missing", "x"), "x")

    def test_remove(self):
        table = HashTable()
        table.put("a", 1)
        table.put("b", 2)

        self.assertTrue(table.remove("a"))
        self.assertFalse(table.remove("a"))
        self.assertNotIn("a", table)
        self.assertIn("b", table)
        self.assertEqual(len(table), 1)

    def test_collisions_in_one_bucket_stay_separate(self):
        table = HashTable(capacity=1)  # every key lands in the same bucket
        for i in range(5):
            table.put(f"key{i}", i)

        for i in range(5):
            self.assertEqual(table.get(f"key{i}"), i)

    def test_resizes_to_keep_the_load_factor_bounded(self):
        table = HashTable(capacity=4)
        for i in range(100):
            table.put(i, i * i)

        self.assertLessEqual(table.load_factor(), 0.75)
        self.assertGreater(table.capacity, 4)
        for i in range(100):
            self.assertEqual(table.get(i), i * i)

    def test_string_hash_is_deterministic_across_tables(self):
        # The table hashes strings itself, so the bucket does not depend on
        # Python's randomized hash() seed.
        self.assertEqual(HashTable._hash_key("matrix"), HashTable._hash_key("matrix"))
        self.assertNotEqual(HashTable._hash_key("matrix"), HashTable._hash_key("xirtam"))

    def test_unsupported_key_type_is_absent_on_lookup_but_rejected_on_put(self):
        table = HashTable()

        self.assertIsNone(table.get(None))
        self.assertNotIn(1.5, table)
        self.assertFalse(table.remove(None))
        with self.assertRaises(TypeError):
            table.put(None, 1)

    def test_keys_values_items(self):
        table = HashTable()
        table.put("a", 1)
        table.put("b", 2)

        self.assertEqual(sorted(table.keys()), ["a", "b"])
        self.assertEqual(sorted(table.values()), [1, 2])
        self.assertEqual(sorted(table.items()), [("a", 1), ("b", 2)])


class TestLRUCache(unittest.TestCase):
    """Hash table + doubly linked list: "Vistos recientemente"."""

    def test_most_recent_comes_first(self):
        cache = LRUCache(capacity=3)
        for key in ("a", "b", "c"):
            cache.access(key, key.upper())

        self.assertEqual(cache.recent(), ["C", "B", "A"])

    def test_accessing_again_moves_to_front_without_duplicates(self):
        cache = LRUCache(capacity=3)
        for key in ("a", "b", "c"):
            cache.access(key, key)
        cache.access("a", "a")

        self.assertEqual(cache.recent(), ["a", "c", "b"])
        self.assertEqual(len(cache), 3)

    def test_full_cache_evicts_the_least_recent(self):
        cache = LRUCache(capacity=2)
        cache.access("a", 1)
        cache.access("b", 2)
        cache.access("a", 1)  # b is now the least recent
        cache.access("c", 3)

        self.assertEqual(cache.recent(), [3, 1])
        self.assertNotIn("b", cache)
        self.assertIn("a", cache)

    def test_access_updates_the_stored_value(self):
        cache = LRUCache(capacity=2)
        cache.access("a", 1)
        cache.access("a", 99)

        self.assertEqual(cache.recent(), [99])

    def test_capacity_must_be_positive(self):
        with self.assertRaises(ValueError):
            LRUCache(capacity=0)


if __name__ == "__main__":
    unittest.main()
