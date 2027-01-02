"""Test nhóm 3 (tìm kiếm cục bộ). Chạy: pytest tests/test_local.py
hoặc python tests/test_local.py để in bảng từng bước."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.traffic_model import (nut_giao_mau, phuong_an_co_dinh, waiting_time, xung_dot, cac_cap_xung_dot,
                                cho_hang_doi, XANH_MIN, XANH_MAX)
from algorithms.local._chung import (CHU_KY_MIN, CHU_KY_MAX, PHA, chi_phi, chu_ky, lang_gieng,
                                      thanh_phuong_an, trang_thai_dau)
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
    for _, (g, thu_tu) in lang_gieng(trang_thai_dau()):
        assert all(XANH_MIN <= x <= XANH_MAX for x in g)
        assert CHU_KY_MIN <= chu_ky(g) <= CHU_KY_MAX
        assert sorted(thu_tu) == list(PHA)


def test_lang_gieng_doi_duoc_chu_ky_va_thu_tu():
    g0, tt0 = trang_thai_dau()
    ds = [s for _, s in lang_gieng((g0, tt0))]
    assert any(chu_ky(g) != chu_ky(g0) for g, _ in ds)
    assert any(tt != tt0 for _, tt in ds)


def test_cho_hang_doi():
    # 3 xe, xanh bắt đầu ở giây 10, mỗi xe cần 2 giây: chờ 10, 12, 14
    assert cho_hang_doi(3, 10, 30, 120) == 36
    # mỗi lượt xanh 4 giây chỉ cho 2 xe qua, xe thứ ba chờ thêm một chu kỳ
    assert cho_hang_doi(3, 0, 4, 100) == 0 + 2 + 100


def test_thu_tu_pha_anh_huong_khi_co_xe_cho_san():
    g = trang_thai_dau()[0]
    dong_tay_truoc = ("P3", "P4", "P1", "P2")
    assert chi_phi((g, dong_tay_truoc), NUT) < chi_phi((g, PHA), NUT)
    deu = nut_giao_mau("deu")             # không có xe chờ sẵn: thứ tự không quan trọng
    assert abs(chi_phi((g, dong_tay_truoc), deu) - chi_phi((g, PHA), deu)) < 1e-6


def test_trang_thai_dau_trung_voi_den_co_dinh():
    assert waiting_time(thanh_phuong_an(trang_thai_dau()), NUT) == BASELINE


def test_sa_thoat_cuc_tri_dia_phuong():
    ket = nut_giao_mau("ket")
    assert (simulated_annealing(ket)["result"]["waiting_time"]
            < hill_climbing(ket)["result"]["waiting_time"])


def test_ba_thuat_toan_tot_hon_den_co_dinh():
    for f in (hill_climbing, simulated_annealing, local_beam):
        kq = f(NUT)
        assert kq["result"]["waiting_time"] < BASELINE
        assert set(kq) == {"result", "steps", "stats"}


def test_hill_climbing_khong_bao_gio_di_xuong():
    ds = [s["chi_phi"] for s in hill_climbing(NUT)["steps"]]
    assert all(a >= b for a, b in zip(ds, ds[1:]))


def test_sa_chay_lai_cung_seed_ra_cung_ket_qua():
    assert simulated_annealing(NUT, seed=7)["result"] == simulated_annealing(NUT, seed=7)["result"]


def test_beam_giu_dung_k_trang_thai():
    for s in local_beam(NUT, k=4)["steps"]:
        assert len(s["chum"]) == 4


def dong(s):
    return f"{str(s['g']):<18} C={s['chu_ky']:<4} thứ tự {s['thu_tu']}  {s['chi_phi']:>10}"


if __name__ == "__main__":
    print(f"Đèn cố định: waiting_time = {BASELINE:.1f} xe·giây")
    print("\n== Hill Climbing ==")
    for s in hill_climbing(NUT)["steps"]:
        print(f"{s['buoc']:>3}  {dong(s)}  {s['ghi_chu']}")
    print("\n== Simulated Annealing (10 bước đầu) ==")
    for s in simulated_annealing(NUT)["steps"][:11]:
        print(f"{s['buoc']:>3}  T={s['T']:<8} {dong(s)}  {s['ghi_chu']}")
    print("\n== Local Beam k=3 ==")
    for s in local_beam(NUT)["steps"]:
        print(f"vòng {s['vong']:>2}: " + " | ".join(dong(x) for x in s["chum"]))
    print()
    for f in (hill_climbing, simulated_annealing, local_beam):
        kq = f(NUT)
        print(f"{f.__name__:<20} {kq['result']}  {kq['stats']}")
    print("\n== Nút giao 'ket': Hill Climbing kẹt cực trị địa phương ==")
    for f in (hill_climbing, simulated_annealing, local_beam):
        print(f"{f.__name__:<20} {f(nut_giao_mau('ket'))['result']}")
