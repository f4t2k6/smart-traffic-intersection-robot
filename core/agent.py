"""Tác tử robot điều phối: cảm biến -> cập nhật mô hình -> chọn thuật toán -> hành động.

Mỗi tình huống dùng một thuật toán:
  bình thường        Hill Climbing tối ưu thời gian xanh và thứ tự pha (nhóm 3)
  hoặc chọn từng pha Alpha-Beta nhìn trước 3 lượt (nhóm 6)
  có xe ưu tiên      Min-conflicts xếp lại pha, luồng ưu tiên ở P1 (nhóm 5)
  camera hỏng        Sensorless tìm chuỗi pha chắc chắn xả hết xe (nhóm 4)
  chọn, đổi tuyến    A* trên bản đồ robot đang biết (nhóm 2)
"""
from itertools import groupby

from algorithms.adversarial.alpha_beta import alpha_beta
from algorithms.complex_env._chung import PHA
from algorithms.complex_env.sensorless import sensorless
from algorithms.csp.min_conflicts import min_conflicts
from algorithms.informed.astar import astar
from algorithms.local.hill_climbing import hill_climbing
from core.events import luong_un_tac, phan_loai_xe_dung
from core.traffic_model import DO_TOI_DA, LUONG, NutGiao, phuong_an_co_dinh

PHA_CO_DINH = phuong_an_co_dinh()["pha"]
XANH_LUOT = 10            # Alpha-Beta và Sensorless quyết định từng lượt 10 giây
XE_TOI_DA_KHI_MU = 10     # camera hỏng: giả sử mỗi luồng có nhiều nhất 10 xe chờ
TEN_CACH = {"hill_climbing": "Hill Climbing", "alpha_beta": "Alpha-Beta"}
TEN_SU_CO = {"tai_nan": "tai nạn", "do_trai_phep": "xe đỗ trái phép", "chan_duong": "đường bị chặn"}


class DenCoDinh:
    """Phương án so sánh: 4 pha, mỗi pha 27 giây, không nhìn xe và không biết sự cố."""
    ten = "co_dinh"

    def __init__(self, ban_do):
        self.ban_do, self.nhat_ky = ban_do, []
        self.so_lan_goi = {}                # thuật toán -> số lần đã dùng

    def ke_hoach_den(self, v, t, hang, den, co_luong):
        pa = phuong_an_co_dinh()
        ds = [(pa["pha"][p], pa["xanh"][p]) for p in PHA if co_luong & set(pa["pha"][p])]
        i = sum(map(ord, v)) % len(ds)       # các nút bắt đầu lệch pha nhau
        return ds[i:] + ds[:i]

    def pha_uu_tien(self, v, t, luong):
        return None

    def het_uu_tien(self, v):
        pass

    def giam_sat(self, t, anh, hang):
        return []

    def dem(self, thuat_toan):
        self.so_lan_goi[thuat_toan] = self.so_lan_goi.get(thuat_toan, 0) + 1

    def tim_duong(self, u, dich):
        self.dem("A*")
        return astar(self.ban_do, u, dich)["result"]["duong"]


