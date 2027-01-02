import heapq
import time

from algorithms.uninformed._chung import ket_qua
from core.graph import lan_nguoc


def astar(do_thi, dau, dich):
    """Lấy nút có f = g + h nhỏ nhất.

    g: số giây đã đi, tính cả mật độ xe. h: số giây ít nhất còn lại (bay thẳng, tốc độ cao nhất).
    h không bao giờ vượt thời gian thật nên tuyến tìm được là nhanh nhất.
    """
    bat_dau = time.perf_counter()
    g, cha, da_dong = {dau: 0}, {dau: None}, set()
    bien = [(do_thi.h_thoi_gian(dau, dich), dau)]          # cùng f thì nút có tên nhỏ hơn ra trước
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 1, "bien_lon_nhat": 1}

    def con_cho():
        return {v: f for f, v in sorted(bien, reverse=True) if v not in da_dong}     # giữ bản có f nhỏ nhất

    def ghi(u, f, sinh, ghi_chu):
        cho = sorted((x, v) for v, x in con_cho().items())
        dem["bien_lon_nhat"] = max(dem["bien_lon_nhat"], len(cho))
        steps.append({"mo_rong": u, "g": round(g[u], 1), "h": round(f - g[u], 1), "f": round(f, 1), "sinh": sinh,
                      "bien": [f"{v}:{round(x, 1):g}" for x, v in cho], "ghi_chu": ghi_chu})

    while bien:
        f, u = heapq.heappop(bien)
        if u in da_dong:                 # bản cũ, đã có đường nhanh hơn tới u
            continue
        da_dong.add(u)
        if u == dich:
            ghi(u, f, [], "lấy đích ra khỏi biên -> dừng")
            return ket_qua(do_thi, lan_nguoc(cha, dich), steps, dem, bat_dau)
        dem["so_nut_mo_rong"] += 1
        sinh, nhanh_hon = [], []
        for v in do_thi.ke(u):
            moi = g[u] + do_thi.thoi_gian(u, v)
            if v not in da_dong and moi < g.get(v, float("inf")):
                (nhanh_hon if v in g else sinh).append(v)
                g[v], cha[v] = moi, u
                heapq.heappush(bien, (moi + do_thi.h_thoi_gian(v, dich), v))
                dem["so_nut_sinh"] += 1
        ghi(u, f, sinh, f"tìm được đường nhanh hơn tới {', '.join(nhanh_hon)}" if nhanh_hon else "")
    return ket_qua(do_thi, None, steps, dem, bat_dau)
