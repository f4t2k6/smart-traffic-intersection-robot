"""
Nút giao có 4 hướng vào, mỗi hướng đi có 2 luồng (đi thẳng, rẽ trái) -> 8 luồng.
Rẽ phải được phép đi khi đèn đỏ
Đơn vị:
- thời gian tính bằng giây
- lưu lượng tính bằng xe/giây.
"""
import math
from dataclasses import dataclass, field

HUONG = ["Bac", "Nam", "Dong", "Tay"]
DOI_DIEN = {"Bac": "Nam", "Nam": "Bac", "Dong": "Tay", "Tay": "Dong"}
TRUC = {"Bac": "doc", "Nam": "doc", "Dong": "ngang", "Tay": "ngang"}
LUONG = [f"{h}_{kieu}" for h in HUONG for kieu in ("thang", "trai")]   # 8 luồng

CHU_KY = 120          # C: độ dài một chu kỳ đèn (giây)
MAT_PHA = 3           # thời gian mất khi chuyển pha (vàng + đỏ toàn phần), mỗi pha
LUU_LUONG_BAO_HOA = 0.5   # s: số xe/giây một luồng xả được khi đèn xanh
THOI_GIAN_XET = 3600  # T: khoảng thời gian đánh giá (1 giờ)
XANH_MIN, XANH_MAX = 10, 60   # giới hạn thời gian xanh của một pha
DO_TOI_DA = 105       # một luồng không phải chờ đèn đỏ lâu hơn mức này
BUOC_XANH = 3         # CSP chỉ xét các thời gian xanh là bội của 3 giây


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
    hang_doi: dict = field(default_factory=dict)   # luồng -> số xe đang chờ sẵn lúc bắt đầu


