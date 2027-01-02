import math
import random
import time

from algorithms.local._chung import chi_phi, lang_gieng, trang_thai_dau, mo_ta, ket_qua


def simulated_annealing(nut, dau=None, t0=500.0, alpha=0.99, t_min=1.0, seed=1):
    bat_dau = time.perf_counter()
    rng = random.Random(seed)
    s = dau or trang_thai_dau()
    hien_tai = chi_phi(s, nut)
    s_tot, c_tot = s, hien_tai
    T, buoc = t0, 0
    steps = [{"buoc": 0, "T": round(T, 2), **mo_ta(s, nut), "ghi_chu": "trạng thái đầu"}]
    nhan_xau = 0
    while T > t_min:
        buoc += 1
        nuoc, moi = rng.choice(lang_gieng(s))
        c = chi_phi(moi, nut)
        delta = c - hien_tai
        if delta < 0:
            ghi_chu = f"{nuoc}: tốt hơn {-delta:.1f}, nhận"
            s, hien_tai = moi, c
        else:
            p = math.exp(-delta / T)
            r = rng.random()
            if r < p:
                ghi_chu = f"{nuoc}: xấu hơn {delta:.1f}, p={p:.3f}, r={r:.3f} -> NHẬN"
                s, hien_tai = moi, c
                nhan_xau += 1
            else:
                ghi_chu = f"{nuoc}: xấu hơn {delta:.1f}, p={p:.3f}, r={r:.3f} -> bỏ"
        if hien_tai < c_tot:
            s_tot, c_tot = s, hien_tai
        steps.append({"buoc": buoc, "T": round(T, 2), **mo_ta(s, nut), "ghi_chu": ghi_chu})
        T *= alpha
    stats = {"so_buoc": buoc, "so_lan_nhan_nuoc_xau": nhan_xau, "seed": seed,
             "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}
    return ket_qua(s_tot, nut, steps, stats)
