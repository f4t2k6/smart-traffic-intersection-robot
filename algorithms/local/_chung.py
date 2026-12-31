from core.traffic_model import MAT_PHA, CHU_KY, phuong_an_co_dinh, waiting_time, tre_trung_binh

XANH_MIN, XANH_MAX, BUOC = 10, 60, 2
PHA = ["P1", "P2", "P3", "P4"]


def thanh_phuong_an(g):
    pa = phuong_an_co_dinh(CHU_KY)
    pa["xanh"] = dict(zip(PHA, g))
    return pa


def chi_phi(g, nut):
    return waiting_time(thanh_phuong_an(g), nut)


def trang_thai_dau():
    tong = CHU_KY - MAT_PHA * len(PHA)
    return tuple([tong // len(PHA)] * len(PHA))


def lang_gieng(g):
    """Sinh láng giềng theo thứ tự (i, j) tăng dần để phá hòa cố định."""
    out = []
    for i in range(len(g)):
        for j in range(len(g)):
            if i != j and g[i] - BUOC >= XANH_MIN and g[j] + BUOC <= XANH_MAX:
                moi = list(g)
                moi[i] -= BUOC
                moi[j] += BUOC
                out.append((f"{PHA[i]}->{PHA[j]}", tuple(moi)))
    return out


def ket_qua(g, nut, steps, stats):
    return {
        "result": {"xanh": dict(zip(PHA, g)), "waiting_time": round(chi_phi(g, nut), 1),
                   "tre_trung_binh": round(tre_trung_binh(thanh_phuong_an(g), nut), 2)},
        "steps": steps,
        "stats": stats,
    }
