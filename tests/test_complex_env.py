"""Test nhóm 4 (môi trường phức tạp). Chạy: pytest tests/test_complex_env.py
hoặc python tests/test_complex_env.py để in bảng từng bước."""
import os
import random
import sys
from itertools import product

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.graph import DoThi
from core.traffic_model import nut_giao_mau
from algorithms.complex_env._chung import DICH, hang_theo_pha, xa
from algorithms.complex_env.and_or import and_or
from algorithms.complex_env.lrta_star import lrta_star
from algorithms.complex_env.sensorless import sensorless
from algorithms.uninformed.ucs import ucs


def thuc_hien(kq, rng, ket_cuc=(1, 2)):
    """Làm theo kế hoạch với số xe xả ngẫu nhiên, trả về số lượt đã dùng."""
    s, luot = tuple(map(int, kq["dau"].split(","))), 0
    while s != DICH:
        s = xa(s, kq["ke_hoach"][",".join(map(str, s))]["pha"], rng.choice(ket_cuc))
        luot += 1
        assert luot < 200
    return luot


def test_and_or_dung_trong_moi_truong_hop():
    rng = random.Random(0)
    for dau in ((2, 1, 2, 0), (4, 4, 4, 4), (0, 0, 3, 1), DICH):
        kq = and_or(dau)["result"]
        for _ in range(30):
            assert thuc_hien(kq, rng) <= sum(dau)


def test_and_or_xe_chet_may():
    assert and_or((1, 0, 0, 1), ket_cuc=(0, 1))["result"]["ke_hoach"] is None        # không có gì bảo đảm
    kq = and_or((1, 0, 0, 1), ket_cuc=(0, 1), cho_lap=True)["result"]
    assert all(b["lap"] for b in kq["ke_hoach"].values())
    thuc_hien(kq, random.Random(1), (0, 1))


def test_sensorless_dung_voi_moi_trang_thai_ban_dau():
    chuoi = sensorless(toi_da=3)["result"]["chuoi_pha"]
    assert len(chuoi) == 8                       # mỗi pha 0-3 xe, mỗi lượt xả 2 xe -> cần 2 lượt một pha
    for s in product(range(4), repeat=4):
        for p in chuoi:
            s = xa(s, p, 2)
        assert s == DICH


def test_sensorless_biet_them_thi_ngan_hon():
    assert sensorless((3, None, 0, 0))["result"]["chuoi_pha"] == ["P1", "P1", "P2", "P2"]
    assert sensorless((0, 0, 0, 0))["result"]["chuoi_pha"] == []


def test_hang_theo_pha():
    assert hang_theo_pha(nut_giao_mau()) == (4, 2, 12, 3)


def test_lrta_gap_duong_chan_thi_doi_tuyen():
    """E-F và E-H bị chặn, xe tới E mới biết nên phải quay ra và ghi lại H lớn hơn."""
    g = DoThi.doc("map_small")
    g.chan("E", "F")
    g.chan("E", "H")
    kq = lrta_star(g, "A", "I")
    duong = kq["result"]["duong"]
    assert duong[:3] == ["A", "B", "E"] and duong[-1] == "I" and "E-F, H bị chặn" in kq["steps"][2]["ghi_chu"]
    assert kq["result"]["bang_H"]["E"] > g.h_thoi_gian("E", "I")


def test_lrta_H_khong_vuot_thoi_gian_that():
    g, rng = DoThi.doc("map_demo"), random.Random(5)
    for _ in range(15):
        dau, dich = rng.sample(list(g.nut), 2)
        kq = lrta_star(g, dau, dich)["result"]
        assert kq["duong"][0] == dau and kq["duong"][-1] == dich
        for u, h in kq["bang_H"].items():
            assert h <= ucs(g, u, dich, chi_phi="thoi_gian")["result"]["thoi_gian"] + 0.11


def test_lrta_khong_toi_duoc_dich():
    g = DoThi.doc("map_small")
    g.chan("F", "I")
    g.chan("H", "I")
    assert lrta_star(g, "A", "I")["result"]["duong"] is None
    assert lrta_star(g, "I", "A")["result"]["duong"] is None
    assert lrta_star(g, "E", "E")["result"]["duong"] == ["E"]


if __name__ == "__main__":
    print("== AND-OR, xe chờ (2, 1, 2, 0) ==")
    for s in and_or()["steps"]:
        print(f"{s['loai']:<4} ({s['trang_thai']}) {s['pha']:<3} {s['ghi_chu']}")
    print("\n== Sensorless, không biết gì, mỗi pha 0-3 xe ==")
    for x in sensorless(toi_da=3)["result"]["dien_bien"]:
        print(f"{x['pha'] or 'đầu':<4} {x['con_lai']}  ({x['so_trang_thai']} trạng thái)")
    print("\n== LRTA* A -> I, đường E-F bị chặn ==")
    g = DoThi.doc("map_small")
    g.chan("E", "F")
    for s in lrta_star(g, "A", "I")["steps"]:
        print(f"{s['mo_rong']}  H {s['H_cu']:g} -> {s['H_moi']:g}  {s['bien']}  đi tới {s.get('di_toi', '-')}  {s['ghi_chu']}")
