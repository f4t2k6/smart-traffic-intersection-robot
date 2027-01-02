"""Test các API trong app.py. Chạy: pytest tests/test_app.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app

khach = app.test_client()


def goi(url, **d):
    r = khach.post(url, json=d)
    return r.status_code, r.get_json()


def test_trang_chu_va_ban_do():
    assert khach.get("/").status_code == 200
    assert khach.get("/api/ban-do/map_demo").get_json()["name"] == "map_demo"
    assert khach.get("/api/ban-do/khong_co").status_code == 400
    assert khach.get("/web/../app.py").status_code == 404


def test_moi_thuat_toan_san_sang_deu_chay_duoc():
    tt = khach.get("/api/thong-tin").get_json()["thuat_toan"]
    duong_dan = {"tim_duong": ("/api/tim-duong", {"ban_do": "map_small", "dau": "A", "dich": "I"}),
                 "den": ("/api/den", {}), "bat_dinh": ("/api/bat-dinh", {}), "csp": ("/api/csp", {}), "doi_khang": ("/api/doi-khang", {})}
    for nhom, ds in tt.items():
        url, d = duong_dan[nhom]
        for t in ds:
            ma, kq = goi(url, thuat_toan=t["id"], **d)
            if t["san_sang"]:
                assert ma == 200 and {"result", "steps", "stats"} <= set(kq)
            else:
                assert ma == 400 and "chưa có code" in kq["loi"]


def test_chan_duong_va_doi_mat_do():
    d = {"ban_do": "map_small", "thuat_toan": "ucs", "dau": "A", "dich": "I"}
    assert goi("/api/tim-duong", **d, chan=[["E", "F"]])[1]["result"]["duong"] == ["A", "B", "E", "H", "I"]
    kq = goi("/api/tim-duong", **d, chi_phi="thoi_gian", mat_do=[["D", "G", 1]])[1]
    assert "G" not in kq["result"]["duong"]


def test_du_lieu_sai_bao_loi_400():
    d = {"ban_do": "map_small", "thuat_toan": "bfs", "dau": "A", "dich": "I"}
    assert goi("/api/tim-duong", **{**d, "dich": "Z"})[0] == 400
    assert goi("/api/tim-duong", **d, chan=[["A", "I"]])[0] == 400
    assert goi("/api/tim-duong", **d, mat_do=[["A", "B", 5]])[0] == 400
    assert goi("/api/den", thuat_toan="hill_climbing", hang_doi={"Bac_thang": -1})[0] == 400
    assert goi("/api/csp", thuat_toan="ac3", uu_tien=["Bac"])[0] == 400
    assert goi("/api/doi-khang", thuat_toan="minimax", do_sau=9)[0] == 400
    assert khach.post("/api/den", data="abc").status_code == 400


def test_mo_phong():
    ma, kq = goi("/api/mo-phong", muc_xe="thua", thoi_gian=300, tinh_huong=["cuu_thuong", "tai_nan"])
    assert ma == 200 and kq["robot"]["tom_tat"]["so_xe"] == kq["co_dinh"]["tom_tat"]["so_xe"]
    assert goi("/api/mo-phong", tinh_huong=["dong_dat"])[0] == 400
    assert goi("/api/mo-phong", thoi_gian=5000)[0] == 400
    assert goi("/api/mo-phong", muc_xe="thua", thoi_gian=300, chan=[["N031", "N032", 60, None]])[0] == 200
    assert goi("/api/mo-phong", chan=[["N031", "khong_co", 60, None]])[0] == 400
    assert goi("/api/bat-dinh", thuat_toan="and_or", hang_doi=[1, 2, None, 0])[0] == 400
    assert goi("/api/bat-dinh", thuat_toan="sensorless", hang_doi=[1, 2, None, 0])[0] == 200
