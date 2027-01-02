import time
from collections import deque
from itertools import product

from algorithms.complex_env._chung import DICH, PHA, xa


def sensorless(biet=(None, None, None, None), toi_da=4, suc_xa=2):
    """Tìm chuỗi pha xả hết xe khi camera hỏng.

    biet: số xe chờ của từng pha, None là không biết (có thể từ 0 đến toi_da xe).
    Trạng thái niềm tin là tập mọi trạng thái có thể đang xảy ra. Mỗi lượt xanh xả tối đa suc_xa xe,
    áp dụng cho tất cả trạng thái trong tập. Đích: mọi trạng thái trong tập đều hết xe.
    Tìm bằng BFS trên các tập niềm tin nên chuỗi pha là ngắn nhất.
    """
    bat_dau = time.perf_counter()
    dau = frozenset(product(*(range(toi_da + 1) if x is None else (x,) for x in biet)))
    dich = frozenset([DICH])
    cha, bien = {dau: None}, deque([dau])
    steps, dem = [], {"so_trang_thai_ban_dau": len(dau), "so_nut_mo_rong": 0, "so_nut_sinh": 1}

    def mo_ta(b):
        """Số xe có thể có của từng pha, ví dụ P1: 0-3."""
        gioi_han = [(min(s[i] for s in b), max(s[i] for s in b)) for i in range(len(PHA))]
        return {p: str(n) if n == m else f"{n}-{m}" for p, (n, m) in zip(PHA, gioi_han)}

    while bien and dich not in cha:
        b = bien.popleft()
        dem["so_nut_mo_rong"] += 1
        sinh = []
        for p in PHA:
            moi = frozenset(xa(s, p, suc_xa) for s in b)
            if moi not in cha:
                cha[moi] = (b, p)
                bien.append(moi)
                sinh.append(f"{p} còn {len(moi)}")
                dem["so_nut_sinh"] += 1
                if moi == dich:
                    break
        steps.append({"niem_tin": mo_ta(b), "so_trang_thai": len(b), "sinh": sinh,
                      "ghi_chu": "chắc chắn đã hết xe -> dừng" if dich in cha else ""})
    chuoi, b = [], dich
    while cha[b]:
        truoc, p = cha[b]
        chuoi.append({"pha": p, "con_lai": mo_ta(b), "so_trang_thai": len(b)})
        b = truoc
    chuoi.reverse()
    dem["time_ms"] = round((time.perf_counter() - bat_dau) * 1000, 2)
    return {"result": {"chuoi_pha": [x["pha"] for x in chuoi], "dien_bien": [{"pha": "", "con_lai": mo_ta(dau), "so_trang_thai": len(dau)}] + chuoi},
            "steps": steps, "stats": dem}
