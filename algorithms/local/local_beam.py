import random
import time

from algorithms.local._chung import chi_phi, lang_gieng, trang_thai_dau, mo_ta, ket_qua


def _ngau_nhien(rng, so_buoc=20):
    s = trang_thai_dau()
    for _ in range(so_buoc):
        s = rng.choice(lang_gieng(s))[1]
    return s


def local_beam(nut, k=3, seed=1, max_vong=200):
    bat_dau = time.perf_counter()
    rng = random.Random(seed)
    chum = [trang_thai_dau()]
    while len(chum) < k:
        s = _ngau_nhien(rng)
        if s not in chum:
            chum.append(s)
    chum.sort(key=lambda s: chi_phi(s, nut))
    tot_nhat = chi_phi(chum[0], nut)
    steps = [{"vong": 0, "chum": [mo_ta(s, nut) for s in chum]}]
    for vong in range(1, max_vong + 1):
        ung_vien = {moi for s in chum for _, moi in lang_gieng(s)} | set(chum)
        chum = sorted(ung_vien, key=lambda s: (chi_phi(s, nut), s))[:k]
        moi_tot = chi_phi(chum[0], nut)
        steps.append({"vong": vong, "chum": [mo_ta(s, nut) for s in chum]})
        if moi_tot >= tot_nhat:
            break
        tot_nhat = moi_tot
    stats = {"k": k, "so_vong": len(steps) - 1, "seed": seed, "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}
    return ket_qua(chum[0], nut, steps, stats)
