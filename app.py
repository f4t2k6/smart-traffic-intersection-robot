"""Server Flask: phục vụ giao diện web và các API chạy thuật toán.
Chạy: python app.py rồi mở http://127.0.0.1:5000"""
import importlib
import os

from flask import Flask, jsonify, request, send_from_directory

from core.graph import DoThi, THU_MUC_DATA
from core.agent import TEN_CACH
from core.simulator import MUC_XE, TINH_HUONG, so_sanh
from core.traffic_model import (HUONG, LUONG, NutGiao, loi_vi_pham, nut_giao_mau, phuong_an_co_dinh,
                                tre_trung_binh, waiting_time)

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
BAN_DO = ("map_small", "map_demo")
# xe cứu thương đi từ Cầu Ba Son tới bệnh viện Từ Dũ, xe cứu hỏa xuất phát ở trạm chữa cháy
DIEM_DEMO = {"cap_cuu": "G08", "benh_vien": "N069", "chua_chay": "N067"}
NUT_MAU = ("cao_diem", "deu", "ket", "doi_khang")

# nhóm -> {tên hàm: (module, tên hiển thị)}. File còn trống thì giao diện ghi "chưa có code".
THUAT_TOAN = {
    "tim_duong": {
        "bfs": ("uninformed.bfs", "BFS"),
        "ucs": ("uninformed.ucs", "UCS"),
        "ids": ("uninformed.ids", "IDS"),
        "greedy": ("informed.greedy", "Greedy"),
        "astar": ("informed.astar", "A*"),
        "rbfs": ("informed.rbfs", "RBFS"),
        "lrta_star": ("complex_env.lrta_star", "LRTA*"),
    },
    "den": {
        "hill_climbing": ("local.hill_climbing", "Hill Climbing"),
        "simulated_annealing": ("local.simulated_annealing", "Simulated Annealing"),
        "local_beam": ("local.local_beam", "Local Beam"),
    },
    "bat_dinh": {
        "and_or": ("complex_env.and_or", "AND-OR"),
        "sensorless": ("complex_env.sensorless", "Sensorless"),
    },
    "csp": {
        "backtracking_fc": ("csp.backtracking_fc", "Backtracking + FC"),
        "ac3": ("csp.ac3", "AC-3"),
        "min_conflicts": ("csp.min_conflicts", "Min-conflicts"),
    },
    "doi_khang": {
        "minimax": ("adversarial.minimax", "Minimax"),
        "alpha_beta": ("adversarial.alpha_beta", "Alpha-Beta"),
        "expectimax": ("adversarial.expectimax", "Expectimax"),
    },
}

app = Flask(__name__, static_folder=None)
app.json.sort_keys = False
app.json.ensure_ascii = False


class LoiDauVao(ValueError):
    """Dữ liệu người dùng gửi lên không hợp lệ."""


@app.errorhandler(LoiDauVao)
def bao_loi(e):
    return jsonify({"loi": str(e)}), 400


def lay_ham(nhom, ten):
    """Hàm cài đặt thuật toán, hoặc None nếu file chưa có code."""
    module, _ = THUAT_TOAN[nhom][ten]
    return getattr(importlib.import_module(f"algorithms.{module}"), ten, None)


def chon_ham(nhom, ten):
    if ten not in THUAT_TOAN[nhom]:
        raise LoiDauVao(f"Không có thuật toán {ten}")
    ham = lay_ham(nhom, ten)
    if ham is None:
        raise LoiDauVao(f"{THUAT_TOAN[nhom][ten][1]} chưa có code")
    return ham


def doc_json():
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        raise LoiDauVao("Cần gửi dữ liệu dạng JSON")
    return d


def doc_so(x, ten, nho, lon):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not nho <= x <= lon:
        raise LoiDauVao(f"{ten} phải là số từ {nho} đến {lon}")
    return x


