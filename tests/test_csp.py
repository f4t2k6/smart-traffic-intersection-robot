"""Test nhóm 5 (CSP xếp pha). Chạy: pytest tests/test_csp.py
hoặc python tests/test_csp.py để in bảng từng bước."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.traffic_model import gan_hop_le, gan_co_dinh, nut_giao_mau, waiting_time
from algorithms.csp.backtracking_fc import backtracking_fc
from algorithms.csp.ac3 import ac3
from algorithms.csp.min_conflicts import min_conflicts


def test_phuong_an_co_dinh_hop_le():
    assert gan_hop_le(gan_co_dinh())


def test_bt_fc_4_pha_co_loi_giai():
    kq = backtracking_fc(4)
    assert kq["result"]["gan"] and gan_hop_le(kq["result"]["gan"])
    assert kq["stats"]["so_lan_quay_lui"] == 0


def test_bt_3_pha_vo_nghiem_va_fc_cat_nhanh_hon():
    co_fc = backtracking_fc(3)
    khong_fc = backtracking_fc(3, use_fc=False)
    assert co_fc["result"]["gan"] is None and khong_fc["result"]["gan"] is None
    assert co_fc["stats"]["so_lan_gan"] < khong_fc["stats"]["so_lan_gan"]


def test_bt_xe_uu_tien_o_p1():
    gan = backtracking_fc(4, uu_tien=("Dong_thang",))["result"]["gan"]
    assert gan["Dong_thang"] == "P1" and gan_hop_le(gan)


def test_ac3_xoa_p1_khoi_luong_xung_dot():
    mien = ac3(4, uu_tien=("Dong_thang",))["result"]["mien"]
    assert mien["Dong_thang"] == ["P1"]
    for l in ("Bac_thang", "Nam_thang", "Bac_trai", "Nam_trai", "Tay_trai"):
        assert "P1" not in mien[l]
    assert "P1" in mien["Tay_thang"]          # thẳng ngược chiều: không xung đột


def test_ac3_phat_hien_vo_nghiem():
    # hai luồng vuông góc cùng bị ép vào P1 -> miền rỗng
    assert not ac3(4, uu_tien=("Bac_thang", "Dong_thang"))["result"]["nhat_quan"]


def test_ac3_khong_du_de_ket_luan():
    # 3 pha: AC-3 vẫn thấy nhất quán cung, nhưng thực ra vô nghiệm (cần backtracking)
    assert ac3(3)["result"]["nhat_quan"]
    assert backtracking_fc(3)["result"]["gan"] is None


def test_min_conflicts_sua_phuong_an_khi_co_xe_uu_tien():
    kq = min_conflicts(4, uu_tien=("Dong_thang",), seed=3)
    assert kq["result"]["giai_duoc"]
    assert kq["result"]["gan"]["Dong_thang"] == "P1" and gan_hop_le(kq["result"]["gan"])
    assert waiting_time(kq["result"]["phuong_an"], nut_giao_mau()) > 0


if __name__ == "__main__":
    print("== Backtracking + FC, 4 pha, xe cứu thương trên Dong_thang ==")
    kq = backtracking_fc(4, uu_tien=("Dong_thang",))
    print("Miền ghi theo số pha, vd '234' = {P2, P3, P4}")
    for s in kq["steps"]:
        print(f"{s['gan']:<14} " + " ".join(f"{k}:{v}" for k, v in s["mien"].items()), s["ghi_chu"])
    print(kq["result"]["gan"], kq["stats"])
    print("\n3 pha:", backtracking_fc(3)["stats"], " | không FC:", backtracking_fc(3, use_fc=False)["stats"])
    print("\n== AC-3, xe cứu thương trên Dong_thang ==")
    kq = ac3(4, uu_tien=("Dong_thang",))
    for s in kq["steps"]:
        print(f"cung {s['cung']:<28} xóa {s['xoa']}  còn {s['mien_con']}")
    print(kq["stats"])
    print("\n== Min-conflicts: sửa phương án cố định ==")
    kq = min_conflicts(4, uu_tien=("Dong_thang",), seed=3)
    for s in kq["steps"]:
        print(f"bước {s['buoc']:>2}: {s['so_bien_xung_dot']} luồng xung đột, đổi {s['chon']} {s['tu']} -> {s['sang']}")
    print("Đổi pha:", kq["result"]["luong_doi_pha"], kq["stats"])