def nut_giao_mau(kieu: str = "cao_diem") -> NutGiao:
    """Số liệu mẫu để chạy tay và test. 'cao_diem': trục Bắc-Nam đông hơn hẳn,
    nhưng lúc bắt đầu trục Đông-Tây đang có nhiều xe chờ sẵn."""
    if kieu == "deu":
        return NutGiao("deu", {l: 0.08 for l in LUONG})
    if kieu == "ket":          # Hill Climbing kẹt ở cực trị địa phương, SA thoát được
        return NutGiao("ket", dict(zip(LUONG, (0.05, 0.07, 0.03, 0.04, 0.04, 0.23, 0.09, 0.06))),
                       dict(zip(LUONG, (36, 16, 8, 0, 35, 2, 37, 13))))
    if kieu == "doi_khang":    # Minimax và Expectimax chọn hai pha khác nhau
        return NutGiao("doi_khang", nut_giao_mau().luu_luong, dict(zip(LUONG, (1, 3, 7, 3, 0, 6, 5, 4))))
    return NutGiao("cao_diem", {
        "Bac_thang": 0.15, "Bac_trai": 0.05, "Nam_thang": 0.13, "Nam_trai": 0.04,
        "Dong_thang": 0.10, "Dong_trai": 0.03, "Tay_thang": 0.08, "Tay_trai": 0.03,
    }, {
        "Bac_thang": 4, "Bac_trai": 2, "Nam_thang": 3, "Nam_trai": 1,
        "Dong_thang": 12, "Dong_trai": 3, "Tay_thang": 9, "Tay_trai": 2,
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


def cho_hang_doi(so_xe: int, bat_dau: float, xanh: float, chu_ky: float) -> float:
    """Tổng thời gian chờ của các xe đang đứng sẵn, khi pha của chúng bật xanh ở giây bat_dau.

    Mỗi xe cần 1/s giây xanh. Xe không kịp qua trong lượt này phải chờ lượt xanh của chu kỳ sau.
    """
    moi_luot = max(1, int(xanh * LUU_LUONG_BAO_HOA))      # số xe qua được trong một lượt xanh
    return sum(bat_dau + (i // moi_luot) * chu_ky + (i % moi_luot) / LUU_LUONG_BAO_HOA
               for i in range(so_xe))


def thoi_diem_xanh(phuong_an: dict) -> dict:
    """Giây bắt đầu xanh của từng pha, tính theo thứ tự pha."""
    t, bat_dau = 0, {}
    for p in phuong_an.get("thu_tu", list(phuong_an["pha"])):
        bat_dau[p] = t
        t += phuong_an["xanh"][p] + MAT_PHA
    return bat_dau


def waiting_time(phuong_an: dict, nut: NutGiao) -> float:
    """Tổng thời gian chờ (xe·giây) của mọi xe đến nút giao trong T giây.

    phuong_an = {"pha": {"P1": [luồng...]}, "xanh": {"P1": giây}, "chu_ky": giây,
                 "thu_tu": ["P1", ...]}   (không có thì lấy theo thứ tự trong "pha")
    Gồm hai phần: xe đến đều trong T giây, và xe đang chờ sẵn (phần này phụ thuộc thứ tự pha).
    Luồng không nằm trong pha nào coi như không bao giờ được xanh (phạt rất nặng).
    """
    tong = 0.0
    da_xep = set()
    bat_dau = thoi_diem_xanh(phuong_an)
    for p, ds_luong in phuong_an["pha"].items():
        for l in ds_luong:
            da_xep.add(l)
            tong += nut.luu_luong[l] * THOI_GIAN_XET * tre_mot_luong(nut.luu_luong[l], phuong_an["xanh"][p], phuong_an["chu_ky"])
            tong += cho_hang_doi(nut.hang_doi.get(l, 0), bat_dau[p], phuong_an["xanh"][p], phuong_an["chu_ky"])
    for l in LUONG:
        if l not in da_xep and nut.luu_luong[l] > 0:
            tong += math.inf
    return tong


def tre_trung_binh(phuong_an: dict, nut: NutGiao) -> float:
    """Thời gian chờ trung bình của một xe (giây), dễ đọc hơn tổng."""
    so_xe = sum(nut.luu_luong.values()) * THOI_GIAN_XET + sum(nut.hang_doi.values())
    return waiting_time(phuong_an, nut) / so_xe


def xanh_can(luong: str, nut: NutGiao, chu_ky: int = CHU_KY) -> float:
    """Thời gian xanh ít nhất để xả hết số xe đến trong một chu kỳ: lambda * C / s."""
    return round(nut.luu_luong[luong] * chu_ky / LUU_LUONG_BAO_HOA, 6)


def phase_csp(so_pha: int = 4, uu_tien: tuple = (), nut: NutGiao = None, chu_ky: int = CHU_KY):
    """
    Biến: 8 luồng (miền P1..Pk) và k thời gian xanh xanh_P1..xanh_Pk (miền: bội của 3 giây).
    Ràng buộc:
      - một ngôi: luồng ưu tiên (xe cứu thương, xe cứu hỏa) ở P1;
                  xanh trong [XANH_MIN, XANH_MAX]; đỏ = C - xanh <= DO_TOI_DA;
      - hai ngôi: hai luồng cắt nhau khác pha;
                  luồng l ở pha p thì xanh_p >= xanh_can(l) (chỉ xét khi có nut);
      - toàn cục: tổng thời gian xanh = C - thời gian mất khi chuyển pha (xem tong_xanh).
    Trả về (bien, mien, lang_gieng, thoa); thoa(x, a, y, b) cho biết x=a, y=b có hợp lệ không.
    """
    pha = [f"P{i}" for i in range(1, so_pha + 1)]
    bien_xanh = [f"xanh_{p}" for p in pha]
    it_nhat = max(XANH_MIN, chu_ky - DO_TOI_DA)
    mien = {l: (["P1"] if l in uu_tien else list(pha)) for l in LUONG}
    for x in bien_xanh:
        mien[x] = [g for g in range(0, XANH_MAX + 1, BUOC_XANH) if g >= it_nhat]
    lang_gieng = {l: [m for m in LUONG if m != l and xung_dot(l, m)] for l in LUONG}
    can = {l: xanh_can(l, nut, chu_ky) for l in LUONG} if nut else {}
    if nut:
        for l in LUONG:
            lang_gieng[l] += bien_xanh
        for x in bien_xanh:
            lang_gieng[x] = list(LUONG)
    else:
        for x in bien_xanh:
            lang_gieng[x] = []

    def thoa(x, a, y, b):
        if x.startswith("xanh_"):
            x, a, y, b = y, b, x, a
        if y.startswith("xanh_"):                 # x là luồng, y là thời gian xanh
            return y != f"xanh_{a}" or b >= can[x]
        return a != b                             # hai luồng cắt nhau

    return LUONG + bien_xanh, mien, lang_gieng, thoa


def tong_xanh(so_pha: int, chu_ky: int = CHU_KY) -> int:
    return chu_ky - MAT_PHA * so_pha


def gan_hop_le(gan: dict) -> bool:
    return all(gan[a] != gan[b] for a, b in cac_cap_xung_dot() if a in gan and b in gan)


def gan_thanh_phuong_an(gan: dict, chu_ky: int = CHU_KY) -> dict:
    """Đổi lời giải CSP (luồng -> pha, xanh_P -> giây) thành phương án đèn."""
    ds_pha = sorted(x[5:] for x in gan if x.startswith("xanh_"))
    return {"pha": {p: [l for l in LUONG if gan[l] == p] for p in ds_pha},
            "xanh": {p: gan[f"xanh_{p}"] for p in ds_pha}, "chu_ky": chu_ky}


def loi_vi_pham(phuong_an: dict, nut: NutGiao = None, uu_tien: tuple = ()) -> list:
    """Kiểm tra lại một phương án đèn, trả về danh sách ràng buộc bị vi phạm (rỗng = hợp lệ)."""
    loi, C = [], phuong_an["chu_ky"]
    for p, ds in phuong_an["pha"].items():
        g = phuong_an["xanh"][p]
        if not XANH_MIN <= g <= XANH_MAX:
            loi.append(f"{p}: xanh {g}s ngoài [{XANH_MIN}, {XANH_MAX}]")
        if C - g > DO_TOI_DA:
            loi.append(f"{p}: đỏ {C - g}s quá {DO_TOI_DA}s")
        loi += [f"{p}: {a} cắt {b}" for i, a in enumerate(ds) for b in ds[i + 1:] if xung_dot(a, b)]
        if nut:
            loi += [f"{p}: {l} cần {xanh_can(l, nut, C):.1f}s xanh, chỉ có {g}s" for l in ds if g < xanh_can(l, nut, C)]
    loi += [f"{l} phải ở P1" for l in uu_tien if l not in phuong_an["pha"]["P1"]]
    if sum(phuong_an["xanh"].values()) != tong_xanh(len(phuong_an["pha"]), C):
        loi.append("tổng thời gian xanh không khớp chu kỳ")
    return loi


def gan_co_dinh() -> dict:
    """Phép gán của phương án cố định (điểm xuất phát cho Min-conflicts)."""
    pa = phuong_an_co_dinh()
    gan = {l: p for p, ds in pa["pha"].items() for l in ds}
    gan.update({f"xanh_{p}": int(g) for p, g in pa["xanh"].items()})
    return gan
