"""
Nút giao có 4 hướng vào, mỗi hướng đi có 2 luồng (đi thẳng, rẽ trái) -> 8 luồng.
Rẽ phải được phép đi khi đèn đỏ
Đơn vị:
- thời gian tính bằng giây
- lưu lượng tính bằng xe/giây.
"""
import math
from dataclasses import dataclass

HUONG = ["Bac", "Nam", "Dong", "Tay"]
DOI_DIEN = {"Bac": "Nam", "Nam": "Bac", "Dong": "Tay", "Tay": "Dong"}
TRUC = {"Bac": "doc", "Nam": "doc", "Dong": "ngang", "Tay": "ngang"}
LUONG = [f"{h}_{kieu}" for h in HUONG for kieu in ("thang", "trai")]   # 8 luồng

CHU_KY = 120          # C: độ dài một chu kỳ đèn (giây)
MAT_PHA = 3           # thời gian mất khi chuyển pha (vàng + đỏ toàn phần), mỗi pha
LUU_LUONG_BAO_HOA = 0.5   # s: số xe/giây một luồng xả được khi đèn xanh
THOI_GIAN_XET = 3600  # T: khoảng thời gian đánh giá (1 giờ)


def xung_dot(a: str, b: str) -> bool:
    """Hai luồng có cắt nhau không (nếu có thì không được xanh cùng lúc)."""
    ha, ka = a.split("_")
    hb, kb = b.split("_")
    if ha == hb:                      # cùng một hướng vào: đi thẳng và rẽ trái không cắt nhau
        return False
    if TRUC[ha] != TRUC[hb]:          # hai trục vuông góc: luôn cắt nhau
        return True
    # cùng trục, ngược chiều: rẽ trái cắt xe đi thẳng ngược chiều
    if ka == "trai" and kb == "thang":
        return True
    if ka == "thang" and kb == "trai":
        return True
    return False                      # hai luồng thẳng ngược chiều, hoặc hai luồng rẽ trái ngược chiều


def cac_cap_xung_dot():
    return [(a, b) for i, a in enumerate(LUONG) for b in LUONG[i + 1:] if xung_dot(a, b)]


@dataclass
class NutGiao:
    ten: str
    luu_luong: dict      # luồng -> xe/giây đến (lambda)


def nut_giao_mau(kieu: str = "cao_diem") -> NutGiao:
    """Số liệu mẫu để chạy tay và test. 'cao_diem': trục Bắc-Nam đông hơn hẳn."""
    if kieu == "deu":
        return NutGiao("deu", {l: 0.08 for l in LUONG})
    return NutGiao("cao_diem", {
        "Bac_thang": 0.15, "Bac_trai": 0.05, "Nam_thang": 0.13, "Nam_trai": 0.04,
        "Dong_thang": 0.10, "Dong_trai": 0.03, "Tay_thang": 0.08, "Tay_trai": 0.03,
    })


def phuong_an_co_dinh(chu_ky: int = CHU_KY) -> dict:
    """Baseline: 4 pha, chia đều thời gian xanh. Mọi thuật toán so sánh với phương án này."""
    pha = {
        "P1": ["Bac_thang", "Nam_thang"],
        "P2": ["Bac_trai", "Nam_trai"],
        "P3": ["Dong_thang", "Tay_thang"],
        "P4": ["Dong_trai", "Tay_trai"],
    }
    tong_xanh = chu_ky - MAT_PHA * len(pha)
    return {"pha": pha, "xanh": {p: tong_xanh / len(pha) for p in pha}, "chu_ky": chu_ky}


def tre_mot_luong(lam: float, xanh: float, chu_ky: float) -> float:
    """Thời gian chờ trung bình của một xe trong luồng (giây).

    - Phần đều (công thức Webster): xe phải đợi hết đèn đỏ.
    - Phần quá tải: nếu xe đến nhiều hơn khả năng xả (x > 1), hàng đợi dài dần,
      trung bình mỗi xe chờ thêm T/2 * (x - 1).
    """
    if lam <= 0:
        return 0.0
    ti_le_xanh = xanh / chu_ky
    x = lam / (LUU_LUONG_BAO_HOA * ti_le_xanh)          # mức bão hòa
    tre_deu = 0.5 * chu_ky * (1 - ti_le_xanh) ** 2 / (1 - min(1.0, x) * ti_le_xanh)
    tre_qua_tai = THOI_GIAN_XET / 2 * (x - 1) if x > 1 else 0.0
    return tre_deu + tre_qua_tai


def waiting_time(phuong_an: dict, nut: NutGiao) -> float:
    """Tổng thời gian chờ (xe·giây) của mọi xe đến nút giao trong T giây.

    phuong_an = {"pha": {"P1": [luồng...]}, "xanh": {"P1": giây}, "chu_ky": giây}
    Luồng không nằm trong pha nào coi như không bao giờ được xanh (phạt rất nặng).
    """
    tong = 0.0
    da_xep = set()
    for p, ds_luong in phuong_an["pha"].items():
        for l in ds_luong:
            da_xep.add(l)
            tong += nut.luu_luong[l] * THOI_GIAN_XET * tre_mot_luong(nut.luu_luong[l], phuong_an["xanh"][p], phuong_an["chu_ky"])
    for l in LUONG:
        if l not in da_xep and nut.luu_luong[l] > 0:
            tong += math.inf
    return tong


def tre_trung_binh(phuong_an: dict, nut: NutGiao) -> float:
    """Thời gian chờ trung bình của một xe (giây), dễ đọc hơn tổng."""
    so_xe = sum(nut.luu_luong.values()) * THOI_GIAN_XET
    return waiting_time(phuong_an, nut) / so_xe

def phase_csp(so_pha: int = 4, uu_tien: tuple = ()):
    """
    Biến: 8 luồng. Miền: P1..Pk. Ràng buộc:
      - nhị phân: hai luồng xung đột phải khác pha (a != b);
      - một ngôi: luồng ưu tiên (xe cứu thương, xe buýt) phải ở P1.
    Trả về (bien, mien, lang_gieng) với lang_gieng[l] = các luồng xung đột với l.
    """
    pha = [f"P{i}" for i in range(1, so_pha + 1)]
    mien = {l: (["P1"] if l in uu_tien else list(pha)) for l in LUONG}
    lang_gieng = {l: [m for m in LUONG if m != l and xung_dot(l, m)] for l in LUONG}
    return list(LUONG), mien, lang_gieng


def gan_hop_le(gan: dict) -> bool:
    return all(gan[a] != gan[b] for a, b in cac_cap_xung_dot() if a in gan and b in gan)


def gan_thanh_phuong_an(gan: dict, chu_ky: int = CHU_KY) -> dict:
    """Đổi phép gán luồng -> pha thành phương án đèn, chia đều thời gian xanh."""
    pha = {}
    for l in LUONG:
        pha.setdefault(gan[l], []).append(l)
    pha = dict(sorted(pha.items()))
    tong_xanh = chu_ky - MAT_PHA * len(pha)
    return {"pha": pha, "xanh": {p: tong_xanh / len(pha) for p in pha}, "chu_ky": chu_ky}


def gan_co_dinh() -> dict:
    """Phép gán của phương án cố định (điểm xuất phát cho Min-conflicts)."""
    return {l: p for p, ds in phuong_an_co_dinh()["pha"].items() for l in ds}
