"""Mô hình thu gọn của một nút giao, dùng cho AND-OR và Sensorless.

Trạng thái: số xe đang chờ của 4 pha (P1, P2, P3, P4). Mỗi lượt robot bật xanh một pha.
Đích: (0, 0, 0, 0), tức là đã xả hết xe.
"""
from core.traffic_model import phuong_an_co_dinh

PHA = ("P1", "P2", "P3", "P4")
DICH = (0, 0, 0, 0)


def hang_theo_pha(nut):
    """Số xe chờ của mỗi pha = luồng dài nhất trong pha đó (các luồng cùng pha xả cùng lúc)."""
    pha = phuong_an_co_dinh()["pha"]
    return tuple(max(nut.hang_doi.get(l, 0) for l in pha[p]) for p in PHA)


def xa(s, p, so_xe):
    """Trạng thái sau khi pha p xả so_xe xe."""
    i = PHA.index(p)
    return s[:i] + (max(0, s[i] - so_xe),) + s[i + 1:]


def ten(s):
    return ",".join(map(str, s))
