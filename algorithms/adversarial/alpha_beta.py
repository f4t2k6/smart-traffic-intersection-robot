import math

from algorithms.adversarial._chung import chay, diem, ghi, nuoc_dong_xe, nuoc_robot, tao_nut


def alpha_beta(nut=None, do_sau=3):
    """alpha: điểm robot chắc chắn đạt được; beta: điểm dòng xe chắc chắn ép xuống được.
    Khi alpha >= beta thì các nhánh còn lại không đổi được kết quả nên bỏ qua."""
    def xet(n, s, con_lai, alpha, beta, duong, dem, steps):
        dem["so_nut_duyet"] += 1
        if con_lai == 0:
            dem["so_la"] += 1
            n["loai"], n["gia_tri"] = "LÁ", diem(s)
            ghi(steps, duong, "LÁ", n["gia_tri"])
            return n["gia_tri"], None
        la_max = n["loai"] == "MAX"
        tot, chon, tia = None, None, []
        for ten, moi in (nuoc_robot(s) if la_max else nuoc_dong_xe(s, nut)):
            c = tao_nut(ten, "MIN" if la_max else "MAX", moi)
            n["con"].append(c)
            if alpha >= beta:
                c["tia"] = True
                tia.append(ten)
                continue
            v, _ = xet(c, moi, con_lai - 1, alpha, beta, duong + [ten], dem, steps)
            if tot is None or (v > tot if la_max else v < tot):
                tot, chon = v, ten
            if la_max:
                alpha = max(alpha, tot)
            else:
                beta = min(beta, tot)
        dem["so_nhanh_tia"] += len(tia)
        n["gia_tri"], n["chon"] = tot, chon
        ghi_chu = f"chọn {chon}"
        if tia:
            ghi_chu += f"; alpha={alpha:g} >= beta={beta:g} -> tỉa {', '.join(tia)}"
        ghi(steps, duong, n["loai"], tot, ghi_chu)
        return tot, chon

    return chay(lambda goc, s, dem, steps: xet(goc, s, do_sau, -math.inf, math.inf, [], dem, steps), nut, do_sau)
