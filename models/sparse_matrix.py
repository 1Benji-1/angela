class Node:

    def __init__(self, row, col, value):
        self.row = row
        self.col = col
        self.value = value
        self.right = None
        self.down = None


class Header:
    def __init__(self, index):
        self.index = index
        self.first = None  # primer nodo de la lista
        self.next = None   # siguiente encabezado (índice mayor)


class SparseMatrix:
    def __init__(self, n_rows, n_cols):
        self.n_rows = n_rows
        self.n_cols = n_cols
        self._rows = None  # cabeza de la lista de encabezados de fila
        self._cols = None  # cabeza de la lista de encabezados de columna
        self._size = 0     # cantidad de celdas ocupadas

    def _find_header(self, head, index, create):
        prev = None
        cur = head
        while cur and cur.index < index:
            prev = cur
            cur = cur.next
        if cur and cur.index == index:
            return cur, head
        if not create:
            return None, head
        new_header = Header(index)
        new_header.next = cur
        if prev:
            prev.next = new_header
        else:
            head = new_header
        return new_header, head

    def set(self, row, col, value):
        if not (0 <= row < self.n_rows and 0 <= col < self.n_cols):
            raise IndexError("Índice fuera de rango")

        # A sparse matrix does not store zeros, so writing the default value
        # means "no value here". Storing a node anyway is what made size() and
        # every occupancy-derived metric count cells that carry no value.
        if value == 0:
            self.remove(row, col)
            return

        row_header, self._rows = self._find_header(self._rows, row, True)
        col_header, self._cols = self._find_header(self._cols, col, True)

        # 1) Buscar la posición dentro de la lista de la fila
        prev = None
        cur = row_header.first
        while cur and cur.col < col:
            prev = cur
            cur = cur.right
        if cur and cur.col == col:  # la celda ya existe: se sobrescribe
            cur.value = value
            return
        node = Node(row, col, value)
        node.right = cur
        if prev:
            prev.right = node
        else:
            row_header.first = node

        # 2) Enlazar el mismo nodo en la lista de la columna
        prev = None
        cur = col_header.first
        while cur and cur.row < row:
            prev = cur
            cur = cur.down
        node.down = cur
        if prev:
            prev.down = node
        else:
            col_header.first = node

        self._size += 1

    def remove(self, row, col):
        """Unlinks a cell and returns True if it existed, False otherwise.

        The node is removed from BOTH the row list and the column list so the
        orthogonal structure stays consistent. A header left with no cells is
        dropped, so the index does not accumulate dead entries.
        """
        if not (0 <= row < self.n_rows and 0 <= col < self.n_cols):
            raise IndexError("Índice fuera de rango")

        row_header, _ = self._find_header(self._rows, row, False)
        if row_header is None:
            return False
        col_header, _ = self._find_header(self._cols, col, False)
        if col_header is None:
            return False

        # 1) Locate and unlink the node inside the row list.
        prev = None
        cur = row_header.first
        while cur and cur.col < col:
            prev = cur
            cur = cur.right
        if cur is None or cur.col != col:
            return False
        node = cur
        if prev:
            prev.right = node.right
        else:
            row_header.first = node.right

        # 2) Unlink the same node from the column list. set() links every node
        # into both lists, so the node is guaranteed to be found here.
        prev = None
        cur = col_header.first
        while cur and cur.row < row:
            prev = cur
            cur = cur.down
        if prev:
            prev.down = node.down
        else:
            col_header.first = node.down

        node.right = None
        node.down = None
        self._size -= 1

        # 3) Drop headers that are now empty.
        if row_header.first is None:
            self._rows = self._drop_header(self._rows, row)
        if col_header.first is None:
            self._cols = self._drop_header(self._cols, col)

        return True

    @staticmethod
    def _drop_header(head, index):
        """Removes the header for index from the ordered chain and returns the new head."""
        prev = None
        cur = head
        while cur and cur.index < index:
            prev = cur
            cur = cur.next
        if cur and cur.index == index:
            if prev:
                prev.next = cur.next
            else:
                head = cur.next
            cur.next = None
        return head

    def get(self, row, col, default=0):
        header, _ = self._find_header(self._rows, row, False)
        if header is None:
            return default
        cur = header.first
        while cur and cur.col < col:
            cur = cur.right
        return cur.value if cur and cur.col == col else default

    def column(self, col):
        """Yields (row, value) for the cells of col, walking its down links.

        This is the orthogonal half of the structure: a column is reached
        without touching any row that has nothing in it.
        """
        if not 0 <= col < self.n_cols:
            raise IndexError("Índice fuera de rango")
        header, _ = self._find_header(self._cols, col, False)
        cur = header.first if header else None
        while cur:
            yield cur.row, cur.value
            cur = cur.down

    def size(self):
        return self._size
