"""Trò chơi tại một nút giao.

- Trạng thái: số xe đang chờ của 8 luồng (theo thứ tự LUONG).
- MAX (robot): bật xanh một trong 4 pha trong 10 giây, mỗi luồng của pha đó xả tối đa 5 xe.
- MIN (dòng xe, muốn điều ngược lại): dồn thêm 4 xe vào một hướng, 3 xe đi thẳng và 1 xe rẽ trái.
- Điểm ở lá: âm của tổng thời gian chờ để xả hết xe còn lại, càng gần 0 càng tốt cho robot.
"""
import time

from core.traffic_model import (HUONG, LUONG, LUU_LUONG_BAO_HOA, MAT_PHA, cho_hang_doi,
                                nut_giao_mau, phuong_an_co_dinh)

XANH_LUOT = 10
XE_QUA = int(XANH_LUOT * LUU_LUONG_BAO_HOA)
DON_THANG, DON_TRAI = 3, 1
PHA = phuong_an_co_dinh()["pha"]
VI_TRI = {l: i for i, l in enumerate(LUONG)}


def trang_thai(nut):
    return tuple(nut.hang_doi.get(l, 0) for l in LUONG)


def nuoc_robot(s):
    """(tên pha, trạng thái sau khi xả), xếp theo tên pha."""
    out = []
    for p in sorted(PHA):
        moi = list(s)
        for l in PHA[p]:
            moi[VI_TRI[l]] = max(0, moi[VI_TRI[l]] - XE_QUA)
        out.append((p, tuple(moi)))
    return out


def nuoc_dong_xe(s):
    """(hướng bị dồn xe, trạng thái mới), xếp theo tên hướng."""
    out = []
    for h in sorted(HUONG):
        moi = list(s)
        moi[VI_TRI[f"{h}_thang"]] += DON_THANG
        moi[VI_TRI[f"{h}_trai"]] += DON_TRAI
        out.append((h, tuple(moi)))
    return out


def xac_suat_huong(nut):
    """Hướng nào đông xe đến hơn thì dễ bị dồn xe hơn (dùng cho Expectimax)."""
    tong = sum(nut.luu_luong.values())
    return {h: (nut.luu_luong[f"{h}_thang"] + nut.luu_luong[f"{h}_trai"]) / tong for h in sorted(HUONG)}


def diem(s):
    """Xe còn lại phải đợi ít nhất một lượt đèn nữa rồi mới lần lượt đi qua."""
    return -round(sum(cho_hang_doi(q, XANH_LUOT + MAT_PHA, 10 ** 6, 0) for q in s))


def tao_nut(ten, loai, s):
    return {"ten": ten, "loai": loai, "trang_thai": list(s), "gia_tri": None, "con": []}


def chay(ham_goc, nut, do_sau):
    """Gọi thuật toán tại gốc rồi đóng gói kết quả. ham_goc(goc, s, dem, steps) trả về (giá trị, pha)."""
    bat_dau = time.perf_counter()
    nut = nut or nut_giao_mau()
    s = trang_thai(nut)
    dem, steps = {"do_sau": do_sau, "so_nut_duyet": 0, "so_la": 0, "so_nhanh_tia": 0}, []
    goc = tao_nut("gốc", "MAX", s)
    gia_tri, pha = ham_goc(goc, s, dem, steps)
    dem["time_ms"] = round((time.perf_counter() - bat_dau) * 1000, 2)
    return {"result": {"pha": pha, "luong_xanh": PHA[pha], "gia_tri": round(gia_tri, 2),
                       "diem_tung_pha": {c["ten"]: c["gia_tri"] for c in goc["con"]}, "cay": goc},
            "steps": steps, "stats": dem}


def ghi(steps, duong, loai, gia_tri, ghi_chu=""):
    steps.append({"nut": "/".join(duong) or "gốc", "loai": loai, "gia_tri": round(gia_tri, 2), "ghi_chu": ghi_chu})
