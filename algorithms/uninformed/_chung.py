import time


def ket_qua(do_thi, duong, steps, stats, bat_dau):
    """duong = None nghĩa là không có lời giải."""
    stats["time_ms"] = round((time.perf_counter() - bat_dau) * 1000, 2)
    return {"result": do_thi.danh_gia(duong) if duong else {"duong": None}, "steps": steps, "stats": stats}
