import time

from algorithms.uninformed._chung import ket_qua

BUOC_GHI_TOI_DA = 300      # không tới được đích thì xe đi rất nhiều bước, chỉ in phần đầu


def lrta_star(do_thi, dau, dich):
    """Xe vừa đi vừa học, mỗi bước chỉ nhìn các nút kề.

    H[u] là số giây xe nghĩ còn phải đi từ u, ban đầu bằng h. Ở mỗi nút:
      - H[u] = nhỏ nhất của (giây đi sang v + H[v]) trong các nút kề v;
      - đi sang v cho giá trị nhỏ nhất đó.
    Xe không được báo trước đường nào bị chặn, tới đầu đường mới thấy.
    Kết quả là đường xe đã đi thật, nên có thể có đoạn đi rồi quay lại.
    """
    bat_dau = time.perf_counter()
    H, duong, u = {}, [dau], dau
    steps, dem = [], {"so_nut_mo_rong": 0, "so_nut_sinh": 0, "so_lan_sua_H": 0}

    def h(v):
        return H.setdefault(v, do_thi.h_thoi_gian(v, dich))

    # Nếu tới được đích thì H không bao giờ vượt tổng thời gian của mọi con đường. Vượt nghĩa là không có đường.
    tran = sum(do_thi.thoi_gian(a, b) for a in do_thi.nut for b in do_thi.ke(a)) / 2
    while u != dich:
        ke = do_thi.ke(u)
        thay_chan = sorted(set(do_thi._ke[u]) - set(ke))
        gia = {v: do_thi.thoi_gian(u, v) + h(v) for v in ke}
        ghi_chu = f"tới nơi mới thấy đường {u}-{', '.join(thay_chan)} bị chặn" if thay_chan else ""
        dem["so_nut_mo_rong"] += 1
        dem["so_nut_sinh"] += len(gia)
        if not gia:
            steps.append({"mo_rong": u, "bien": [], "ghi_chu": "không còn đường nào để đi"})
            return ket_qua(do_thi, None, steps, dem, bat_dau)
        v = min(gia, key=lambda x: (gia[x], x))
        cu, H[u] = h(u), max(h(u), gia[v])
        dem["so_lan_sua_H"] += H[u] > cu + 1e-9
        if len(steps) < BUOC_GHI_TOI_DA:
            steps.append({"mo_rong": u, "bien": [f"{x}:{round(c, 1):g}" for x, c in sorted(gia.items(), key=lambda x: (x[1], x[0]))],
                          "H_cu": round(cu, 1), "H_moi": round(H[u], 1), "di_toi": v, "ghi_chu": ghi_chu})
        if H[u] > tran:
            steps.append({"mo_rong": u, "bien": [], "H_cu": round(cu, 1), "H_moi": round(H[u], 1),
                          "ghi_chu": "H lớn hơn mọi tuyến đường có thể có -> không tới được đích"})
            return ket_qua(do_thi, None, steps, dem, bat_dau)
        u = v
        duong.append(u)
    steps.append({"mo_rong": u, "bien": [], "H_cu": 0, "H_moi": 0, "ghi_chu": "tới đích"})
    kq = ket_qua(do_thi, duong, steps, dem, bat_dau)
    kq["result"]["bang_H"] = {x: round(H[x], 1) for x in sorted(H)}
    return kq
