"""Bản đồ giao thông dưới dạng đồ thị: nút giao là đỉnh, tuyến đường là cạnh.
Các thuật toán tìm đường (nhóm 1, nhóm 2, LRTA*) đều dùng lớp DoThi này."""
import json
import math
import os

THU_MUC_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class DoThi:
    def __init__(self, du_lieu: dict):
        self.ten = du_lieu["name"]
        self.nut = {n["id"]: n for n in du_lieu["nodes"]}
        self._ke = {u: {} for u in self.nut}
        for canh in du_lieu["edges"]:
            canh = dict(canh)
            self._ke[canh["from"]][canh["to"]] = canh
            if canh.get("two_way", True):
                self._ke[canh["to"]][canh["from"]] = canh      # hai chiều dùng chung một cạnh
        self.toc_do_max = max(c["max_speed"] for c in du_lieu["edges"]) / 3.6

    @classmethod
    def doc(cls, ten: str = "map_small"):
        with open(os.path.join(THU_MUC_DATA, f"{ten}.json"), encoding="utf-8") as f:
            return cls(json.load(f))

    def canh(self, u: str, v: str) -> dict:
        return self._ke[u][v]

    def ke(self, u: str) -> list:
        """Các nút đi tới được từ u, bỏ đường bị chặn, xếp theo tên để phá hòa cố định."""
        return sorted(v for v, c in self._ke[u].items() if not c["blocked"])

    def chan(self, u: str, v: str, bi_chan: bool = True):
        for a, b in ((u, v), (v, u)):
            if b in self._ke[a]:
                self._ke[a][b]["blocked"] = bi_chan

    def dat_mat_do(self, u: str, v: str, mat_do: float):
        for a, b in ((u, v), (v, u)):
            if b in self._ke[a]:
                self._ke[a][b]["density"] = mat_do

    # ---- chi phí của một cạnh ----
    def chieu_dai(self, u: str, v: str) -> float:
        return self._ke[u][v]["length"]

    def thoi_gian(self, u: str, v: str) -> float:
        """Giây để đi hết cạnh: thời gian khi đường trống nhân hệ số mật độ (1 + density)."""
        c = self._ke[u][v]
        return c["length"] / (c["max_speed"] / 3.6) * (1 + c["density"])

    # ---- heuristic (nhóm 2 và LRTA*) ----
    def khoang_cach(self, u: str, v: str) -> float:
        """Đường chim bay (m)."""
        a, b = self.nut[u], self.nut[v]
        return math.hypot(a["x"] - b["x"], a["y"] - b["y"])

    def h_thoi_gian(self, u: str, dich: str) -> float:
        """Giây ít nhất để tới đích: bay thẳng, tốc độ lớn nhất, đường trống.
        Không bao giờ lớn hơn thời gian thật nên admissible."""
        return self.khoang_cach(u, dich) / self.toc_do_max

    # ---- đánh giá một tuyến ----
    def danh_gia(self, duong: list) -> dict:
        cap = list(zip(duong, duong[1:]))
        return {"duong": duong, "so_chang": len(cap),
                "chieu_dai": sum(self.chieu_dai(u, v) for u, v in cap),
                "thoi_gian": round(sum(self.thoi_gian(u, v) for u, v in cap), 1)}


def lan_nguoc(cha: dict, dich: str) -> list:
    """Dựng lại tuyến đường từ bảng cha."""
    duong = [dich]
    while cha[duong[-1]] is not None:
        duong.append(cha[duong[-1]])
    return duong[::-1]
