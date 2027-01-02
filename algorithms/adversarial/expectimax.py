from algorithms.adversarial._chung import (chay, diem, ghi, nuoc_dong_xe, nuoc_robot, tao_nut,
                                           xac_suat_huong)
from core.traffic_model import nut_giao_mau


def expectimax(nut=None, do_sau=3):
    """Giống Minimax nhưng dòng xe không cố tình phá: thay MIN bằng nút CHANCE lấy trung bình theo xác suất."""
    nut = nut or nut_giao_mau()
    p = xac_suat_huong(nut)

    def xet(n, s, con_lai, duong, dem, steps):
        dem["so_nut_duyet"] += 1
        if con_lai == 0:
            dem["so_la"] += 1
            n["loai"], n["gia_tri"] = "LÁ", diem(s)
            ghi(steps, duong, "LÁ", n["gia_tri"])
            return n["gia_tri"], None
        if n["loai"] == "MAX":
            tot, chon = None, None
            for ten, moi in nuoc_robot(s):
                c = tao_nut(ten, "CHANCE", moi)
                n["con"].append(c)
                v, _ = xet(c, moi, con_lai - 1, duong + [ten], dem, steps)
                if tot is None or v > tot:
                    tot, chon = v, ten
            n["gia_tri"], n["chon"] = round(tot, 2), chon
            ghi(steps, duong, "MAX", tot, f"chọn {chon}")
            return tot, chon
        tong, phep_tinh = 0, []
        for ten, moi in nuoc_dong_xe(s, nut):
            c = tao_nut(ten, "MAX", moi)
            c["xac_suat"] = round(p[ten], 2)
            n["con"].append(c)
            v, _ = xet(c, moi, con_lai - 1, duong + [ten], dem, steps)
            tong += p[ten] * v
            phep_tinh.append(f"{p[ten]:.2f}*({v:.5g})")
        n["gia_tri"] = round(tong, 2)
        ghi(steps, duong, "CHANCE", tong, " + ".join(phep_tinh))
        return tong, None

    return chay(lambda goc, s, dem, steps: xet(goc, s, do_sau, [], dem, steps), nut, do_sau)
