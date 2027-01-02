import random
import time

from core.traffic_model import phase_csp, gan_co_dinh, gan_thanh_phuong_an, tong_xanh, CHU_KY


def min_conflicts(so_pha=4, uu_tien=(), max_buoc=2000, seed=1, gan_dau=None, nut=None, chu_ky=CHU_KY, p_ngau_nhien=0.1):
    """p_ngau_nhien: xác suất đi một bước ngẫu nhiên, để không kẹt ở cực trị địa phương."""
    bat_dau = time.perf_counter()
    rng = random.Random(seed)
    bien, mien, lang_gieng, thoa = phase_csp(so_pha, uu_tien, nut, chu_ky)
    bien_xanh = [x for x in bien if x.startswith("xanh_")]
    tong = tong_xanh(so_pha, chu_ky)
    gan_goc = gan_dau or gan_co_dinh()
    gan = {x: gan_goc.get(x) for x in bien}
    for l in bien:                       # giá trị không có trong miền (vd k nhỏ hơn 4) -> gán lại
        if gan.get(l) not in mien[l]:
            gan[l] = mien[l][0]

    def so_xung_dot(x, v):
        dem = sum(1 for y in lang_gieng[x] if not thoa(x, v, y, gan[y]))
        if x in bien_xanh and sum(gan[y] for y in bien_xanh if y != x) + v != tong:
            dem += 1                     # tổng thời gian xanh không khớp chu kỳ
        return dem

    steps = []
    for buoc in range(1, max_buoc + 1):
        dang_xd = [x for x in bien if so_xung_dot(x, gan[x]) > 0]
        if not dang_xd:
            break
        chon_duoc = [x for x in dang_xd if len(mien[x]) > 1] or dang_xd
        x = rng.choice(chon_duoc)
        it_nhat = min(so_xung_dot(x, p) for p in mien[x])
        ngau_nhien = rng.random() < p_ngau_nhien
        v = rng.choice([p for p in mien[x] if ngau_nhien or so_xung_dot(x, p) == it_nhat])
        steps.append({"buoc": buoc, "so_bien_xung_dot": len(dang_xd), "chon": x,
                      "tu": gan[x], "sang": v, "xung_dot_sau": so_xung_dot(x, v), "ngau_nhien": ngau_nhien})
        gan[x] = v
    giai_duoc = all(so_xung_dot(x, gan[x]) == 0 for x in bien)
    thay_doi = [x for x in bien if gan[x] != gan_goc.get(x)]
    return {"result": {"giai_duoc": giai_duoc, "gan": gan,
                       "phuong_an": gan_thanh_phuong_an(gan, chu_ky) if giai_duoc else None,
                       "bien_thay_doi": thay_doi},
            "steps": steps,
            "stats": {"so_buoc": len(steps), "seed": seed, "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}}
