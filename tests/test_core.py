import unittest

from tiny_ukkonen_substring_index import UkkonenSubstringIndex


class TestConstruction(unittest.TestCase):
    def test_empty_text(self):
        idx = UkkonenSubstringIndex("")
        self.assertEqual(len(idx), 0)
        self.assertEqual(idx.state_count, 1)
        self.assertFalse(idx.contains("a"))
        self.assertEqual(idx.find(""), [0])

    def test_single_character(self):
        idx = UkkonenSubstringIndex("a")
        self.assertTrue(idx.contains("a"))
        self.assertFalse(idx.contains("b"))
        self.assertEqual(idx.find("a"), [0])

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            UkkonenSubstringIndex(b"bytes")  # type: ignore[arg-type]

    def test_state_count_is_linear(self):
        # A suffix automaton has at most 2n - 1 states.
        text = "abracadabra"
        idx = UkkonenSubstringIndex(text)
        self.assertLessEqual(idx.state_count, 2 * len(text) - 1)


class TestContains(unittest.TestCase):
    def setUp(self):
        self.idx = UkkonenSubstringIndex("abracadabra")

    def test_present(self):
        for pat in ("abra", "cad", "d", "abracadabra", "ra"):
            self.assertTrue(self.idx.contains(pat), pat)

    def test_absent(self):
        for pat in ("xyz", "abx", "dabracadabras"):
            self.assertFalse(self.idx.contains(pat), pat)

    def test_empty_pattern_is_present(self):
        self.assertTrue(self.idx.contains(""))

    def test_non_string_pattern(self):
        with self.assertRaises(TypeError):
            self.idx.contains(5)  # type: ignore[arg-type]


class TestFind(unittest.TestCase):
    def test_overlapping_occurrences(self):
        idx = UkkonenSubstringIndex("aaaa")
        self.assertEqual(idx.find("aa"), [0, 1, 2])
        self.assertEqual(idx.count_occurrences("aa"), 3)

    def test_starts_are_sorted(self):
        idx = UkkonenSubstringIndex("abracadabra")
        self.assertEqual(idx.find("abra"), [0, 7])
        self.assertEqual(idx.find("a"), [0, 3, 5, 7, 10])

    def test_absent_returns_empty(self):
        idx = UkkonenSubstringIndex("abracadabra")
        self.assertEqual(idx.find("zzz"), [])
        self.assertEqual(idx.count_occurrences("zzz"), 0)

    def test_full_text(self):
        idx = UkkonenSubstringIndex("abracadabra")
        self.assertEqual(idx.find("abracadabra"), [0])

    def test_empty_pattern(self):
        idx = UkkonenSubstringIndex("abc")
        self.assertEqual(idx.find(""), [0, 1, 2, 3])
        self.assertEqual(idx.count_occurrences(""), 4)

    def test_repeated_single_character(self):
        idx = UkkonenSubstringIndex("banana")
        self.assertEqual(idx.find("ana"), [1, 3])
        self.assertEqual(idx.count_occurrences("a"), 3)


class TestBulk(unittest.TestCase):
    def test_find_all(self):
        idx = UkkonenSubstringIndex("mississippi")
        got = idx.find_all(["ss", "i", "ppi", "zz"])
        self.assertEqual(
            got,
            {
                "ss": [2, 5],
                "i": [1, 4, 7, 10],
                "ppi": [8],
                "zz": [],
            },
        )

    def test_find_all_empty(self):
        idx = UkkonenSubstringIndex("abc")
        self.assertEqual(idx.find_all([]), {})


class TestIntrospection(unittest.TestCase):
    def test_text_and_repr(self):
        idx = UkkonenSubstringIndex("hello")
        self.assertEqual(idx.text, "hello")
        self.assertIn("hello", repr(idx))
        self.assertIn("states", repr(idx))

    def test_len_matches_text(self):
        idx = UkkonenSubstringIndex("mississippi")
        self.assertEqual(len(idx), len("mississippi"))


class TestCaching(unittest.TestCase):
    def test_repeated_queries_agree(self):
        idx = UkkonenSubstringIndex("abcabcabc")
        first = idx.find("abc")
        second = idx.find("abc")
        self.assertEqual(first, second)
        self.assertEqual(first, [0, 3, 6])

    def test_cache_does_not_change_results(self):
        idx = UkkonenSubstringIndex("abab")
        # Prime the cache with one query, then check a different one.
        self.assertEqual(idx.find("ab"), [0, 2])
        self.assertEqual(idx.find("ba"), [1])
        self.assertEqual(idx.find("ab"), [0, 2])


if __name__ == "__main__":
    unittest.main()
