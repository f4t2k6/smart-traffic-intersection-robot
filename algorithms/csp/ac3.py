import time
from collections import deque

from core.traffic_model import phase_csp, CHU_KY


def ac3(so_pha=4, uu_tien=(), nut=None, chu_ky=CHU_KY):
    """Chỉ xét ràng buộc hai ngôi; tổng thời gian xanh (ràng buộc toàn cục) do backtracking kiểm tra."""
    bat_dau = time.perf_counter()
    bien, mien, lang_gieng, thoa = phase_csp(so_pha, uu_tien, nut, chu_ky)
    mien = {k: list(d) for k, d in mien.items()}
    hang_doi = deque((x, y) for x in bien for y in lang_gieng[x])
    steps, so_cung_xet, so_xoa = [], 0, 0
    while hang_doi:
        x, y = hang_doi.popleft()
        so_cung_xet += 1
        xoa = [v for v in mien[x] if not any(thoa(x, v, y, w) for w in mien[y])]
        if xoa:
            for v in xoa:
                mien[x].remove(v)
            so_xoa += len(xoa)
            steps.append({"cung": f"({x}, {y})", "xoa": xoa, "mien_con": list(mien[x])})
            if not mien[x]:
                break
            for z in lang_gieng[x]:
                if z != y:
                    hang_doi.append((z, x))
    nhat_quan = all(mien[x] for x in bien)
    return {"result": {"nhat_quan": nhat_quan, "mien": mien},
            "steps": steps,
            "stats": {"so_cung_xet": so_cung_xet, "so_gia_tri_bi_xoa": so_xoa,
                      "time_ms": round((time.perf_counter() - bat_dau) * 1000, 2)}}
