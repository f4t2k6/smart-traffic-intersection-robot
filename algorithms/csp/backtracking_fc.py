import time

from core.traffic_model import phase_csp, gan_thanh_phuong_an


def backtracking_fc(so_pha=4, uu_tien=(), use_fc=True):
    bat_dau = time.perf_counter()
    bien, mien0, lang_gieng = phase_csp(so_pha, uu_tien)
    steps, dem = [], {"so_lan_gan": 0, "so_lan_quay_lui": 0, "so_gia_tri_bi_cat": 0}

    def chon_bien(gan, mien):
        con_lai = [x for x in bien if x not in gan]
        return min(con_lai, key=lambda x: (len(mien[x]), -sum(1 for y in lang_gieng[x] if y not in gan), x))

    def nhat_quan(x, v, gan):
        return all(gan.get(y) != v for y in lang_gieng[x])

    def quay_lui(gan, mien):
        if len(gan) == len(bien):
            return gan
        x = chon_bien(gan, mien)
        for v in mien[x]:
            if not nhat_quan(x, v, gan):
                continue
            dem["so_lan_gan"] += 1
            gan[x] = v
            mien_moi = {k: list(d) for k, d in mien.items()}
            mien_moi[x] = [v]
            rong = None
            if use_fc:
                for y in lang_gieng[x]:
                    if y not in gan and v in mien_moi[y]:
                        mien_moi[y].remove(v)
                        dem["so_gia_tri_bi_cat"] += 1
                        if not mien_moi[y]:
                            rong = y
            steps.append({"gan": f"{x}={v}", "mien": {k: "".join(p[1:] for p in d) for k, d in mien_moi.items()},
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
    return {"result": {"gan": dict(sorted(gan.items())) if gan else None,
                       "phuong_an": gan_thanh_phuong_an(gan) if gan else None},
            "steps": steps, "stats": dem}
