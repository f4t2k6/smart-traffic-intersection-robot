import random
import time

from core.traffic_model import phase_csp, gan_co_dinh, gan_thanh_phuong_an


def min_conflicts(so_pha=4, uu_tien=(), max_buoc=200, seed=1, gan_dau=None):
    bat_dau = time.perf_counter()
    rng = random.Random(seed)
    bien, mien, lang_gieng = phase_csp(so_pha, uu_tien)
    gan = dict(gan_dau or gan_co_dinh())
    for l in bien:                       # pha không có trong miền (vd k nhỏ hơn 4) -> gán lại
        if gan.get(l) not in mien[l]:
            gan[l] = mien[l][0]
    ban_dau = dict(gan)

    def so_xung_dot(x, v):
        return sum(1 for y in lang_gieng[x] if gan[y] == v)

    steps = []
    for buoc in range(1, max_buoc + 1):
        dang_xd = [x for x in bien if so_xung_dot(x, gan[x]) > 0]
        if not dang_xd:
            break
        chon_duoc = [x for x in dang_xd if len(mien[x]) > 1] or dang_xd
        x = rng.choice(chon_duoc)
        it_nhat = min(so_xung_dot(x, p) for p in mien[x])
        v = rng.choice([p for p in mien[x] if so_xung_dot(x, p) == it_nhat])
        steps.append({"buoc": buoc, "so_bien_xung_dot": len(dang_xd), "chon": x,
                      "tu": gan[x], "sang": v, "xung_dot_sau": so_xung_dot(x, v)})
        gan[x] = v
    giai_duoc = all(so_xung_dot(x, gan[x]) == 0 for x in bien)
    thay_doi = [x for x in bien if gan[x] != gan_co_dinh()[x]]
    return {"result": {"giai_duoc": giai_duoc, "gan": gan,
                       "phuong_an": gan_thanh_phuong_an(gan) if giai_duoc else None,
                       "luong_doi_pha": thay_doi},
            "steps": steps,
            "stats": {"so_buoc": len(steps), "seed": seed, "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}}
