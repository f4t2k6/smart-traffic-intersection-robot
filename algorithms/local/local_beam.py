import random
import time

from algorithms.local._chung import chi_phi, lang_gieng, trang_thai_dau, ket_qua


def _ngau_nhien(rng, so_buoc=20):
    g = trang_thai_dau()
    for _ in range(so_buoc):
        g = rng.choice(lang_gieng(g))[1]
    return g


def local_beam(nut, k=3, seed=1, max_vong=200):
    bat_dau = time.perf_counter()
    rng = random.Random(seed)
    chum = [trang_thai_dau()]
    while len(chum) < k:
        g = _ngau_nhien(rng)
        if g not in chum:
            chum.append(g)
    chum.sort(key=lambda g: chi_phi(g, nut))
    tot_nhat = chi_phi(chum[0], nut)
    steps = [{"vong": 0, "chum": [(g, round(chi_phi(g, nut), 1)) for g in chum]}]
    for vong in range(1, max_vong + 1):
        ung_vien = {moi for g in chum for _, moi in lang_gieng(g)} | set(chum)
        chum = sorted(ung_vien, key=lambda g: (chi_phi(g, nut), g))[:k]
        moi_tot = chi_phi(chum[0], nut)
        steps.append({"vong": vong, "chum": [(g, round(chi_phi(g, nut), 1)) for g in chum]})
        if moi_tot >= tot_nhat:
            break
        tot_nhat = moi_tot
    stats = {"k": k, "so_vong": len(steps) - 1, "seed": seed, "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}
    return ket_qua(chum[0], nut, steps, stats)
