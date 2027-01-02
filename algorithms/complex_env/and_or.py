import time

from algorithms.complex_env._chung import DICH, PHA, ten, xa


def and_or(hang_doi=(2, 1, 2, 0), ket_cuc=(1, 2), cho_lap=False):
    """Lập kế hoạch khi kết quả của hành động không chắc chắn.

    Nút OR: robot chọn một pha để bật xanh. Nút AND: pha đó có thể xả 1 hoặc 2 xe (ket_cuc),
    kế hoạch phải xử lý được MỌI khả năng.
    Gặp lại trạng thái đang có trên đường đi thì nhánh đó thất bại (đi vòng, không tiến triển).
    cho_lap=True: nếu chỉ một phần kết cục đứng yên (xe chết máy, xả 0 xe) thì cho phép "thử lại pha này".
    Kế hoạch là bảng: trạng thái -> {pha, ke: các trạng thái có thể xảy ra, lap: có phải thử lại không}.
    """
    bat_dau = time.perf_counter()
    dau = tuple(hang_doi)
    ke_hoach = {}
    steps, dem = [], {"so_nut_or": 0, "so_nut_and": 0, "so_lan_that_bai": 0}

    def ghi(loai, s, pha="", ghi_chu=""):
        steps.append({"loai": loai, "trang_thai": ten(s), "pha": pha, "ghi_chu": ghi_chu})

    def xet_or(s, duong):
        dem["so_nut_or"] += 1
        if s == DICH:
            ghi("OR", s, ghi_chu="đích: hết xe")
            return True
        if s in ke_hoach:
            ghi("OR", s, ke_hoach[s]["pha"], "đã có kế hoạch cho trạng thái này")
            return True
        if s in duong:
            ghi("OR", s, ghi_chu="gặp lại trạng thái cũ -> thất bại")
            return False
        for p in PHA:
            if xet_and(s, p, duong + [s]):
                return True
        ghi("OR", s, ghi_chu="không pha nào dùng được -> thất bại")
        return False

    def xet_and(s, p, duong):
        dem["so_nut_and"] += 1
        ke = sorted({xa(s, p, n) for n in ket_cuc})
        ghi("AND", s, p, "có thể thành " + " hoặc ".join(f"({ten(x)})" for x in ke))
        lap = cho_lap and s in ke and len(ke) > 1
        for x in ke:
            if lap and x == s:
                continue
            if not xet_or(x, duong):
                dem["so_lan_that_bai"] += 1
                return False
        ke_hoach[s] = {"pha": p, "ke": [x for x in ke if x != s], "lap": lap}
        ghi("AND", s, p, "chọn pha này" + (", xe chết máy thì bật lại" if lap else ""))
        return True

    duoc = xet_or(dau, [])
    dem["so_trang_thai_trong_ke_hoach"] = len(ke_hoach) if duoc else 0
    dem["time_ms"] = round((time.perf_counter() - bat_dau) * 1000, 2)
    kq = None
    if duoc:
        kq = {ten(s): {"pha": b["pha"], "ke": [ten(x) for x in b["ke"]], "lap": b["lap"]} for s, b in ke_hoach.items()}
    return {"result": {"dau": ten(dau), "dich": ten(DICH), "ke_hoach": kq}, "steps": steps, "stats": dem}
