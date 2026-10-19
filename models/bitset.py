class BitSet:

    def __init__(self, bits=0):
        self._bits = bits

    def add(self, i):
        self._bits |= (1 << i)

    def remove(self, i):
        self._bits &= ~(1 << i)

    def contains(self, i):
        return (self._bits >> i) & 1 == 1

    def intersection(self, other):
        return BitSet(self._bits & other._bits)

    def union(self, other):
        return BitSet(self._bits | other._bits)

    def difference(self, other):
        
        return BitSet(self._bits & ~other._bits)

    def symmetric_difference(self, other):
        return BitSet(self._bits ^ other._bits)

    def count(self):
        
        total = 0
        bits = self._bits
        while bits:
            total += bits & 1
            bits >>= 1
        return total

    def __iter__(self):

        bits = self._bits
        i = 0
        while bits:
            if bits & 1:
                yield i
            bits >>= 1
            i += 1

    def jaccard(self, other):
        union = self.union(other).count()
        if union == 0:
            return 0.0
        return self.intersection(other).count() / union
