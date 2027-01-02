from core.traffic_model import (MAT_PHA, CHU_KY, XANH_MIN, XANH_MAX, phuong_an_co_dinh,
                                waiting_time, tre_trung_binh)

BUOC = 2
CHU_KY_MIN, CHU_KY_MAX = 60, 150
PHA = ("P1", "P2", "P3", "P4")

# Trạng thái = (g, thu_tu): g = thời gian xanh của P1..P4, thu_tu = thứ tự bật các pha.
# Chu kỳ không lưu riêng vì suy ra được từ g.


def chu_ky(g):
    return sum(g) + MAT_PHA * len(g)


def thanh_phuong_an(s):
    g, thu_tu = s
    return {"pha": phuong_an_co_dinh()["pha"], "xanh": dict(zip(PHA, g)),
            "chu_ky": chu_ky(g), "thu_tu": list(thu_tu)}


def chi_phi(s, nut):
    return waiting_time(thanh_phuong_an(s), nut)


def trang_thai_dau():
    tong = CHU_KY - MAT_PHA * len(PHA)
    return (tong // len(PHA),) * len(PHA), PHA


def lang_gieng(s):
    """Ba loại nước đi, sinh theo thứ tự cố định để phá hòa giống nhau:
    chuyển 2 giây giữa hai pha, tăng/giảm một pha 2 giây (đổi chu kỳ), đổi chỗ hai pha."""
    g, thu_tu = s
    out = []

    def them(ten, doi):
        moi = tuple(x + doi.get(i, 0) for i, x in enumerate(g))
        if all(XANH_MIN <= x <= XANH_MAX for x in moi) and CHU_KY_MIN <= chu_ky(moi) <= CHU_KY_MAX:
            out.append((ten, (moi, thu_tu)))

    n = len(g)
    for i in range(n):
        for j in range(n):
            if i != j:
                them(f"{PHA[i]}->{PHA[j]}", {i: -BUOC, j: BUOC})
    for i in range(n):
        them(f"{PHA[i]} -{BUOC}s", {i: -BUOC})
        them(f"{PHA[i]} +{BUOC}s", {i: BUOC})
    for i in range(n):
        for j in range(i + 1, n):
            tt = list(thu_tu)
            tt[i], tt[j] = tt[j], tt[i]
            out.append((f"đổi chỗ {thu_tu[i]}, {thu_tu[j]}", (g, tuple(tt))))
    return out


def mo_ta(s, nut):
    """Các cột chung của bảng từng bước."""
    return {"g": s[0], "chu_ky": chu_ky(s[0]), "thu_tu": "".join(p[1:] for p in s[1]),
            "chi_phi": round(chi_phi(s, nut), 1)}


def ket_qua(s, nut, steps, stats):
    pa = thanh_phuong_an(s)
    return {
        "result": {"xanh": pa["xanh"], "chu_ky": pa["chu_ky"], "thu_tu": pa["thu_tu"],
                   "waiting_time": round(waiting_time(pa, nut), 1),
                   "tre_trung_binh": round(tre_trung_binh(pa, nut), 2)},
        "steps": steps,
        "stats": stats,
    }
