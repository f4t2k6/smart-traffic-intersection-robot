from algorithms.adversarial._chung import chay, diem, ghi, nuoc_dong_xe, nuoc_robot, tao_nut


def minimax(nut=None, do_sau=3):
    def xet(n, s, con_lai, duong, dem, steps):
        dem["so_nut_duyet"] += 1
        if con_lai == 0:
            dem["so_la"] += 1
            n["loai"], n["gia_tri"] = "LÁ", diem(s)
            ghi(steps, duong, "LÁ", n["gia_tri"])
            return n["gia_tri"], None
        la_max = n["loai"] == "MAX"
        tot, chon = None, None
        for ten, moi in (nuoc_robot(s) if la_max else nuoc_dong_xe(s, nut)):
            c = tao_nut(ten, "MIN" if la_max else "MAX", moi)
            n["con"].append(c)
            v, _ = xet(c, moi, con_lai - 1, duong + [ten], dem, steps)
            if tot is None or (v > tot if la_max else v < tot):
                tot, chon = v, ten
        n["gia_tri"], n["chon"] = tot, chon
        ghi(steps, duong, n["loai"], tot, f"chọn {chon}")
        return tot, chon

    return chay(lambda goc, s, dem, steps: xet(goc, s, do_sau, [], dem, steps), nut, do_sau)
