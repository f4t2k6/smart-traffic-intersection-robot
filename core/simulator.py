"""Mô phỏng cả mạng lưới theo từng giây: xe chạy trên đường, xếp hàng ở nút giao, đi khi đèn xanh.

Giả định: mỗi luồng xả 0,5 xe/giây khi xanh; rẽ phải đi tự do; xe thường phải nhường đường: xe đang chạy
bị xe ưu tiên vượt thì tấp vào lề mất 4 giây, xe đang chờ dạt sang bên để xe ưu tiên lên đầu hàng (vẫn chờ đèn xanh); xe đã vào đường trước khi có tai nạn thì vẫn đi hết đường đó.
"""
import copy
import heapq
import random
from collections import deque

from core.agent import DenCoDinh, RobotDieuPhoi
from core.events import SuKien, luong_un_tac
from core.traffic_model import DOI_DIEN, LUONG, LUU_LUONG_BAO_HOA, MAT_PHA

MUC_XE = {"thua": 0.5, "vua": 1.0, "dong": 1.5}     # số xe vào mạng lưới mỗi giây
TINH_HUONG = ("cuu_thuong", "cuu_hoa", "tai_nan", "do_trai_phep", "camera_hong", "tang_xe")
BEN_TRAI = {"Bac": "Dong", "Nam": "Tay", "Dong": "Nam", "Tay": "Bac"}    # từ hướng này vào, rẽ trái thì ra hướng nào
CHAN_HAN = ("tai_nan", "chan_duong")     # sự cố làm đường không đi được nữa
CHIEU_DAI_XE = 7          # mét đường một xe chiếm khi xếp hàng
GIAY_NHUONG = 4           # giây một xe mất đi khi tấp vào lề nhường xe ưu tiên
NHIN_TRUOC = 15           # xe ưu tiên còn 15 giây nữa tới đèn thì robot bắt đầu dọn đường
SO = {l: str(i) for i, l in enumerate(LUONG)}


def phia(do_thi, v, u):
    """Nút u nằm ở hướng nào của nút v."""
    a, b = do_thi.nut[v], do_thi.nut[u]
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    if abs(dy) > abs(dx):
        return "Bac" if dy < 0 else "Nam"
    return "Dong" if dx > 0 else "Tay"


def luong_cua(do_thi, u, v, w):
    """Xe đi u -> v -> w thì ở nút v thuộc luồng nào. Rẽ phải là '<hướng>_phai'."""
    vao, ra = phia(do_thi, v, u), phia(do_thi, v, w)
    if ra == DOI_DIEN[vao]:
        return f"{vao}_thang"
    return f"{vao}_trai" if ra in (BEN_TRAI[vao], vao) else f"{vao}_phai"


class Xe:
    def __init__(self, loai, sinh, dau, dich):
        self.loai, self.sinh, self.dau, self.dich = loai, sinh, dau, dich
        self.uu_tien = loai in ("cuu_thuong", "cuu_hoa")
        self.tuyen, self.i = None, 0        # xe đang trên đường tuyen[i] -> tuyen[i + 1]
        self.da_nhuong = False              # đã từng nhường đường cho xe ưu tiên
        self.chang = []                     # [từ, đến, giây vào, giây tới cuối đường, giây rời đi, luồng]
        self.xong = None

    def cho(self, T):
        """Tổng số giây đứng chờ, tính cả xe còn đang chờ khi hết giờ."""
        ngoai = (self.chang[0][2] if self.chang else T) - self.sinh
        return ngoai + sum((T if c[4] is None else c[4]) - c[3] for c in self.chang if c[3] < T)


class Den:
    """Đèn của một nút: hàng các (luồng xanh, số giây) sắp bật, giữa hai pha có 3 giây chuyển."""

    def __init__(self):
        self.xanh, self.het, self.sap, self.lich_su = (), 0, deque(), []
        self.giu_cho = None                 # xe ưu tiên đang được dọn đường

    def doi(self, t, xanh, giay):
        self.xanh, self.het = tuple(xanh), t + giay
        ma = "".join(sorted(SO[l] for l in xanh))
        if not self.lich_su or self.lich_su[-1][1] != ma:
            self.lich_su.append([t, ma])

    def ngat(self, t, luong):
        """Chuyển sang pha ưu tiên càng sớm càng tốt."""
        self.sap.appendleft((luong, 2 * NHIN_TRUOC))
        if self.xanh:
            self.doi(t, (), MAT_PHA)


