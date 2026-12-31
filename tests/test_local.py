"""Test nhóm 3 (tìm kiếm cục bộ). Chạy: pytest tests/test_local.py
hoặc python tests/test_local.py để in bảng từng bước."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.traffic_model import nut_giao_mau, phuong_an_co_dinh, waiting_time, xung_dot, cac_cap_xung_dot
from algorithms.local._chung import XANH_MIN, XANH_MAX, lang_gieng, trang_thai_dau
from algorithms.local.hill_climbing import hill_climbing
from algorithms.local.simulated_annealing import simulated_annealing
from algorithms.local.local_beam import local_beam

NUT = nut_giao_mau()
BASELINE = waiting_time(phuong_an_co_dinh(), NUT)


def test_xung_dot():
    assert xung_dot("Bac_thang", "Dong_thang")        # vuông góc
    assert xung_dot("Bac_trai", "Nam_thang")          # rẽ trái cắt thẳng ngược chiều
    assert not xung_dot("Bac_thang", "Nam_thang")     # thẳng ngược chiều đi song song
    assert not xung_dot("Bac_thang", "Bac_trai")      # cùng hướng vào
    assert len(cac_cap_xung_dot()) == 20


def test_lang_gieng_hop_le():
    for _, g in lang_gieng(trang_thai_dau()):
        assert sum(g) == sum(trang_thai_dau())
        assert all(XANH_MIN <= x <= XANH_MAX for x in g)


def test_ba_thuat_toan_tot_hon_den_co_dinh():
    for f in (hill_climbing, simulated_annealing, local_beam):
        kq = f(NUT)
        assert kq["result"]["waiting_time"] < BASELINE
        assert set(kq) == {"result", "steps", "stats"}


def test_hill_climbing_khong_bao_gio_di_xuong():
    chi_phi = [s["chi_phi"] for s in hill_climbing(NUT)["steps"]]
    assert all(a >= b for a, b in zip(chi_phi, chi_phi[1:]))


def test_sa_chay_lai_cung_seed_ra_cung_ket_qua():
    assert simulated_annealing(NUT, seed=7)["result"] == simulated_annealing(NUT, seed=7)["result"]


def test_beam_giu_dung_k_trang_thai():
    for s in local_beam(NUT, k=4)["steps"]:
        assert len(s["chum"]) == 4


if __name__ == "__main__":
    print(f"Đèn cố định: waiting_time = {BASELINE:.1f} xe·giây")
    print("\n== Hill Climbing ==")
    for s in hill_climbing(NUT)["steps"]:
        print(f"{s['buoc']:>3}  {str(s['g']):<18} {s['chi_phi']:>11}  {s['ghi_chu']}")
    print("\n== Simulated Annealing (10 bước đầu) ==")
    for s in simulated_annealing(NUT)["steps"][:11]:
        print(f"{s['buoc']:>3}  T={s['T']:<8} {str(s['g']):<18} {s['chi_phi']:>11}  {s['ghi_chu']}")
    print("\n== Local Beam k=3 ==")
    for s in local_beam(NUT)["steps"]:
        print(f"vòng {s['vong']:>2}: " + " | ".join(f"{g} {c}" for g, c in s["chum"]))
    print()
    for f in (hill_climbing, simulated_annealing, local_beam):
        kq = f(NUT)
        print(f"{f.__name__:<20} {kq['result']}  {kq['stats']}")