def doc_nut_giao(d):
    """Nút giao mẫu (d['mau']), có thể ghi đè lưu lượng (xe/giây) và số xe đang chờ của từng luồng."""
    mau = d.get("mau", "cao_diem")
    if mau not in NUT_MAU:
        raise LoiDauVao(f"Không có nút giao mẫu {mau}")
    nut = nut_giao_mau(mau)
    luu_luong, hang_doi = dict(nut.luu_luong), dict(nut.hang_doi)
    for dich, moi, lon in ((luu_luong, d.get("luu_luong"), 1), (hang_doi, d.get("hang_doi"), 200)):
        for l, x in (moi or {}).items():
            if l not in LUONG:
                raise LoiDauVao(f"Không có luồng {l}")
            dich[l] = doc_so(x, l, 0, lon)
    if sum(luu_luong.values()) == 0:
        raise LoiDauVao("Lưu lượng phải lớn hơn 0 ở ít nhất một luồng")
    return NutGiao(nut.ten, luu_luong, {l: int(q) for l, q in hang_doi.items()})


@app.get("/")
def trang_chu():
    return send_from_directory(WEB, "index.html")


@app.get("/web/<path:ten>")
def file_web(ten):
    return send_from_directory(WEB, ten)


@app.get("/api/ban-do/<ten>")
def api_ban_do(ten):
    if ten not in BAN_DO:
        raise LoiDauVao(f"Không có bản đồ {ten}")
    return send_from_directory(THU_MUC_DATA, f"{ten}.json")


@app.get("/api/thong-tin")
def api_thong_tin():
    return jsonify({
        "thuat_toan": {nhom: [{"id": k, "ten": ten, "san_sang": lay_ham(nhom, k) is not None}
                              for k, (_, ten) in ds.items()] for nhom, ds in THUAT_TOAN.items()},
        "huong": HUONG, "luong": LUONG,
        "nut_mau": {k: {"luu_luong": nut_giao_mau(k).luu_luong,
                        "hang_doi": {l: nut_giao_mau(k).hang_doi.get(l, 0) for l in LUONG}} for k in NUT_MAU},
    })


@app.post("/api/tim-duong")
def api_tim_duong():
    """{ban_do, thuat_toan, dau, dich, chi_phi?, chan?: [[u, v]], mat_do?: [[u, v, 0..1]]}"""
    d = doc_json()
    if d.get("ban_do") not in BAN_DO:
        raise LoiDauVao("Không có bản đồ này")
    do_thi = DoThi.doc(d["ban_do"])
    ham = chon_ham("tim_duong", d.get("thuat_toan"))
    for x in (d.get("dau"), d.get("dich")):
        if x not in do_thi.nut:
            raise LoiDauVao(f"Không có nút {x}")
    try:
        for u, v in d.get("chan") or []:
            do_thi.canh(u, v)
            do_thi.chan(u, v)
        for u, v, m in d.get("mat_do") or []:
            do_thi.canh(u, v)
            do_thi.dat_mat_do(u, v, doc_so(m, "Mật độ", 0, 1))
    except (KeyError, TypeError, ValueError) as e:
        if isinstance(e, LoiDauVao):
            raise
        raise LoiDauVao("Danh sách đường bị chặn hoặc mật độ không hợp lệ") from e
    if d["thuat_toan"] == "ucs":
        chi_phi = d.get("chi_phi", "chieu_dai")
        if chi_phi not in ("chieu_dai", "thoi_gian"):
            raise LoiDauVao("chi_phi phải là chieu_dai hoặc thoi_gian")
        return jsonify(ham(do_thi, d["dau"], d["dich"], chi_phi=chi_phi))
    return jsonify(ham(do_thi, d["dau"], d["dich"]))


@app.post("/api/den")
def api_den():
    """{thuat_toan, mau?, luu_luong?, hang_doi?} -> thêm co_dinh: kết quả của đèn cố định để so sánh."""
    d = doc_json()
    nut = doc_nut_giao(d)
    kq = chon_ham("den", d.get("thuat_toan"))(nut)
    co_dinh = phuong_an_co_dinh()
    kq["co_dinh"] = {"xanh": co_dinh["xanh"], "chu_ky": co_dinh["chu_ky"], "thu_tu": list(co_dinh["pha"]),
                     "waiting_time": round(waiting_time(co_dinh, nut), 1),
                     "tre_trung_binh": round(tre_trung_binh(co_dinh, nut), 2)}
    kq["pha"] = co_dinh["pha"]
    return jsonify(kq)


