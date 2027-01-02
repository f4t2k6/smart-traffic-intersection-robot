"""Test sự kiện, mô phỏng và tác tử. Chạy: pytest tests/test_simulator.py
hoặc python tests/test_simulator.py để in bảng so sánh với đèn cố định."""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.agent import DenCoDinh, RobotDieuPhoi
from core.events import SuKien, luong_un_tac, phan_loai_xe_dung
from core.graph import DoThi
from core.simulator import TINH_HUONG, MoPhong, Xe, luong_cua, so_sanh
from core.traffic_model import LUONG, MAT_PHA, xung_dot

DIEM = {"cap_cuu": "G08", "benh_vien": "N069", "chua_chay": "N067"}
DO_THI = DoThi.doc("map_demo")


def chay(**k):
    return so_sanh(DO_THI, DIEM, **{"T": 300, "muc_xe": "vua", **k})


def test_phat_hien_su_co():
    nan, le = SuKien("tai_nan", 100, 200, ("A", "B")), SuKien("do_trai_phep", 100, 200, ("A", "B"))
    assert phan_loai_xe_dung(nan.hinh_anh(110)) is None                  # mới dừng 10 giây, chưa kết luận
    assert phan_loai_xe_dung(nan.hinh_anh(130)) == "tai_nan"
    assert phan_loai_xe_dung(le.hinh_anh(130)) == "do_trai_phep"
    assert le.hinh_anh(250) is None
    assert luong_un_tac({"Bac_thang": 20, "Nam_thang": 3}) == ["Bac_thang"]


def test_huong_re():
    g = DoThi.doc("map_small")              # E ở giữa, B phía bắc, D phía tây, F phía đông, H phía nam
    assert luong_cua(g, "B", "E", "H") == "Bac_thang"
    assert luong_cua(g, "B", "E", "F") == "Bac_trai"        # từ bắc xuống, bên trái là hướng đông
    assert luong_cua(g, "B", "E", "D") == "Bac_phai"
    assert luong_cua(g, "D", "E", "B") == "Tay_trai"


def test_den_khong_bao_gio_cho_hai_luong_cat_nhau_cung_xanh():
    kq = chay(tinh_huong=TINH_HUONG)
    for ten in ("co_dinh", "robot"):
        for lich_su in kq[ten]["den"].values():
            for (t, ma), (sau, ma_sau) in zip(lich_su, lich_su[1:]):
                luong = [LUONG[int(i)] for i in ma]
                assert not any(xung_dot(a, b) for a in luong for b in luong)
                if ma and ma_sau:
                    raise AssertionError("đổi pha mà không có giây chuyển pha")
                if not ma:
                    assert sau - t >= MAT_PHA


def test_xe_chi_qua_khi_den_xanh():
    kq = chay(tinh_huong=("cuu_thuong",))["robot"]
    for _, chang in kq["xe"]:
        for u, v, vao, toi, ra, luong in chang:
            assert vao <= toi
            if ra is not None and luong in LUONG and v in kq["den"]:
                ma = [m for t, m in kq["den"][v] if t <= ra][-1]
                assert str(LUONG.index(luong)) in ma


def test_khong_mat_xe_va_chay_lai_giong_het():
    a, b = chay(tinh_huong=TINH_HUONG), chay(tinh_huong=TINH_HUONG)
    assert a == b
    assert a["robot"]["tom_tat"]["so_xe"] == a["co_dinh"]["tom_tat"]["so_xe"]
    for _, chang in a["robot"]["xe"]:
        for truoc, sau in zip(chang, chang[1:]):
            assert truoc[1] == sau[0] and truoc[4] == sau[2]             # rời đường này là vào ngay đường kế


def test_robot_tot_hon_den_co_dinh():
    for cach in ("hill_climbing", "alpha_beta"):
        for seed in (1, 2):
            kq = chay(seed=seed, cach=cach, tinh_huong=())
            assert kq["robot"]["tom_tat"]["cho_trung_binh"] < kq["co_dinh"]["tom_tat"]["cho_trung_binh"]


def test_xe_cuu_thuong_tranh_tai_nan_va_duoc_uu_tien():
    kq = chay(T=600, muc_xe="thua", tinh_huong=("cuu_thuong", "tai_nan"))
    robot, co_dinh = (kq[k]["tom_tat"]["xe_uu_tien"][0] for k in ("robot", "co_dinh"))
    assert robot["giay_di"] is not None and robot["giay_cho"] < co_dinh["giay_cho"]
    nan = next(s for s in kq["su_kien"] if s["loai"] == "tai_nan")
    xe = next(c for loai, c in kq["robot"]["xe"] if loai == "cuu_thuong")
    assert not any({c[0], c[1]} == set(nan["canh"]) for c in xe)
    assert kq["robot"]["tom_tat"]["phat_hien"][0]["sau"] == 30
    assert {"Min-conflicts", "A*"} <= {x["thuat_toan"] for x in kq["robot"]["nhat_ky"]}


