"""Test nhóm 6 (tìm kiếm đối kháng). Chạy: pytest tests/test_adversarial.py
hoặc python tests/test_adversarial.py để in cây tìm kiếm."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.traffic_model import LUONG, NutGiao, nut_giao_mau
from algorithms.adversarial._chung import diem, nuoc_dong_xe, nuoc_robot, xac_suat_huong
from algorithms.adversarial.alpha_beta import alpha_beta
from algorithms.adversarial.expectimax import expectimax
from algorithms.adversarial.minimax import minimax

NUT = nut_giao_mau()


def test_luat_choi():
    s = (7, 0, 2, 0, 0, 0, 0, 0)
    assert dict(nuoc_robot(s))["P1"] == (2, 0, 0, 0, 0, 0, 0, 0)         # xả tối đa 5 xe mỗi luồng
    assert dict(nuoc_dong_xe(s))["Dong"] == (7, 0, 2, 0, 3, 1, 0, 0)     # dồn 3 thẳng, 1 trái
    assert diem((0,) * 8) == 0
    assert diem((3,) + (0,) * 7) == -(13 + 15 + 17)                      # 3 xe chờ 13, 15, 17 giây


def test_nga_ba_khong_don_xe_vao_huong_khong_co():
    nut = NutGiao("nga_3", {**dict.fromkeys(LUONG, 0.05), "Bac_thang": 0, "Nam_thang": 0, "Nam_trai": 0}, dict.fromkeys(LUONG, 0))
    nuoc = dict(nuoc_dong_xe((0,) * 8, nut))
    assert sorted(nuoc) == ["Bac", "Dong", "Tay"] and nuoc["Bac"] == (0, 4, 0, 0, 0, 0, 0, 0)
    for f in (minimax, alpha_beta, expectimax):
        assert f(nut, 2)["result"]["pha"] in ("P1", "P2", "P3", "P4")


def test_minimax_do_sau_1_la_tham_lam():
    diem_pha = {p: diem(s) for p, s in nuoc_robot(tuple(NUT.hang_doi[l] for l in LUONG))}
    kq = minimax(NUT, 1)["result"]
    assert kq["diem_tung_pha"] == diem_pha and kq["gia_tri"] == max(diem_pha.values())


def test_minimax_duyet_het_cay():
    assert minimax(NUT, 3)["stats"]["so_nut_duyet"] == 1 + 4 + 16 + 64


def test_alpha_beta_cung_ket_qua_va_duyet_it_hon():
    rng = random.Random(1)
    for _ in range(100):
        nut = NutGiao("ngau_nhien", NUT.luu_luong, {l: rng.randint(0, 9) for l in LUONG})
        mm, ab = minimax(nut, 3), alpha_beta(nut, 3)
        assert (mm["result"]["pha"], mm["result"]["gia_tri"]) == (ab["result"]["pha"], ab["result"]["gia_tri"])
        assert ab["stats"]["so_nut_duyet"] < mm["stats"]["so_nut_duyet"]


def test_xac_suat_cong_lai_bang_1():
    assert abs(sum(xac_suat_huong(NUT).values()) - 1) < 1e-9


def test_expectimax_khong_bi_quan_bang_minimax():
    mm, ex = minimax(NUT)["result"]["diem_tung_pha"], expectimax(NUT)["result"]["diem_tung_pha"]
    assert all(ex[p] >= mm[p] for p in mm)


def test_expectimax_co_the_chon_khac_minimax():
    nut = nut_giao_mau("doi_khang")
    assert minimax(nut)["result"]["pha"] == "P1"
    assert expectimax(nut)["result"]["pha"] == "P4"


def in_cay(n, muc=0):
    if n.get("tia"):
        print("    " * muc + f"{n['ten']}: BỊ TỈA")
        return
    print("    " * muc + f"{n['ten']} [{n['loai']}] = {n['gia_tri']}" + (f", chọn {n['chon']}" if n.get("chon") else ""))
    for c in n["con"]:
        in_cay(c, muc + 1)


if __name__ == "__main__":
    print("== Alpha-Beta, độ sâu 3 ==")
    in_cay(alpha_beta(NUT, 3)["result"]["cay"])
    for ten in ("cao_diem", "doi_khang"):
        print(f"\nNút giao '{ten}':")
        for f in (minimax, alpha_beta, expectimax):
            kq = f(nut_giao_mau(ten), 3)
            print(f"{f.__name__:<11} chọn {kq['result']['pha']}  {kq['result']['diem_tung_pha']}  {kq['stats']}")
