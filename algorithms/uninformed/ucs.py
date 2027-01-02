import heapq
import time

from algorithms.uninformed._chung import ket_qua
from core.graph import lan_nguoc


def ucs(do_thi, dau, dich, chi_phi="chieu_dai"):
    """Luôn lấy nút có g nhỏ nhất, kiểm tra đích khi lấy ra. chi_phi: 'chieu_dai' hoặc 'thoi_gian'."""
    bat_dau = time.perf_counter()
    gia = getattr(do_thi, chi_phi)
    g, cha = {dau: 0}, {dau: None}
    bien, da_dong = [(0, dau)], set()    # cùng g thì nút có tên nhỏ hơn ra trước
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 1, "bien_lon_nhat": 1}
    while bien:
        gu, u = heapq.heappop(bien)
        if u in da_dong:                 # bản cũ, đã có đường rẻ hơn tới u
            continue
        da_dong.add(u)
        if u == dich:
            steps.append({"mo_rong": u, "g": round(gu, 1), "sinh": [], "bien": con_cho(bien, g, da_dong),
                          "ghi_chu": "lấy đích ra khỏi biên -> dừng"})
            return ket_qua(do_thi, lan_nguoc(cha, dich), steps, dem, bat_dau)
        dem["so_nut_mo_rong"] += 1
        sinh, re_hon = [], []
        for v in do_thi.ke(u):
            moi = gu + gia(u, v)
            if v not in da_dong and moi < g.get(v, float("inf")):
                (re_hon if v in g else sinh).append(v)
                g[v], cha[v] = moi, u
                heapq.heappush(bien, (moi, v))
                dem["so_nut_sinh"] += 1
        cho = con_cho(bien, g, da_dong)
        dem["bien_lon_nhat"] = max(dem["bien_lon_nhat"], len(cho))
        steps.append({"mo_rong": u, "g": round(gu, 1), "sinh": sinh, "bien": cho,
                      "ghi_chu": f"tìm được đường rẻ hơn tới {', '.join(re_hon)}" if re_hon else ""})
    return ket_qua(do_thi, None, steps, dem, bat_dau)


def con_cho(bien, g, da_dong):
    """Biên để in ra bảng: bỏ các bản cũ, ghi kèm g."""
    return [f"{v}:{round(c, 1):g}" for c, v in sorted(bien) if v not in da_dong and c == g[v]]
