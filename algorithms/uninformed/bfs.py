import time
from collections import deque

from algorithms.uninformed._chung import ket_qua
from core.graph import lan_nguoc


def bfs(do_thi, dau, dich):
    """Hàng đợi FIFO, kiểm tra đích ngay khi sinh nút. Tuyến tìm được qua ít chặng nhất."""
    bat_dau = time.perf_counter()
    cha = {dau: None}                    # cũng là tập các nút đã thấy
    bien = deque([dau])
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 1, "bien_lon_nhat": 1}
    if dau == dich:
        return ket_qua(do_thi, [dau], steps, dem, bat_dau)
    while bien:
        u = bien.popleft()
        dem["so_nut_mo_rong"] += 1
        sinh, gap_dich = [], False
        for v in do_thi.ke(u):
            if v not in cha:
                cha[v] = u
                sinh.append(v)
                dem["so_nut_sinh"] += 1
                if v == dich:
                    gap_dich = True
                    break
                bien.append(v)
        dem["bien_lon_nhat"] = max(dem["bien_lon_nhat"], len(bien))
        steps.append({"mo_rong": u, "sinh": sinh, "bien": list(bien),
                      "ghi_chu": "gặp đích khi sinh nút -> dừng" if gap_dich else ""})
        if gap_dich:
            return ket_qua(do_thi, lan_nguoc(cha, dich), steps, dem, bat_dau)
    return ket_qua(do_thi, None, steps, dem, bat_dau)