class RobotDieuPhoi(DenCoDinh):
    """ban_do là bản đồ robot đang biết, có thể cũ hơn thực tế cho tới khi camera phát hiện sự cố."""

    def __init__(self, ban_do, cach="hill_climbing"):
        super().__init__(ban_do)
        self.ten = cach
        self.luu_luong = {}                 # nút -> lưu lượng ước lượng của từng luồng (xe/giây)
        self.trang_thai = {}                # nút -> (g, thứ tự pha) của lần tối ưu trước
        self.lan_xanh = {}                  # nút -> {pha: lần cuối được xanh}
        self.dang_un_tac, self.nho_uu_tien = set(), {}
        self.vua_uu_tien = set()            # nút vừa có xe ưu tiên đi qua, cần chỉnh đèn lại
        self.ghi(0, "mọi nút", "bình thường", TEN_CACH[cach], "đo số xe rồi tính lại đèn sau mỗi chu kỳ" if cach == "hill_climbing"
                 else "cứ 10 giây chọn lại pha cần xanh nhất")

    def ghi(self, t, noi, tinh_huong, thuat_toan, hanh_dong):
        self.nhat_ky.append({"t": t, "noi": noi, "tinh_huong": tinh_huong, "thuat_toan": thuat_toan, "hanh_dong": hanh_dong})

    # ---- cảm biến ----
    def cam_bien(self, v, hang, den):
        """Cập nhật mô hình từ số xe camera đếm được. den: luồng -> xe đến mỗi giây từ lần đếm trước."""
        cu = self.luu_luong.get(v)
        self.luu_luong[v] = {l: den[l] if cu is None else 0.5 * cu[l] + 0.5 * den[l] for l in LUONG}
        return NutGiao(v, self.luu_luong[v], hang)

    def giam_sat(self, t, anh, hang):
        """Nhìn toàn mạng lưới. Trả về các sự cố vừa kết luận được: [(loại, đường)]."""
        for v, h in hang.items():
            tac = luong_un_tac(h)
            if tac and v not in self.dang_un_tac:
                self.dang_un_tac.add(v)
                self.ghi(t, v, "ùn tắc", "", f"{tac[0]} có {h[tac[0]]} xe chờ")
            elif not tac and v in self.dang_un_tac and max(h.values(), default=0) <= 5:
                self.dang_un_tac.discard(v)
                self.ghi(t, v, "hết ùn tắc", "", "hàng chờ đã ngắn lại")
        ra = []
        for a in anh:
            loai = phan_loai_xe_dung(a)
            if loai:
                u, v = a["canh"]
                viec = "báo đường hẹp, xe mới tránh đường này" if loai == "do_trai_phep" else "báo chặn đường, xe đi qua đây được đổi tuyến"
                thay = "thấy rào chắn" if loai == "chan_duong" else f"xe đứng yên {a['giay_dung']} giây"
                self.ghi(t, f"{u}-{v}", TEN_SU_CO[loai], "A*", f"{thay}: {viec}")
                ra.append((loai, a["canh"]))
        return ra

    # ---- quyết định đèn ----
    def ke_hoach_den(self, v, t, hang, den, co_luong):
        """Trả về [(các luồng xanh, số giây)]. hang = None khi camera hỏng."""
        pha_co = [p for p in PHA if co_luong & set(PHA_CO_DINH[p])]
        vua, _ = v in self.vua_uu_tien, self.vua_uu_tien.discard(v)
        if hang is None:
            self.dem("Sensorless")
            kq = sensorless(tuple(None if p in pha_co else 0 for p in PHA), XE_TOI_DA_KHI_MU, XANH_LUOT // 2)
            chuoi = [(p, len(list(n)) * XANH_LUOT) for p, n in groupby(kq["result"]["chuoi_pha"])]
            self.ghi(t, v, "camera hỏng", "Sensorless", "bật lần lượt " + ", ".join(f"{p} {g}s" for p, g in chuoi))
            return [(PHA_CO_DINH[p], g) for p, g in chuoi]
        nut = self.cam_bien(v, hang, den)
        co_xe = [p for p in pha_co if any(hang[l] or nut.luu_luong[l] > 0.002 for l in PHA_CO_DINH[p])]
        if not co_xe:
            return [(PHA_CO_DINH[pha_co[0]], XANH_LUOT)]
        if self.ten == "alpha_beta" and not vua:
            return self.chon_mot_pha(v, t, nut, co_xe)
        s = self.trang_thai.get(v)
        self.dem("Hill Climbing")
        r = hill_climbing(nut, dau=s, max_buoc=40)["result"]
        self.trang_thai[v] = (tuple(r["xanh"][p] for p in PHA), tuple(r["thu_tu"]))
        ra = [(PHA_CO_DINH[p], r["xanh"][p]) for p in r["thu_tu"] if p in co_xe]
        if vua:
            self.ghi(t, v, "xe ưu tiên đã qua", "Hill Climbing", "chỉnh đèn lại để giải tỏa xe đã nhường: "
                     + ", ".join(f"{p} {r['xanh'][p]}s" for p in r["thu_tu"] if p in co_xe))
        elif s and self.trang_thai[v] != s and v in self.dang_un_tac:
            self.ghi(t, v, "mật độ thay đổi", "Hill Climbing",
                     "đèn mới " + ", ".join(f"{p} {r['xanh'][p]}s" for p in r["thu_tu"] if p in co_xe))
        return ra

    def chon_mot_pha(self, v, t, nut, co_xe):
        """Chọn pha cho 10 giây tới. Pha nào sắp đỏ quá lâu thì phải cho xanh trước."""
        lan = self.lan_xanh.setdefault(v, {})
        doi = {p: t - lan.get(p, 0) for p in co_xe}
        lau = max(co_xe, key=lambda p: (doi[p], p))
        if doi[lau] > DO_TOI_DA - 2 * XANH_LUOT:
            chon = lau
        else:
            self.dem("Alpha-Beta")
            diem = alpha_beta(nut, 3)["result"]
            chon = diem["pha"] if diem["pha"] in co_xe else max(co_xe, key=lambda p: (sum(nut.hang_doi[l] for l in PHA_CO_DINH[p]), p))
        lan[chon] = t + XANH_LUOT
        return [(PHA_CO_DINH[chon], XANH_LUOT)]

    def het_uu_tien(self, v):
        self.vua_uu_tien.add(v)

    def pha_uu_tien(self, v, t, luong):
        """Xe ưu tiên tới gần: CSP xếp pha có luồng của xe này, trả về các luồng được xanh cùng nó.
        Xe qua rồi thì ke_hoach_den chạy Hill Climbing để chỉnh đèn lại."""
        if luong not in self.nho_uu_tien:
            self.dem("Min-conflicts")
            gan = min_conflicts(4, (luong,))["result"]["phuong_an"]
            self.nho_uu_tien[luong] = gan["pha"]["P1"]
        self.ghi(t, v, "xe ưu tiên tới gần", "Min-conflicts", "bật xanh " + ", ".join(self.nho_uu_tien[luong]))
        return self.nho_uu_tien[luong]