@app.post("/api/csp")
def api_csp():
    """{thuat_toan, so_pha?, uu_tien?: [luồng], xet_luu_luong?, use_fc?, mau?, luu_luong?}"""
    d = doc_json()
    nut = doc_nut_giao(d) if d.get("xet_luu_luong", True) else None
    so_pha = int(doc_so(d.get("so_pha", 4), "Số pha", 2, 5))
    uu_tien = d.get("uu_tien") or []
    if not isinstance(uu_tien, list) or any(l not in LUONG for l in uu_tien):
        raise LoiDauVao("Luồng ưu tiên không hợp lệ")
    them = {"use_fc": bool(d.get("use_fc", True))} if d.get("thuat_toan") == "backtracking_fc" else {}
    kq = chon_ham("csp", d.get("thuat_toan"))(so_pha, tuple(uu_tien), nut=nut, **them)
    pa = kq["result"].get("phuong_an")
    if pa:
        kq["loi_vi_pham"] = loi_vi_pham(pa, nut, tuple(uu_tien))
    return jsonify(kq)


@app.post("/api/doi-khang")
def api_doi_khang():
    """{thuat_toan, do_sau?: 1..5, mau?, luu_luong?, hang_doi?}"""
    d = doc_json()
    do_sau = int(doc_so(d.get("do_sau", 3), "Độ sâu", 1, 5))
    return jsonify(chon_ham("doi_khang", d.get("thuat_toan"))(doc_nut_giao(d), do_sau))


@app.post("/api/bat-dinh")
def api_bat_dinh():
    """AND-OR: {thuat_toan, hang_doi: [4 số 0..5], chet_may?, cho_lap?}
    Sensorless: {thuat_toan, hang_doi: [4 số 0..5 hoặc null nếu không biết]}"""
    d = doc_json()
    ham, hang = chon_ham("bat_dinh", d.get("thuat_toan")), d.get("hang_doi", [2, 1, 2, 0])
    if not isinstance(hang, list) or len(hang) != 4:
        raise LoiDauVao("Cần số xe chờ của 4 pha")
    khong_biet = d["thuat_toan"] == "sensorless"
    hang = tuple(None if x is None and khong_biet else int(doc_so(x, "Số xe chờ", 0, 5)) for x in hang)
    if khong_biet:
        return jsonify(ham(hang))
    return jsonify(ham(hang, ket_cuc=(0, 1, 2) if d.get("chet_may") else (1, 2), cho_lap=bool(d.get("cho_lap"))))


@app.post("/api/mo-phong")
def api_mo_phong():
    """{muc_xe?, thoi_gian?: 300..900 giây, cach?, tinh_huong?: [...], seed?,
    chan?: [[u, v, giây chặn, giây mở lại hoặc null]]} -> chạy đèn cố định và robot trên cùng kịch bản."""
    d = doc_json()
    muc, cach, th = d.get("muc_xe", "vua"), d.get("cach", "hill_climbing"), d.get("tinh_huong") or []
    if muc not in MUC_XE or cach not in TEN_CACH:
        raise LoiDauVao("Mức xe hoặc cách điều khiển đèn không hợp lệ")
    if not isinstance(th, list) or any(x not in TINH_HUONG for x in th):
        raise LoiDauVao("Tình huống không hợp lệ")
    T, seed = int(doc_so(d.get("thoi_gian", 600), "Thời gian", 300, 900)), int(doc_so(d.get("seed", 1), "Seed", 0, 10 ** 6))
    do_thi, chan = DoThi.doc("map_demo"), []
    for x in d.get("chan") or []:
        if not isinstance(x, list) or len(x) != 4 or not isinstance(x[0], str) or x[1] not in do_thi._ke.get(x[0], ()):
            raise LoiDauVao("Đường bị chặn không hợp lệ")
        tu = int(doc_so(x[2], "Giây chặn đường", 1, T))
        chan.append((x[0], x[1], tu, T if x[3] is None else int(doc_so(x[3], "Giây mở lại đường", tu + 1, T))))
    return jsonify(so_sanh(do_thi, DIEM_DEMO, muc, T, seed, tuple(th), cach, chan))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
