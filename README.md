# tiny_ukkonen_substring_index

Build an index over a text once, then answer substring membership, occurrence
count and occurrence-position queries against it.

```python
from tiny_ukkonen_substring_index import UkkonenSubstringIndex

idx = UkkonenSubstringIndex("abracadabra")

idx.contains("cad")             # True
idx.contains("zzz")             # False
idx.count_occurrences("abra")   # 2
idx.find("abra")                # [0, 7]
idx.find("a")                   # [0, 3, 5, 7, 10]
idx.find_all(["abra", "dabra", "zzz"])
# {'abra': [0, 7], 'dabra': [1], 'zzz': []}
```

The exported name is `UkkonenSubstringIndex`.  It exposes `contains`,
`count_occurrences`, `find`, `find_all`, the `text` and `state_count`
properties, and `__len__` (the text length).

## Why this exists

The construction is the online suffix-automaton algorithm: for each character
we extend the active state, walking suffix links and occasionally cloning a
state.  That gives O(n) amortised construction and a compact automaton whose
internal states cache the end positions of their endpos class.  The cached
positions are the point of the library — `find` walks the pattern once and then
returns the precomputed positions instead of rescanning the text.

The trade-off is memory.  Caching end positions for every state costs O(n^2)
worst case on highly repetitive input such as `"a" * 10000`, because each state
in a chain owns a large endpos set.  A suffix tree would avoid that by storing
only leaf links, but then every query pays a traversal to collect leaves.  This
library chooses fast repeated queries over minimal memory; if you only need
membership, use `contains`, which never materialises the caches.

## The awkward edge

The empty pattern.  `contains("")` is always `True`, `count_occurrences("")`
returns `len(text) + 1`, and `find("")` returns every start index from `0` to
`len(text)` inclusive.  That is the conventional reading of "the empty string
occurs everywhere", and it is what the tests pin down.  Patterns are matched by
start index, so occurrences may overlap: `find("aa")` on `"aaaa"` is
`[0, 1, 2]`.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

