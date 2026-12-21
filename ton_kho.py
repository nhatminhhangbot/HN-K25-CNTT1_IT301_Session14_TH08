"""Sổ tồn kho theo mã SKU của Coolmate, hai giải pháp cùng giao diện."""
import re
import timeit

_SKU_QTY_RE = re.compile(r"^([A-Za-z0-9-]{3,15})\s*x\s*(\d+)$")


class StockV1:
    """Giải pháp 1. Lỗi: "Không có mã <SKU>", "Không đủ hàng <SKU> (còn <k>)"."""

    def __init__(self):
        self._rows = []                        # list các cặp [sku, số lượng]

    def _find_row(self, sku):
        """Tìm cặp [sku, số lượng] trong danh sách; không thấy trả None."""
        for row in self._rows:
            if row[0] == sku:
                return row
        return None

    def add(self, sku, qty):
        """Nhập kho qty cái; trả tồn mới."""
        row = self._find_row(sku)
        if row is not None:
            row[1] += qty
            return row[1]
        self._rows.append([sku, qty])
        return qty

    def take(self, sku, qty):
        """Xuất kho qty cái; trả tồn còn lại."""
        row = self._find_row(sku)
        if row is None:
            raise ValueError(f"Không có mã {sku}")
        if row[1] < qty:
            raise ValueError(f"Không đủ hàng {sku} (còn {row[1]})")
        row[1] -= qty
        return row[1]

    def qty(self, sku):
        """Tồn của mã; mã chưa từng nhập thì báo lỗi."""
        row = self._find_row(sku)
        if row is None:
            raise ValueError(f"Không có mã {sku}")
        return row[1]

    def size(self):
        """Số mã SKU khác nhau."""
        return len(self._rows)

    def pairs(self):
        """List (sku, tồn) theo thứ tự bất kỳ."""
        return [(row[0], row[1]) for row in self._rows]


class StockV2:
    """Giải pháp 2: bảng băm chaining tự cài (không dùng dict, set), giữ hệ số tải không quá 0,75."""

    _MAX_LOAD_FACTOR = 0.75

    def __init__(self):
        self._capacity = 8
        self._buckets = [[] for _ in range(8)]
        self._size = 0

    def _hash(self, sku):
        """Hàm băm FNV-1a 32-bit ánh xạ SKU sang chỉ số bucket."""
        h = 2166136261
        for ch in sku:
            h ^= ord(ch)
            h = (h * 16777619) & 0xFFFFFFFF
        return h % self._capacity

    def _resize(self):
        """Gấp đôi sức chứa và băm lại toàn bộ các cặp [sku, tồn]."""
        old_buckets = self._buckets
        self._capacity *= 2
        self._buckets = [[] for _ in range(self._capacity)]
        for bucket in old_buckets:
            for pair in bucket:
                idx = self._hash(pair[0])
                self._buckets[idx].append(pair)

    def add(self, sku, qty):
        """Nhập kho qty cái; trả tồn mới."""
        idx = self._hash(sku)
        for pair in self._buckets[idx]:
            if pair[0] == sku:
                pair[1] += qty
                return pair[1]

        if (self._size + 1) / self._capacity > self._MAX_LOAD_FACTOR:
            self._resize()
            idx = self._hash(sku)

        self._buckets[idx].append([sku, qty])
        self._size += 1
        return qty

    def take(self, sku, qty):
        """Xuất kho qty cái; trả tồn còn lại."""
        idx = self._hash(sku)
        for pair in self._buckets[idx]:
            if pair[0] == sku:
                if pair[1] < qty:
                    raise ValueError(f"Không đủ hàng {sku} (còn {pair[1]})")
                pair[1] -= qty
                return pair[1]
        raise ValueError(f"Không có mã {sku}")

    def qty(self, sku):
        """Tồn của mã; mã chưa từng nhập thì báo lỗi."""
        idx = self._hash(sku)
        for pair in self._buckets[idx]:
            if pair[0] == sku:
                return pair[1]
        raise ValueError(f"Không có mã {sku}")

    def size(self):
        """Số mã SKU khác nhau."""
        return self._size

    def pairs(self):
        """List (sku, tồn) theo thứ tự bất kỳ."""
        result = []
        for bucket in self._buckets:
            for pair in bucket:
                result.append((pair[0], pair[1]))
        return result


class Store:
    """Có sẵn. Kho: sổ tồn đang dùng."""

    def __init__(self, stock):
        self.stock = stock


def make_store(cls=StockV1):
    """Có sẵn. Kho mẫu: 6 mã."""
    stock = cls()
    for sku, qty in (("AT-BASIC-M", 120), ("AT-BASIC-L", 80), ("QJ-SHORT-M", 45), ("TAT-COTTON", 300), ("AK-GIO-XL", 12), ("QL-JOG-L", 0)):
        stock.add(sku, qty)
    return Store(stock)


def parse(text):
    """(SKU in hoa, số lượng) từ "SKU xSỐ"; SKU 3 đến 15 ký tự chữ, số, gạch ngang; số lượng 1 đến 10000."""
    raw = text.strip()
    match = _SKU_QTY_RE.fullmatch(raw)
    if not match:
        raise ValueError(f"Dòng hàng sai dạng: {raw}")

    sku = match.group(1).upper()
    qty = int(match.group(2))
    if qty < 1 or qty > 10000:
        raise ValueError(f"Dòng hàng sai dạng: {raw}")
    return (sku, qty)


def switch(store, cls):
    """Đổi giải pháp, giữ nguyên mọi mã và tồn."""
    new_stock = cls()
    for sku, qty in store.stock.pairs():
        new_stock.add(sku, qty)
    store.stock = new_stock


def workload(cls, n):
    """Có sẵn. Nhập n mã, rồi n lần xuất kho và n lần tra."""
    s = cls()
    for i in range(n):
        s.add("SKU%06d" % i, 5)
    for i in range(n):
        s.take("SKU%06d" % ((i * 7919) % n), 1)
        s.qty("SKU%06d" % ((i * 104729) % n))


def benchmark(sizes):
    """Mỗi n: (n, ms giải pháp 1, ms giải pháp 2) của workload."""
    results = []
    for n in sizes:
        t1 = timeit.timeit(lambda n=n: workload(StockV1, n), number=1) * 1000.0
        t2 = timeit.timeit(lambda n=n: workload(StockV2, n), number=1) * 1000.0
        results.append((n, t1, t2))
    return results
