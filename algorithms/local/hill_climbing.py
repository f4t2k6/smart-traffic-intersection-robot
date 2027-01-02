import time

from algorithms.local._chung import chi_phi, lang_gieng, trang_thai_dau, mo_ta, ket_qua


def hill_climbing(nut, dau=None, max_buoc=1000):
    bat_dau = time.perf_counter()
    s = dau or trang_thai_dau()
    hien_tai = chi_phi(s, nut)
    steps = [{"buoc": 0, **mo_ta(s, nut), "ghi_chu": "trạng thái đầu"}]
    so_danh_gia = 1
    for buoc in range(1, max_buoc + 1):
        tot_nhat, s_tot, nuoc_tot = hien_tai, None, None
        for nuoc, moi in lang_gieng(s):
            c = chi_phi(moi, nut)
            so_danh_gia += 1
            if c < tot_nhat:
                tot_nhat, s_tot, nuoc_tot = c, moi, nuoc
        if s_tot is None:
            steps.append({"buoc": buoc, **mo_ta(s, nut), "ghi_chu": "không láng giềng nào tốt hơn -> dừng"})
            break
        s, hien_tai = s_tot, tot_nhat
        steps.append({"buoc": buoc, **mo_ta(s, nut), "ghi_chu": nuoc_tot})
    stats = {"so_buoc": len(steps) - 1, "so_lan_danh_gia": so_danh_gia, "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}
    return ket_qua(s, nut, steps, stats)
