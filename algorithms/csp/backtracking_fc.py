import time

from core.traffic_model import phase_csp, gan_thanh_phuong_an, tong_xanh, CHU_KY


def backtracking_fc(so_pha=4, uu_tien=(), use_fc=True, nut=None, chu_ky=CHU_KY):
    bat_dau = time.perf_counter()
    bien, mien0, lang_gieng, thoa = phase_csp(so_pha, uu_tien, nut, chu_ky)
    bien_xanh = [x for x in bien if x.startswith("xanh_")]
    tong = tong_xanh(so_pha, chu_ky)
    steps, dem = [], {"so_lan_gan": 0, "so_lan_quay_lui": 0, "so_gia_tri_bi_cat": 0}

    def chon_bien(gan, mien):
        con_lai = [x for x in bien if x not in gan]
        return min(con_lai, key=lambda x: (len(mien[x]), -sum(1 for y in lang_gieng[x] if y not in gan), x))

    def thu_tu_gia_tri(x, mien):
        if x in bien_xanh:               # thử giá trị gần mức chia đều trước
            return sorted(mien[x], key=lambda g: (abs(g - tong / so_pha), g))
        return mien[x]

    def nhat_quan(x, v, gan):
        if any(y in gan and not thoa(x, v, y, gan[y]) for y in lang_gieng[x]):
            return False
        if x in bien_xanh:
            da_co = [gan[y] for y in bien_xanh if y in gan] + [v]
            return sum(da_co) == tong if len(da_co) == so_pha else sum(da_co) < tong
        return True

    def cat_mien(x, v, gan, mien):
        """Forward checking: bỏ các giá trị không còn hợp với x=v. Trả về biến bị rỗng miền (nếu có)."""
        for y in lang_gieng[x]:
            if y not in gan:
                giu = [w for w in mien[y] if thoa(x, v, y, w)]
                dem["so_gia_tri_bi_cat"] += len(mien[y]) - len(giu)
                mien[y] = giu
                if not giu:
                    return y
        for y in bien_xanh:              # tổng thời gian xanh phải vừa đúng chu kỳ
            if y not in gan:
                khac = [mien[z] for z in bien_xanh if z != y]
                nho, lon = sum(map(min, khac)), sum(map(max, khac))
                giu = [w for w in mien[y] if nho + w <= tong <= lon + w]
                dem["so_gia_tri_bi_cat"] += len(mien[y]) - len(giu)
                mien[y] = giu
                if not giu:
                    return y
        return None

    def hien(x, d):
        if x not in bien_xanh:
            return "".join(p[1:] for p in d)
        return "" if not d else str(d[0]) if len(d) == 1 else f"{d[0]}-{d[-1]}"

    def quay_lui(gan, mien):
        if len(gan) == len(bien):
            return gan
        x = chon_bien(gan, mien)
        for v in thu_tu_gia_tri(x, mien):
            if not nhat_quan(x, v, gan):
                continue
            dem["so_lan_gan"] += 1
            gan[x] = v
            mien_moi = {k: list(d) for k, d in mien.items()}
            mien_moi[x] = [v]
            rong = cat_mien(x, v, gan, mien_moi) if use_fc else None
            steps.append({"gan": f"{x}={v}", "mien": {k: hien(k, d) for k, d in mien_moi.items()},
                          "ghi_chu": f"miền {rong} rỗng -> quay lui" if rong else ""})
            if rong is None:
                kq = quay_lui(gan, mien_moi)
                if kq:
                    return kq
            del gan[x]
            dem["so_lan_quay_lui"] += 1
        return None

    gan = quay_lui({}, mien0)
    dem["time_ms"] = round((time.perf_counter() - bat_dau) * 1000, 2)
    return {"result": {"gan": {x: gan[x] for x in bien} if gan else None,
                       "phuong_an": gan_thanh_phuong_an(gan, chu_ky) if gan else None},
            "steps": steps, "stats": dem}
