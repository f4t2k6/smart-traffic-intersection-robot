import time

from algorithms.uninformed._chung import ket_qua


def ids(do_thi, dau, dich, nho=True):
    """Tìm theo chiều sâu có giới hạn, tăng dần giới hạn 0, 1, 2...

    nho=False: IDS đúng như sách, chỉ nhớ các nút trên đường đang đi.
    nho=True: trong mỗi vòng nhớ thêm độ sâu nhỏ nhất đã tới mỗi nút để không đi lại.
              Kết quả không đổi, nhưng bản đồ lớn nhiều vòng kín thì không bị bùng nổ số nút.
    """
    bat_dau = time.perf_counter()
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 0, "nho_nhieu_nhat": 0, "gioi_han_cuoi": 0}

    def di_sau(duong, gioi_han, do_sau_tot):
        """Trả về (tuyến đường hoặc None, có bị cắt vì hết giới hạn không)."""
        u = duong[-1]
        dem["so_nut_sinh"] += 1
        dem["nho_nhieu_nhat"] = max(dem["nho_nhieu_nhat"], len(do_sau_tot) if nho else len(duong))
        if u == dich:
            steps.append({"gioi_han": gioi_han, "mo_rong": u, "bien": [], "duong_di": list(duong), "ghi_chu": "gặp đích"})
            return list(duong), False
        if len(duong) - 1 == gioi_han:
            steps.append({"gioi_han": gioi_han, "mo_rong": u, "bien": [], "duong_di": list(duong), "ghi_chu": "hết giới hạn"})
            return None, True
        dem["so_nut_mo_rong"] += 1
        con = [v for v in do_thi.ke(u) if v not in duong]
        steps.append({"gioi_han": gioi_han, "mo_rong": u, "bien": con, "duong_di": list(duong), "ghi_chu": ""})
        bi_cat = False
        for v in con:
            if nho:
                if do_sau_tot.get(v, gioi_han + 1) <= len(duong):
                    continue             # đã tới v ở độ sâu bằng hoặc nhỏ hơn
                do_sau_tot[v] = len(duong)
            kq, cat = di_sau(duong + [v], gioi_han, do_sau_tot)
            if kq:
                return kq, False
            bi_cat = bi_cat or cat
        return None, bi_cat

    for gioi_han in range(len(do_thi.nut)):
        dem["gioi_han_cuoi"] = gioi_han
        duong, bi_cat = di_sau([dau], gioi_han, {dau: 0})
        if duong:
            return ket_qua(do_thi, duong, steps, dem, bat_dau)
        if not bi_cat:                   # đã đi hết mọi nút tới được mà không thấy đích
            break
    return ket_qua(do_thi, None, steps, dem, bat_dau)
