"""Sự kiện bất thường trên đường và cách camera nhận ra chúng."""
from dataclasses import dataclass, field

GIAY_NGHI_NGO = 30        # xe đứng yên giữa đường lâu hơn mức này là bất thường
XE_UN_TAC = 12            # một luồng có từ 12 xe chờ trở lên coi là ùn tắc


@dataclass
class SuKien:
    loai: str             # "tai_nan", "do_trai_phep", "camera_hong", "chan_duong" (người dùng đặt rào chắn)
    bat_dau: int          # giây
    ket_thuc: int
    canh: tuple = ()      # đường (u, v) gặp sự cố
    nut: str = ""         # nút giao có camera hỏng
    da_biet: bool = field(default=False, compare=False)    # robot đã phát hiện chưa
    so_xe_doi: int = 0    # số xe đang chạy được báo để đổi tuyến

    def dang_xay_ra(self, t):
        return self.bat_dau <= t < self.ket_thuc

    def hinh_anh(self, t):
        """Điều camera nhìn thấy: các xe đứng yên bất thường. Camera không biết sẵn đó là loại sự cố gì."""
        if not self.canh or not self.dang_xay_ra(t):
            return None
        return {"canh": self.canh, "giay_dung": t - self.bat_dau,
                "so_xe": 2 if self.loai == "tai_nan" else 1, "sat_le": self.loai == "do_trai_phep", "rao_chan": self.loai == "chan_duong"}


def phan_loai_xe_dung(anh):
    """Đoán sự cố từ hình ảnh: một xe đứng sát lề là đỗ trái phép, còn lại là tai nạn.
    Rào chắn thì nhìn là biết ngay. Trả về None khi xe chưa đứng đủ lâu để kết luận."""
    if anh is not None and anh.get("rao_chan"):
        return "chan_duong"
    if anh is None or anh["giay_dung"] < GIAY_NGHI_NGO:
        return None
    return "do_trai_phep" if anh["sat_le"] and anh["so_xe"] == 1 else "tai_nan"


def luong_un_tac(hang):
    """Các luồng đang ùn tắc. hang: luồng -> số xe chờ."""
    return [l for l, n in sorted(hang.items()) if n >= XE_UN_TAC]
