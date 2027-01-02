import math
import time

from algorithms.uninformed._chung import ket_qua


def rbfs(do_thi, dau, dich, nho=True):
    """A* tiết kiệm bộ nhớ: chỉ giữ đường đang đi và các nút anh em của nó.

    Mỗi lần gọi có một giới hạn f = f tốt thứ hai đang có ở nơi khác. Khi nhánh đang đi vượt giới hạn
    thì quay lui, ghi lại f mới của nhánh đó (f lưu) để sau này biết có nên quay lại không.

    nho=False: RBFS đúng như sách.
    nho=True: nhớ thêm g nhỏ nhất đã tới mỗi nút, tới lại với g lớn hơn thì bỏ vì chắc chắn không phải
              tuyến nhanh nhất. Kết quả không đổi, nhưng bản đồ lớn nhiều vòng kín thì không bị bùng nổ.
    """
    bat_dau = time.perf_counter()
    g_tot = {dau: 0}
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 1, "so_lan_quay_lui": 0, "nho_nhieu_nhat": 1}

    def di(duong, gu, fu, gioi_han, dang_nho):
        """Trả về (tuyến đường hoặc None, f mới của nút cuối đường)."""
        u = duong[-1]
        if u == dich:
            steps.append({"mo_rong": u, "f": round(fu, 1), "gioi_han": in_so(gioi_han), "bien": [],
                          "duong_di": list(duong), "ghi_chu": "gặp đích"})
            return list(duong), fu
        dem["so_nut_mo_rong"] += 1
        con = {}
        for v in do_thi.ke(u):
            if v not in duong:           # không đi vòng lại
                gv = gu + do_thi.thoi_gian(u, v)
                if nho and gv > g_tot.get(v, math.inf) + 1e-9:
                    continue
                g_tot[v] = min(gv, g_tot.get(v, math.inf))
                con[v] = [max(gv + do_thi.h_thoi_gian(v, dich), fu), gv]       # f không được nhỏ hơn f của cha
        dem["so_nut_sinh"] += len(con)
        dang_nho += len(con)
        dem["nho_nhieu_nhat"] = max(dem["nho_nhieu_nhat"], dang_nho)

        def ghi(ghi_chu):
            steps.append({"mo_rong": u, "f": round(fu, 1), "gioi_han": in_so(gioi_han),
                          "bien": [f"{v}:{in_so(f)}" for v, (f, _) in sorted(con.items(), key=lambda x: (x[1][0], x[0]))],
                          "duong_di": list(duong), "ghi_chu": ghi_chu})

        ghi("" if con else "đường cụt")
        while con:
            tot, khac = (sorted(con, key=lambda v: (con[v][0], v)) + [None])[:2]
            f_tot = con[tot][0]
            if f_tot > gioi_han or f_tot == math.inf:
                dem["so_lan_quay_lui"] += 1
                ghi(f"{tot} có f = {in_so(f_tot)} vượt giới hạn -> quay lui" if f_tot < math.inf else "hết đường -> quay lui")
                return None, f_tot
            f_khac = con[khac][0] if khac else math.inf
            kq, con[tot][0] = di(duong + [tot], con[tot][1], f_tot, min(gioi_han, f_khac), dang_nho)
            if kq:
                return kq, f_tot
        return None, math.inf

    duong, _ = di([dau], 0, do_thi.h_thoi_gian(dau, dich), math.inf, 1)
    return ket_qua(do_thi, duong, steps, dem, bat_dau)


def in_so(x):
    return "vô cực" if x == math.inf else f"{round(x, 1):g}"