class MoPhong:
    def __init__(self, do_thi, robot, xe, su_kien=(), T=600):
        self.that, self.robot, self.T = do_thi, robot, T      # do_thi: tình trạng đường thật
        self.nen = {frozenset((u, v)): do_thi.canh(u, v)["density"] for u in do_thi.nut for v in do_thi._ke[u]}
        self.xe, self.su_kien = xe, su_kien
        self.den = {v: Den() for v, n in do_thi.nut.items() if n.get("has_light")}
        self.hang = {v: {} for v in do_thi.nut}               # nút -> {luồng: hàng xe}
        self.ra_sau = {}                                      # (nút, luồng) -> giây sớm nhất xe kế tiếp được đi
        self.tren = {}                                        # (u, v) -> số xe đang trên đường
        self.dem_den = {v: dict.fromkeys(LUONG, 0) for v in self.den}
        self.lan_dem = dict.fromkeys(self.den, 0)
        self.co_luong = {v: {luong_cua(do_thi, u, v, w) for u in do_thi._ke[v] for w in do_thi._ke[v] if u != w} & set(LUONG)
                         for v in self.den}
        self.sap_toi, self.cho_vao, self.chuoi = [], deque(), []
        self.nho_duong, self.hep, self.stt = {}, set(), 0
        self.nut_un_tac = set()

    # ---- đường và tuyến ----
    def tim_duong(self, t, u, dich):
        """Tuyến từ u theo hiểu biết hiện tại của bộ điều phối, nhớ lại trong 30 giây."""
        k = (u, dich, t // 30)
        if k not in self.nho_duong:
            self.nho_duong[k] = self.robot.tim_duong(u, dich)
        return self.nho_duong[k]

    def suc_chua(self, u, v):
        c = self.that.canh(u, v)
        return max(4, int(c["length"] * c["lanes"] / CHIEU_DAI_XE))

    def cap_nhat_mat_do(self, u, v):
        k = frozenset((u, v))
        xe = self.tren.get((u, v), 0) + self.tren.get((v, u), 0)
        d = self.nen[k] + xe / (2 * self.suc_chua(u, v)) + (0.3 if k in self.hep else 0)
        self.that.dat_mat_do(u, v, min(1.0, d))

    def vao_duong(self, x, t):
        u, v = x.tuyen[x.i], x.tuyen[x.i + 1]
        self.tren[u, v] = self.tren.get((u, v), 0) + 1
        self.cap_nhat_mat_do(u, v)
        giay = self.that.thoi_gian(u, v)
        if x.uu_tien:                       # xe khác nhường nên chạy như đường trống
            giay /= 1 + self.that.canh(u, v)["density"]
        toi = t + max(1, round(giay))
        x.chang.append([u, v, t, toi, None, ""])
        self.stt += 1                       # tới cùng giây thì xe vào đường trước xếp hàng trước
        heapq.heappush(self.sap_toi, (toi, self.stt, x))
        if x.uu_tien:
            self.nhuong_duong(u, v, toi)

    def nhuong_duong(self, u, v, toi):
        """Các xe cùng chiều sẽ bị xe ưu tiên vượt thì tấp vào lề, nên tới cuối đường trễ hơn."""
        for i, (gio, stt, k) in enumerate(self.sap_toi):
            if k.uu_tien or k.chang[-1][:2] != [u, v] or gio < toi:
                continue
            k.chang[-1][3] = gio + GIAY_NHUONG
            k.da_nhuong = True
            self.sap_toi[i] = (gio + GIAY_NHUONG, stt, k)
        heapq.heapify(self.sap_toi)

    def roi_duong(self, x, t):
        c = x.chang[-1]
        c[4] = t
        self.tren[c[0], c[1]] -= 1
        self.cap_nhat_mat_do(c[0], c[1])

    def doi_tuyen(self, x, t, u):
        """Tìm lại tuyến từ nút u. Không có đường thì giữ tuyến cũ và chờ."""
        moi = self.tim_duong(t, u, x.dich)
        if moi and not (len(moi) > 1 and self.that.canh(moi[0], moi[1])["blocked"]):
            x.tuyen = x.tuyen[:x.tuyen.index(u, x.i)] + moi
            return True
        return False

    def xep_hang(self, x, t):
        """Xe tới cuối đường: vào hàng của luồng tương ứng."""
        u, v = x.tuyen[x.i], x.tuyen[x.i + 1]
        if v == x.dich:
            self.roi_duong(x, t)
            x.xong = t
            return
        self.thay_chan(x, t, v)
        l = luong_cua(self.that, u, v, x.tuyen[x.i + 2])
        x.chang[-1][5] = l
        h = self.hang[v].setdefault(l, deque())
        if x.uu_tien:
            for k in h:
                k.da_nhuong = True
            h.appendleft(x)
        else:
            h.append(x)
        if v in self.den and l in SO:
            self.dem_den[v][l] += 1

    def thay_chan(self, x, t, v):
        """Tới nơi mới thấy đường phía trước bị chặn thì báo cho bộ điều phối biết và đổi tuyến."""
        w = x.tuyen[x.i + 2]
        if not self.that.canh(v, w)["blocked"]:
            return False
        self.robot.ban_do.chan(v, w)
        self.nho_duong.clear()
        return self.doi_tuyen(x, t, v)

    # ---- một giây ----
    def chay(self):
        cho_sinh = deque(sorted(self.xe, key=lambda x: x.sinh))
        for t in range(self.T):
            self.xu_ly_su_kien(t)
            while cho_sinh and cho_sinh[0].sinh <= t:
                x = cho_sinh.popleft()
                self.cho_vao.appendleft(x) if x.uu_tien else self.cho_vao.append(x)
            self.cho_xe_vao(t)
            while self.sap_toi and self.sap_toi[0][0] <= t:
                self.xep_hang(heapq.heappop(self.sap_toi)[2], t)
            self.don_duong(t)
            for v, d in self.den.items():
                self.chay_den(v, d, t)
            self.xa_hang(t)
            if t % 10 == 0:
                self.chuoi.append(sum(len(h) for hv in self.hang.values() for h in hv.values()) + len(self.cho_vao))
        return self.tong_ket()

    def cho_xe_vao(self, t):
        con = deque()
        for x in self.cho_vao:
            x.tuyen = self.tim_duong(t, x.dau, x.dich)
            if x.tuyen and len(x.tuyen) > 1:
                u, v = x.tuyen[:2]
                if not self.that.canh(u, v)["blocked"] and (x.uu_tien or self.tren.get((u, v), 0) < self.suc_chua(u, v)):
                    self.vao_duong(x, t)
                    continue
            con.append(x)
        self.cho_vao = con

    def xu_ly_su_kien(self, t):
        for s in self.su_kien:
            if not s.canh:
                continue
            if t == s.bat_dau:
                if s.loai in CHAN_HAN:
                    self.that.chan(*s.canh)
                else:
                    self.hep.add(frozenset(s.canh))
                    self.cap_nhat_mat_do(*s.canh)
            elif t == s.ket_thuc:
                if not any(k.loai in CHAN_HAN and set(k.canh) == set(s.canh) and k.dang_xay_ra(t) for k in self.su_kien):
                    self.that.chan(*s.canh, False)         # còn sự cố khác trên đường này thì chưa mở
                    self.robot.ban_do.chan(*s.canh, False)
                self.hep.discard(frozenset(s.canh))
                self.cap_nhat_mat_do(*s.canh)
                self.nho_duong.clear()
        if t % 5:
            return
        anh = [s.hinh_anh(t) for s in self.su_kien if s.canh and s.dang_xay_ra(t) and not s.da_biet]
        hang = {v: {l: len(h) for l, h in self.hang[v].items()} for v in self.den}
        self.nut_un_tac |= {v for v, h in hang.items() if luong_un_tac(h)}
        for loai, canh in self.robot.giam_sat(t, anh, hang):
            for s in self.su_kien:
                if s.canh == canh and s.dang_xay_ra(t) and not s.da_biet:
                    s.da_biet, vua_biet = t, s
            self.nho_duong.clear()
            if loai in CHAN_HAN:
                self.robot.ban_do.chan(*canh)
                for x in self.xe:           # báo cho các xe sắp đi qua đường này
                    if x.chang and x.xong is None:
                        con = x.tuyen[x.i + 1:]
                        if any({a, b} == set(canh) for a, b in zip(con, con[1:])) and x.chang[-1][3] > t:
                            vua_biet.so_xe_doi += self.doi_tuyen(x, t, con[0])
        if self.robot.ten != "co_dinh" and t % 30 == 0:       # robot biết mật độ đo được, đèn cố định thì không
            for (u, v) in self.tren:
                self.robot.ban_do.dat_mat_do(u, v, self.that.canh(u, v)["density"])

    def don_duong(self, t):
        """Xe ưu tiên sắp tới đèn nào thì yêu cầu đèn đó bật xanh cho nó."""
        for x in self.xe:
            if not x.uu_tien or not x.chang or x.xong is not None:
                continue
            u, v, _, toi, _, _ = x.chang[-1]
            if v not in self.den or v == x.dich or toi - t > NHIN_TRUOC or self.den[v].giu_cho:
                continue
            l = luong_cua(self.that, u, v, x.tuyen[x.i + 2])
            if l not in SO:
                continue
            luong = self.robot.pha_uu_tien(v, t, l)
            if luong:
                self.den[v].giu_cho = x
                if l in self.den[v].xanh:
                    self.den[v].het = max(self.den[v].het, t + 2 * NHIN_TRUOC)
                else:
                    self.den[v].ngat(t, luong)

    def chay_den(self, v, d, t):
        x = d.giu_cho
        if x and (x.xong is not None or x.chang[-1][1] != v):      # xe ưu tiên đã qua, trả đèn về bình thường
            d.giu_cho = None
            d.het = min(d.het, t + 2) if d.xanh else d.het
            d.sap.clear()                                          # kế hoạch cũ không còn hợp, tính lại theo số xe lúc này
            self.robot.het_uu_tien(v)
        if t < d.het:
            return
        if not d.sap:
            hong = any(s.loai == "camera_hong" and s.nut == v and s.dang_xay_ra(t) for s in self.su_kien)
            giay = max(1, t - self.lan_dem[v])
            den = {l: self.dem_den[v][l] / giay for l in LUONG}
            hang = {l: len(self.hang[v].get(l, ())) for l in LUONG}
            self.dem_den[v], self.lan_dem[v] = dict.fromkeys(LUONG, 0), t
            d.sap.extend(self.robot.ke_hoach_den(v, t, None if hong else hang, den, self.co_luong[v]))
        if d.xanh:
            if set(d.sap[0][0]) == set(d.xanh):                    # pha kế giống pha đang xanh thì khỏi chuyển
                d.doi(t, *d.sap.popleft())
                return
            d.doi(t, (), MAT_PHA)
        else:
            d.doi(t, *d.sap.popleft())

    def xa_hang(self, t):
        for v, hv in self.hang.items():
            for l, h in hv.items():
                if not h or t < self.ra_sau.get((v, l), 0) or (v in self.den and l in SO and l not in self.den[v].xanh):
                    continue
                x = h[0]
                w = x.tuyen[x.i + 2]
                if self.that.canh(v, w)["blocked"]:
                    if self.thay_chan(x, t, v):                    # đổi tuyến thì chuyển sang hàng của luồng mới
                        h.popleft()
                        moi = luong_cua(self.that, x.tuyen[x.i], v, x.tuyen[x.i + 2])
                        x.chang[-1][5] = moi
                        hv.setdefault(moi, deque()).append(x)
                        break                                      # hv vừa đổi, giây sau xét tiếp
                    continue
                if not x.uu_tien and self.tren.get((v, w), 0) >= self.suc_chua(v, w):
                    continue                                       # đường phía trước đã đầy
                h.popleft()
                hep = frozenset((x.tuyen[x.i], v)) in self.hep
                self.ra_sau[v, l] = t + (2 if hep else 1) / LUU_LUONG_BAO_HOA
                self.roi_duong(x, t)
                x.i += 1
                self.vao_duong(x, t)

    # ---- kết quả ----
    def tong_ket(self):
        T, thuong = self.T, [x for x in self.xe if not x.uu_tien and x.sinh < self.T]
        xong = [x for x in thuong if x.xong is not None]
        return {
            "tom_tat": {
                "so_xe": len(thuong), "so_xe_toi_noi": len(xong),
                "cho_trung_binh": round(sum(x.cho(T) for x in thuong) / max(1, len(thuong)), 1),
                "xe_cho_nhieu_nhat": max(self.chuoi), "so_nut_un_tac": len(self.nut_un_tac),
                "so_lan_goi": self.robot.so_lan_goi, "so_xe_nhuong": sum(x.da_nhuong for x in self.xe),
                "xe_uu_tien": [{"loai": x.loai, "dau": x.dau, "dich": x.dich, "xuat_phat": x.sinh, "giay_cho": x.cho(T),
                                "giay_di": None if x.xong is None else x.xong - x.sinh} for x in self.xe if x.uu_tien],
                "phat_hien": [{"loai": s.loai, "canh": list(s.canh), "bat_dau": s.bat_dau,
                               "sau": s.da_biet - s.bat_dau if s.da_biet else None, "so_xe_doi": s.so_xe_doi}
                              for s in self.su_kien if s.canh],
            },
            "xe": [[x.loai, x.chang] for x in self.xe if x.chang],
            "den": {v: d.lich_su for v, d in self.den.items()},
            "chuoi": self.chuoi, "nhat_ky": self.robot.nhat_ky,
        }


# ---- dựng kịch bản ----
def tao_xe(do_thi, muc_xe, T, seed, tang_xe):
    """Xe vào từ các cửa ngõ, đi tới một cửa ngõ hoặc nút giao khác. Cùng seed thì cùng danh sách xe."""
    rng = random.Random(seed)
    cua = [n for n, x in do_thi.nut.items() if x.get("type") == "cửa ngõ"] or list(do_thi.nut)
    trong = [n for n in do_thi.nut if n not in cua] or cua
    ds = []
    for t in range(T):
        lam = MUC_XE[muc_xe] * (2 if tang_xe and T // 3 <= t < 2 * T // 3 else 1) * min(1, len(do_thi.nut) / 40)
        while lam > 0:
            if rng.random() < lam:
                dau = rng.choice(cua)
                dich = rng.choice([n for n in (cua if rng.random() < 0.7 else trong) if n != dau])
                ds.append(Xe(rng.choice(("xe_may", "xe_may", "xe_may", "oto", "oto")), t, dau, dich))
            lam -= 1
    return ds


def kich_ban(do_thi, diem, T, tinh_huong):
    """Xe ưu tiên và sự cố. Tai nạn nằm ngay trên tuyến xe cứu thương định đi để thấy việc đổi tuyến."""
    tuyen = DenCoDinh(do_thi).tim_duong(diem["cap_cuu"], diem["benh_vien"])
    giua = len(tuyen) // 2
    xe, su_kien = [], []
    nan, le = (tuyen[giua - 1], tuyen[giua]), (tuyen[1], tuyen[2])
    if "cuu_thuong" in tinh_huong:
        xe.append(Xe("cuu_thuong", T // 4, diem["cap_cuu"], diem["benh_vien"]))
    if "cuu_hoa" in tinh_huong:
        xe.append(Xe("cuu_hoa", T // 4 + 30, diem["chua_chay"], nan[1] if nan[1] != diem["chua_chay"] else nan[0]))
    if "tai_nan" in tinh_huong:
        su_kien.append(SuKien("tai_nan", T // 6, 3 * T // 4, nan))
    if "do_trai_phep" in tinh_huong:
        su_kien.append(SuKien("do_trai_phep", T // 10, 3 * T // 4, le))
    if "camera_hong" in tinh_huong:
        co_den = [v for v in tuyen[1:-1] if do_thi.nut[v].get("has_light")]
        su_kien.append(SuKien("camera_hong", T // 6, T, nut=co_den[len(co_den) // 2] if co_den else next(iter(do_thi.nut))))
    return xe, su_kien


def so_sanh(do_thi, diem, muc_xe="vua", T=600, seed=1, tinh_huong=("cuu_thuong", "tai_nan"), cach="hill_climbing", chan=()):
    """Chạy cùng một kịch bản hai lần: đèn cố định và robot.
    chan: [(u, v, giây chặn, giây mở lại)], đường người dùng chặn giữa chừng. Cùng seed nên mọi thứ trước giây chặn giữ nguyên."""
    ra = {}
    for ten in ("co_dinh", "robot"):
        that, biet = copy.deepcopy(do_thi), copy.deepcopy(do_thi)
        uu_tien, su_kien = kich_ban(do_thi, diem, T, tinh_huong)
        su_kien += [SuKien("chan_duong", tu, den, (u, v)) for u, v, tu, den in chan]
        bo = DenCoDinh(biet) if ten == "co_dinh" else RobotDieuPhoi(biet, cach)
        ra[ten] = MoPhong(that, bo, tao_xe(do_thi, muc_xe, T, seed, "tang_xe" in tinh_huong) + uu_tien, su_kien, T).chay()
    ra["su_kien"] = [{"loai": s.loai, "bat_dau": s.bat_dau, "ket_thuc": s.ket_thuc, "canh": list(s.canh), "nut": s.nut} for s in su_kien]
    ra["T"] = T
    return ra
