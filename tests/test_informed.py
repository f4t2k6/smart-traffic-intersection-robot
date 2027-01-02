"""Test nhóm 2 (tìm kiếm có thông tin). Chạy: pytest tests/test_informed.py
hoặc python tests/test_informed.py để in bảng từng bước."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.graph import DoThi
from algorithms.informed.astar import astar
from algorithms.informed.greedy import greedy
from algorithms.informed.rbfs import rbfs
from algorithms.uninformed.ucs import ucs

CA_BA = (greedy, astar, rbfs)


def test_a_den_i():
    g = DoThi.doc("map_small")
    assert greedy(g, "A", "I")["result"]["duong"] == ["A", "B", "E", "F", "I"]       # lao qua trung tâm đông xe
    for f in (astar, rbfs):
        kq = f(g, "A", "I")["result"]
        assert kq["duong"] == ["A", "D", "G", "H", "I"] and kq["thoi_gian"] == 124.2


def test_trung_tam_dong_xe():
    """Mọi đường vào E kẹt cứng: A* và RBFS né, Greedy không nhìn mật độ nên vẫn đi qua E."""
    g = DoThi.doc("map_small")
    for u in g.ke("E"):
        g.dat_mat_do(u, "E", 1)
    for f in (astar, rbfs):
        assert "E" not in f(g, "A", "I")["result"]["duong"]
    assert "E" in greedy(g, "A", "I")["result"]["duong"]


def test_h_khong_giam_dot_ngot():
    """h nhất quán: h(u) <= thời gian u-v + h(v), nên A* không phải mở lại nút đã đóng."""
    for ten, dich in (("map_small", "I"), ("map_demo", "N069")):
        g = DoThi.doc(ten)
        for u in g.nut:
            for v in g.ke(u):
                assert g.h_thoi_gian(u, dich) <= g.thoi_gian(u, v) + g.h_thoi_gian(v, dich) + 1e-9


def test_toi_uu_tren_ban_do_lon():
    g, rng = DoThi.doc("map_demo"), random.Random(3)
    for _ in range(60):
        dau, dich = rng.sample(list(g.nut), 2)
        nhanh_nhat = ucs(g, dau, dich, chi_phi="thoi_gian")
        for f in (astar, rbfs):
            assert abs(f(g, dau, dich)["result"]["thoi_gian"] - nhanh_nhat["result"]["thoi_gian"]) < 0.11
        assert greedy(g, dau, dich)["result"]["thoi_gian"] >= nhanh_nhat["result"]["thoi_gian"] - 0.11
        assert astar(g, dau, dich)["stats"]["so_nut_mo_rong"] <= ucs(g, dau, dich, chi_phi="thoi_gian")["stats"]["so_nut_mo_rong"]


def test_rbfs_kieu_sach_cho_cung_ket_qua():
    g = DoThi.doc("map_small")
    for dich in g.nut:
        assert abs(rbfs(g, "A", dich, nho=False)["result"]["thoi_gian"] - rbfs(g, "A", dich)["result"]["thoi_gian"]) < 0.11


def test_pha_hoa_theo_ten():
    """Hai tuyến A-B-E và A-D-E cùng chi phí thì chọn đi qua B."""
    g = DoThi.doc("map_small")
    for u in g.nut:
        for v in g.ke(u):
            g.dat_mat_do(u, v, 0)
            g.canh(u, v).update(length=300, max_speed=40)
    for f in (greedy, astar):
        assert f(g, "A", "E")["result"]["duong"] == ["A", "B", "E"]
    # RBFS quay lui từ B trước rồi mới thử D, nên khi bằng nhau có thể chọn D, thời gian vẫn như A*
    assert rbfs(g, "A", "E")["result"]["thoi_gian"] == astar(g, "A", "E")["result"]["thoi_gian"]


def test_ca_bien():
    g = DoThi.doc("map_small")
    for f in CA_BA:
        assert f(g, "E", "E")["result"]["duong"] == ["E"]
    g.chan("F", "I")
    g.chan("H", "I")
    for f in CA_BA:
        assert f(g, "A", "I")["result"]["duong"] is None


if __name__ == "__main__":
    g = DoThi.doc("map_small")
    print("== h(u) = giây bay thẳng tới I ==\n", {u: round(g.h_thoi_gian(u, "I"), 1) for u in g.nut})
    print("\n== Greedy A -> I ==")
    for i, s in enumerate(greedy(g, "A", "I")["steps"], 1):
        print(f"{i:>2}  mở rộng {s['mo_rong']} (h={s['h']:g})  biên {s['bien']}  {s['ghi_chu']}")
    print("\n== A* A -> I ==")
    for i, s in enumerate(astar(g, "A", "I")["steps"], 1):
        print(f"{i:>2}  mở rộng {s['mo_rong']} (g={s['g']:g} h={s['h']:g} f={s['f']:g})  biên {s['bien']}  {s['ghi_chu']}")
    print("\n== RBFS A -> I ==")
    for i, s in enumerate(rbfs(g, "A", "I")["steps"], 1):
        print(f"{i:>2}  {'-'.join(s['duong_di']):<10} f={s['f']:<6g} giới hạn {s['gioi_han']:<7} con {s['bien']}  {s['ghi_chu']}")
    print()
    for f in CA_BA:
        kq = f(g, "A", "I")
        print(f"{f.__name__:<7} {kq['result']}  {kq['stats']}")
