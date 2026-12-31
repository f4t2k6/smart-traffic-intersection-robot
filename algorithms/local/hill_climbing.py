import time

from algorithms.local._chung import chi_phi, lang_gieng, trang_thai_dau, ket_qua


def hill_climbing(nut, g0=None, max_buoc=1000):
    bat_dau = time.perf_counter()
    g = tuple(g0) if g0 else trang_thai_dau()
    hien_tai = chi_phi(g, nut)
    steps = [{"buoc": 0, "g": g, "chi_phi": round(hien_tai, 1), "ghi_chu": "trạng thái đầu"}]
    so_danh_gia = 1
    for buoc in range(1, max_buoc + 1):
        tot_nhat, g_tot, nuoc_tot = hien_tai, None, None
        for nuoc, moi in lang_gieng(g):
            c = chi_phi(moi, nut)
            so_danh_gia += 1
            if c < tot_nhat:
                tot_nhat, g_tot, nuoc_tot = c, moi, nuoc
        if g_tot is None:
            steps.append({"buoc": buoc, "g": g, "chi_phi": round(hien_tai, 1), "ghi_chu": "không láng giềng nào tốt hơn -> dừng"})
            break
        g, hien_tai = g_tot, tot_nhat
        steps.append({"buoc": buoc, "g": g, "chi_phi": round(hien_tai, 1), "ghi_chu": nuoc_tot})
    stats = {"so_buoc": len(steps) - 1, "so_lan_danh_gia": so_danh_gia, "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}
    return ket_qua(g, nut, steps, stats)
