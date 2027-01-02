import heapq
import time

from algorithms.uninformed._chung import ket_qua
from core.graph import lan_nguoc


def greedy(do_thi, dau, dich):
    """Luôn đi về nút trông gần đích nhất (h nhỏ nhất), không quan tâm đã tốn bao nhiêu thời gian."""
    bat_dau = time.perf_counter()

    def h(u):
        return do_thi.h_thoi_gian(u, dich)

    cha = {dau: None}                    # mỗi nút chỉ vào biên một lần vì h không đổi
    bien = [(h(dau), dau)]
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 1, "bien_lon_nhat": 1}
    while bien:
        hu, u = heapq.heappop(bien)
        if u == dich:
            steps.append({"mo_rong": u, "h": 0, "sinh": [], "bien": in_bien(bien), "ghi_chu": "lấy đích ra khỏi biên -> dừng"})
            return ket_qua(do_thi, lan_nguoc(cha, dich), steps, dem, bat_dau)
        dem["so_nut_mo_rong"] += 1
        sinh = [v for v in do_thi.ke(u) if v not in cha]
        for v in sinh:
            cha[v] = u
            heapq.heappush(bien, (h(v), v))
        dem["so_nut_sinh"] += len(sinh)
        dem["bien_lon_nhat"] = max(dem["bien_lon_nhat"], len(bien))
        steps.append({"mo_rong": u, "h": round(hu, 1), "sinh": sinh, "bien": in_bien(bien), "ghi_chu": ""})
    return ket_qua(do_thi, None, steps, dem, bat_dau)


def in_bien(bien):
    return [f"{v}:{round(x, 1):g}" for x, v in sorted(bien)]
