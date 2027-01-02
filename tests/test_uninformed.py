"""Test nhóm 1 (tìm kiếm không thông tin) và core/graph.py. Chạy: pytest tests/test_uninformed.py
hoặc python tests/test_uninformed.py để in bảng từng bước."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.graph import DoThi
from algorithms.uninformed.bfs import bfs
from algorithms.uninformed.ids import ids
from algorithms.uninformed.ucs import ucs

CA_BA = (bfs, ucs, ids)


def test_do_thi():
    g = DoThi.doc("map_small")
    assert g.ke("E") == ["B", "D", "F", "H"]
    g.chan("F", "E")
    assert g.ke("E") == ["B", "D", "H"] and "E" not in g.ke("F")     # chặn cả hai chiều
    g.chan("E", "F", False)
    assert "F" in g.ke("E")


def test_heuristic_khong_vuot_qua_thoi_gian_that():
    for ten, dich in (("map_small", "I"), ("map_demo", "G13")):
        g = DoThi.doc(ten)
        for u in g.nut:
            that = ucs(g, u, dich, chi_phi="thoi_gian")["result"]["thoi_gian"]
            assert g.h_thoi_gian(u, dich) <= that + 0.1


def test_a_den_i():
    g = DoThi.doc("map_small")
    assert bfs(g, "A", "I")["result"]["duong"] == ["A", "B", "C", "F", "I"]       # 1250 m
    assert ucs(g, "A", "I")["result"]["duong"] == ["A", "B", "E", "F", "I"]       # 1200 m, ngắn nhất
    assert ids(g, "A", "I")["result"]["duong"] == bfs(g, "A", "I")["result"]["duong"]


def test_ucs_theo_thoi_gian_ne_duong_dong():
    g = DoThi.doc("map_small")
    assert ucs(g, "A", "I", chi_phi="thoi_gian")["result"]["duong"] == ["A", "D", "G", "H", "I"]


def test_trung_dau_dich():
    for f in CA_BA:
        kq = f(DoThi.doc("map_small"), "E", "E")["result"]
        assert kq["duong"] == ["E"] and kq["chieu_dai"] == 0


def test_chan_het_duong_toi_dich():
    g = DoThi.doc("map_small")
    g.chan("F", "I")
    g.chan("H", "I")
    for f in CA_BA:
        assert f(g, "A", "I")["result"]["duong"] is None


def test_ids_cung_so_chang_voi_bfs_tren_ban_do_lon():
    g = DoThi.doc("map_demo")
    for dau in list(g.nut)[::5]:
        for dich in list(g.nut)[::7]:
            assert ids(g, dau, dich)["result"]["so_chang"] == bfs(g, dau, dich)["result"]["so_chang"]


def test_ids_kieu_sach_dung_it_bo_nho_hon():
    g = DoThi.doc("map_small")
    sach, co_nho = ids(g, "A", "I", nho=False), ids(g, "A", "I")
    assert sach["result"] == co_nho["result"]
    assert sach["stats"]["nho_nhieu_nhat"] < co_nho["stats"]["nho_nhieu_nhat"]


if __name__ == "__main__":
    g = DoThi.doc("map_small")
    print("== BFS A -> I ==")
    for i, s in enumerate(bfs(g, "A", "I")["steps"], 1):
        print(f"{i:>2}  mở rộng {s['mo_rong']}  sinh {str(s['sinh']):<14} biên {s['bien']}  {s['ghi_chu']}")
    for chi_phi in ("chieu_dai", "thoi_gian"):
        print(f"\n== UCS A -> I, chi phí = {chi_phi} ==")
        for i, s in enumerate(ucs(g, "A", "I", chi_phi)["steps"], 1):
            print(f"{i:>2}  mở rộng {s['mo_rong']} (g={s['g']:g})  biên {s['bien']}  {s['ghi_chu']}")
    print("\n== IDS A -> I ==")
    for s in ids(g, "A", "I")["steps"]:
        print(f"giới hạn {s['gioi_han']}  {' -> '.join(s['duong_di']):<26} {s['ghi_chu']}")
    print()
    for f in CA_BA:
        kq = f(g, "A", "I")
        print(f"{f.__name__:<4} {kq['result']}  {kq['stats']}")