def test_xe_khac_nhuong_duong_va_den_duoc_chinh_lai():
    for cach in ("hill_climbing", "alpha_beta"):
        kq = chay(cach=cach, tinh_huong=("cuu_thuong",))["robot"]
        assert kq["tom_tat"]["so_xe_nhuong"] > 0
        xep = [(x["t"], x["noi"]) for x in kq["nhat_ky"] if x["thuat_toan"] == "Min-conflicts"]
        chinh = [(x["t"], x["noi"]) for x in kq["nhat_ky"] if x["tinh_huong"] == "xe ưu tiên đã qua"]
        assert chinh and all(any(n == noi and t0 < t for t0, n in xep) for t, noi in chinh)


def test_xe_bi_vuot_thi_toi_cham_hon():
    g = DoThi.doc("map_small")
    def toi(co_cuu_thuong):
        xe = [Xe("xe_may", 0, "A", "C")] + ([Xe("cuu_thuong", 2, "A", "C")] if co_cuu_thuong else [])
        MoPhong(copy.deepcopy(g), DenCoDinh(copy.deepcopy(g)), xe, (), 300).chay()
        return xe[0].chang[0][3]
    assert toi(True) == toi(False) + 4


def test_camera_hong_dung_sensorless():
    kq = chay(tinh_huong=("camera_hong",))
    assert "Sensorless" in kq["robot"]["tom_tat"]["so_lan_goi"]


def test_xe_thuong_gap_duong_chan_tu_doi_tuyen():
    """Đèn cố định không biết trước tai nạn: xe tới nơi mới đổi tuyến nhưng vẫn tới đích."""
    g = DoThi.doc("map_small")
    xe = Xe("oto", 0, "A", "I")
    tuyen = DenCoDinh(copy.deepcopy(g)).tim_duong("A", "I")
    MoPhong(copy.deepcopy(g), DenCoDinh(copy.deepcopy(g)), [xe], [SuKien("tai_nan", 1, 900, (tuyen[2], tuyen[3]))], 900).chay()
    assert xe.xong is not None and [c[0] for c in xe.chang] != tuyen[:-1]


def test_chan_duong_giua_chung():
    """Chặn lúc giây 120: trước đó không đổi gì, sau đó không xe nào vào đường này cho tới khi mở lại."""
    thuong = chay()
    dem = {}
    for _, chang in thuong["robot"]["xe"]:
        for c in chang:
            if c[2] >= 120:
                dem[c[0], c[1]] = dem.get((c[0], c[1]), 0) + 1
    u, v = max(sorted(dem), key=dem.get)
    kq = chay(chan=[(u, v, 120, 180)])
    for cach in ("co_dinh", "robot"):
        truoc = lambda k: [c[:4] for _, ch in k[cach]["xe"] for c in ch if c[2] < 120]
        assert truoc(kq) == truoc(thuong)
        vao = [c[2] for _, ch in kq[cach]["xe"] for c in ch if {c[0], c[1]} == {u, v}]
        assert not [t for t in vao if 120 <= t < 180] and [t for t in vao if t >= 180]
    p = [x for x in kq["robot"]["tom_tat"]["phat_hien"] if x["loai"] == "chan_duong"][0]
    assert p["sau"] <= 5 and p["so_xe_doi"] > 0


def test_robot_bo_qua_pha_khong_co_xe():
    robot = RobotDieuPhoi(DoThi.doc("map_small"))
    hang = {**dict.fromkeys(LUONG, 0), "Bac_thang": 5}
    ke_hoach = robot.ke_hoach_den("E", 0, hang, dict.fromkeys(LUONG, 0), set(LUONG))
    assert [luong for luong, _ in ke_hoach] == [["Bac_thang", "Nam_thang"]]


if __name__ == "__main__":
    print(f"{'Lượng xe':<9}{'Điều khiển':<16}{'Chờ TB':>8}{'Tới nơi':>10}{'Đông nhất':>11}{'Cứu thương chờ':>16}")
    for muc in ("thua", "vua", "dong"):
        for cach in ("hill_climbing", "alpha_beta"):
            kq = chay(T=600, muc_xe=muc, cach=cach, tinh_huong=("cuu_thuong", "tai_nan"))
            for ten in (("co_dinh", "robot") if cach == "hill_climbing" else ("robot",)):
                s = kq[ten]["tom_tat"]
                print(f"{muc:<9}{cach if ten == 'robot' else ten:<16}{s['cho_trung_binh']:>7}s{s['so_xe_toi_noi']:>5}/{s['so_xe']:<4}{s['xe_cho_nhieu_nhat']:>11}{s['xe_uu_tien'][0]['giay_cho']:>15}s")
