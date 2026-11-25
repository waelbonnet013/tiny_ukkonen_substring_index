"""Ukkonen-style suffix automaton used as a substring index.

We build a suffix automaton rather than a suffix tree.  The suffix automaton is
the minimal DFA recognising all substrings of the input, it is built online by
walking an active state and extending it per input character in amortised O(1)
time (O(n) total), and every internal state caches the set of end positions of
its endpos class.  Those caches are what make substring queries cheap: a query
walks the automaton and reports the cached positions of the state it lands on.

The trade-off is that a suffix automaton stores endpos sets eagerly, which costs
O(n^2) worst case memory for highly repetitive input.  We accept that because
the whole point of the library is substring lookup with cached internal nodes;
callers who only want membership should use a plain automaton without the
position caches.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence


class _State:
    """One automaton state: a length, suffix link and cached end positions."""

    __slots__ = ("length", "link", "next", "ends", "first_pos")

    def __init__(self, length: int) -> None:
        self.length = length
        # -1 marks "no suffix link yet" (only the initial state keeps it).
        self.link = -1
        self.next: Dict[str, int] = {}
        # End positions of substrings in this endpos class.  Populated lazily by
        # `_collect_ends`; `None` means "not computed yet".
        self.ends: Optional[List[int]] = None
        # The end position of the character that created this state, or -1 for
        # the initial state and for cloned states (which own no position).
        self.first_pos = -1


class UkkonenSubstringIndex:
    """An immutable substring index over a fixed text.

    Build with the constructor, then ask questions with `contains`,
    `count_occurrences` and `find`.  The index is built by the online suffix
    automaton algorithm, which extends the active state once per character and
    therefore runs in O(n) amortised time.
    """

    def __init__(self, text: str) -> None:
        if not isinstance(text, str):
            raise TypeError("text must be a str")
        self._text = text
        self._states: List[_State] = [_State(0)]
        self._last = 0
        for ch in text:
            self._extend(ch)

    # -- construction ----------------------------------------------------

    def _extend(self, ch: str) -> None:
        """Append one character, walking the active point as Ukkonen does."""
        states = self._states
        cur = len(states)
        new_state = _State(states[self._last].length + 1)
        new_state.first_pos = new_state.length - 1
        states.append(new_state)

        p = self._last
        # Walk suffix links while the transition is missing, adding it.
        while p != -1 and ch not in states[p].next:
            states[p].next[ch] = cur
            p = states[p].link

        if p == -1:
            # Fell off the root: the new state's link is the initial state.
            states[cur].link = 0
        else:
            q = states[p].next[ch]
            if states[p].length + 1 == states[q].length:
                states[cur].link = q
            else:
                # Split q: clone it with a shorter length and redirect links.
                clone = len(states)
                clone_state = _State(states[p].length + 1)
                clone_state.next = dict(states[q].next)
                clone_state.link = states[q].link
                states.append(clone_state)

                while p != -1 and states[p].next.get(ch) == q:
                    states[p].next[ch] = clone
                    p = states[p].link

                states[q].link = clone
                states[cur].link = clone

        self._last = cur

    # -- position caches -------------------------------------------------

    def _collect_ends(self, state: int) -> List[int]:
        """Return sorted end positions for `state`, memoising the result.

        A state that was created by extending the text owns exactly one end
        position (the index of the character that created it).  Cloned states
        own none.  Every other state inherits the union of the end positions of
        the states that link to it.  We resolve this by walking states in
        decreasing length order so that a state's contributors are already
        resolved when we reach it.
        """
        target = self._states[state]
        if target.ends is not None:
            return target.ends

        # Only compute the whole table once; every call after that is a hit.
        states = self._states
        for st in states:
            if st.ends is None:
                st.ends = []

        # Seed each non-clone state with the position that created it.
        for st in states:
            if st.first_pos >= 0:
                st.ends.append(st.first_pos)

        # `length` is non-decreasing along suffix links, so sorting states by
        # length descending lets us push contributions to each state's suffix
        # link after all of that link's own contributors are known.
        order = sorted(range(len(states)), key=lambda i: states[i].length, reverse=True)
        for idx in order:
            st = states[idx]
            if st.link != -1:
                states[st.link].ends.extend(st.ends)  # type: ignore[union-attr]

        for st in states:
            if st.ends is not None and len(st.ends) > 1:
                st.ends.sort()

        return target.ends  # type: ignore[return-value]

    # -- queries ---------------------------------------------------------

    def _walk(self, pattern: str) -> Optional[int]:
        """Return the state reached by `pattern`, or None if it is absent."""
        if not isinstance(pattern, str):
            raise TypeError("pattern must be a str")
        state = 0
        for ch in pattern:
            nxt = self._states[state].next.get(ch)
            if nxt is None:
                return None
            state = nxt
        return state

    def contains(self, pattern: str) -> bool:
        """True if `pattern` occurs in the indexed text."""
        return self._walk(pattern) is not None

    def count_occurrences(self, pattern: str) -> int:
        """Number of (possibly overlapping) occurrences of `pattern`."""
        if pattern == "":
            # The empty string occurs n + 1 times by the usual convention.
            return len(self._text) + 1
        state = self._walk(pattern)
        if state is None:
            return 0
        return len(self._collect_ends(state))

    def find(self, pattern: str) -> List[int]:
        """Sorted start indices of every occurrence of `pattern`.

        Returns an empty list when the pattern is absent.  The empty pattern
        yields every valid start index, matching `count_occurrences`.
        """
        if pattern == "":
            return list(range(len(self._text) + 1))
        state = self._walk(pattern)
        if state is None:
            return []
        ends = self._collect_ends(state)
        length = len(pattern)
        return [e - length + 1 for e in ends]

    # -- introspection ---------------------------------------------------

    @property
    def text(self) -> str:
        """The text this index was built over."""
        return self._text

    @property
    def state_count(self) -> int:
        """Number of automaton states, including the initial state."""
        return len(self._states)

    def __len__(self) -> int:
        return len(self._text)

    def __repr__(self) -> str:
        return (
            f"UkkonenSubstringIndex(text={self._text!r}, "
            f"len={len(self._text)}, states={len(self._states)})"
        )

    # -- bulk helpers ----------------------------------------------------

    def find_all(self, patterns: Sequence[str]) -> Dict[str, List[int]]:
        """Map each pattern to its sorted start indices.

        Convenience wrapper that shares the memoised end-position table across
        every pattern in the batch.
        """
        return {p: self.find(p) for p in patterns}
