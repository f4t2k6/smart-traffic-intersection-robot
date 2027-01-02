# Robot giám sát và điều phối giao thông tại các nút giao thông thông minh

Đồ án cuối kỳ môn Trí tuệ nhân tạo (đề T12).

**GitHub:** https://github.com/f4t2k6/smart-traffic-intersection-robot

## Thành viên

| Tên | MSSV |
| --- | --- |
| Lê Huy Phát | 24110118 |
| Mai Viết Thành | 24110129 |
| Nguyễn Huỳnh Minh Tuyết | 24110144 |

---

## 1. Tổng quan đề tài

Hệ thống robot và thiết bị tự động đặt tại các nút giao thông có nhiệm vụ:

- giám sát phương tiện, phát hiện ùn tắc;
- thu thập mật độ xe, hướng di chuyển, trạng thái đèn, tình trạng tuyến đường;
- chọn chu kỳ đèn và hướng ưu tiên để giảm thời gian chờ;
- ưu tiên xe cứu thương, xe cứu hỏa;
- phát hiện tai nạn và xe dừng đỗ trái phép;
- điều chỉnh phương án điều phối khi mật độ giao thông thay đổi.

**Sản phẩm:** mô phỏng trên giao diện web (không làm robot thật). Bản đồ gồm tuyến đường, nút giao, làn đường, đèn tín hiệu và phương tiện. Người dùng có thể mô phỏng lưu lượng xe, tìm tuyến đường, điều chỉnh chu kỳ đèn, ưu tiên xe khẩn cấp, chặn đường để tạo sự cố, và so sánh các thuật toán với phương án đèn cố định (baseline).

**Mô hình chung:**

- Bản đồ là một đồ thị: mỗi nút giao là một đỉnh, mỗi tuyến đường là một cạnh có `length`, `lanes` (số làn mỗi chiều), `max_speed`, `density`, `blocked`. Có hai bản đồ: `map_small.json` (lưới 3×3, nút A…I, dùng để chạy tay) và `map_demo.json` (một khu vực TP.HCM, dùng để demo).
- Mỗi nút giao có 4 hướng (Bắc, Nam, Đông, Tây), mỗi hướng 2 luồng (đi thẳng, rẽ trái), tổng 8 luồng; rẽ phải đi tự do.
- Hàm đánh giá chung `waiting_time(plan)` tính tổng thời gian chờ của xe đang đến và xe đã chờ sẵn, dùng cho tìm kiếm cục bộ, CSP và đối kháng.
- Mọi thuật toán trả về `{"result": ..., "steps": [...], "stats": {...}}` để giao diện phát lại từng bước.
- Sinh con và phá hòa theo thứ tự chữ cái, giống nhau giữa code và bản chạy tay.

**Công nghệ:** thuật toán viết bằng Python, giao diện là một file HTML gọi Python qua server Flask.

```bash
pip install -r requirements.txt
python app.py            # mở http://127.0.0.1:5000
python -m pytest tests   # chạy test
```

```
data/        map_small.json, map_demo.json
core/        graph.py, traffic_model.py, events.py, simulator.py, agent.py
algorithms/  mỗi thuật toán một file
tests/       test case của từng thuật toán, in bảng từng bước
app.py       Flask: /api/... trả JSON
web/         index.html
```

---

## 2. Phân tích đề tài (PEAS)

| | Nội dung |
| --- | --- |
| **P – Performance** | Thời gian chờ trung bình mỗi xe; độ dài hàng đợi từng luồng; số xe qua nút giao mỗi phút; thời gian xe ưu tiên đi qua; số xung đột (hai luồng cắt nhau cùng xanh) phải bằng 0; thời gian phát hiện và xử lý sự cố; công bằng giữa các hướng. Tất cả so với baseline đèn chu kỳ cố định. |
| **E – Environment** | Mạng đường (nút giao, tuyến đường, làn), đèn tín hiệu và các pha, phương tiện thường và xe ưu tiên, sự cố (tai nạn, phong tỏa, xe đỗ trái phép). |
| **A – Actuators** | Đổi pha đèn, đặt thời lượng xanh cho từng pha, đưa luồng có xe ưu tiên vào pha đầu, gợi ý hoặc đổi tuyến cho xe, đánh dấu đoạn đường bị chặn, phát cảnh báo. |
| **S – Sensors** | Camera / vòng từ đếm số xe chờ và lưu lượng đến ở từng luồng; cảm biến vị trí, tốc độ xe (phát hiện xe đứng yên bất thường); bộ thu tín hiệu xe ưu tiên; trạng thái đèn hiện tại; thông tin đường bị phong tỏa (chỉ biết khi tới gần). |

**Tính chất môi trường**

| Tính chất | Kết luận | Lý do |
| --- | --- | --- |
| Quan sát được | Một phần | Camera có thể bị che hoặc hỏng; đường bị chặn ở xa chưa biết trước |
| Xác định | Ngẫu nhiên | Xe đến ngẫu nhiên, số xe qua được trong một pha không cố định |
| Số tác tử | Đa tác tử | Nhiều xe và nhiều nút giao cùng hoạt động |
| Theo tập / tuần tự | Tuần tự | Quyết định đèn hiện tại ảnh hưởng hàng đợi các chu kỳ sau |
| Tĩnh / động | Động | Xe vẫn đến trong lúc robot đang tính toán |
| Rời rạc / liên tục | Rời rạc | Mô phỏng chia theo bước thời gian, số xe là số nguyên |
| Đã biết / chưa biết | Biết một phần | Biết bản đồ nhưng không biết trước sự cố |

**Loại tác tử:** tác tử dựa trên độ hữu dụng (utility-based agent). Robot giữ mô hình trạng thái bên trong (hàng đợi, bản đồ, bảng H của LRTA\*) và chọn hành động làm giảm `waiting_time`. Vòng lặp cảm biến → quyết định → hành động nằm trong `core/agent.py`.

---

## 3. Nhóm thuật toán và các thuật toán được sử dụng

Nhóm có 3 thành viên nên mỗi nhóm thuật toán cài 3 thuật toán, tổng cộng 18 thuật toán.

| Nhóm | Thuật toán | Áp dụng vào đề tài | Điểm so sánh |
| --- | --- | --- | --- |
| 1. Tìm kiếm không thông tin | BFS, UCS, IDS | Tìm tuyến giữa hai nút giao | BFS qua ít nút giao nhất; UCS ngắn nhất theo chiều dài; IDS cho kết quả như BFS nhưng tốn ít bộ nhớ |
| 2. Tìm kiếm có thông tin | Greedy, A\*, RBFS | Tìm tuyến nhanh nhất cho xe cứu thương. g = thời gian đi × hệ số mật độ; h = khoảng cách đường chim bay / tốc độ tối đa toàn bản đồ | Greedy nhanh nhưng có thể đi vòng; A\* tối ưu; RBFS tối ưu với bộ nhớ tuyến tính |
| 3. Tìm kiếm cục bộ | Hill Climbing, Simulated Annealing, Local Beam | Tối ưu thời lượng xanh [g₁..g₄], chu kỳ C (60–150 giây) và thứ tự bật các pha; mỗi pha xanh 10–60 giây | Hill Climbing có thể kẹt cực trị địa phương; SA thoát được nhờ nhận nước đi xấu; Beam giữ k trạng thái |
| 4. Môi trường phức tạp | AND-OR search, Sensorless (belief state), LRTA\* | AND-OR: bật xanh có thể cho 1 hoặc 2 xe qua. Sensorless: camera hỏng, không biết luồng nào có xe. LRTA\*: xe đang chạy mới phát hiện đường bị chặn | Ba loại bất định: kết quả hành động, quan sát, bản đồ |
| 5. Bài toán thỏa mãn ràng buộc | Backtracking + Forward Checking (MRV), AC-3, Min-conflicts | Xếp 8 luồng vào các pha P1..P4: luồng cắt nhau không cùng pha, luồng có xe ưu tiên ở P1, xanh 10–60 giây, đỏ tối đa 105 giây, đủ xanh cho lưu lượng của từng luồng, tổng bằng chu kỳ | Số lần quay lui khi có / không có FC; AC-3 thu gọn miền trước khi tìm; Min-conflicts sửa nhanh lịch pha khi có xe ưu tiên |
| 6. Tìm kiếm đối kháng | Minimax, Alpha-Beta, Expectimax | MAX là robot chọn pha; MIN là luồng xe dồn vào hướng xấu nhất; Expectimax coi xe đến ngẫu nhiên | Alpha-Beta cùng kết quả Minimax nhưng duyệt ít nút hơn; Expectimax có thể chọn khác Minimax |

---

## 4. Testcase

Mọi test case chạy trên `map_small.json` (lưới 3×3) để đối chiếu với bản chạy tay. Mỗi test in bảng từng bước (frontier, giá trị, miền...) và so với kết quả mong đợi.

| Nhóm | Test case chính | Ca biên |
| --- | --- | --- |
| 1. Không thông tin | Tìm tuyến A → I bằng BFS, UCS, IDS; so số nút mở rộng và chi phí | Điểm đầu trùng điểm cuối; chặn hết đường tới I (không có lời giải) |
| 2. Có thông tin | Tuyến A → I khi cạnh D–E có mật độ cao: A\* và RBFS né, Greedy có thể không | Hai tuyến cùng chi phí, kiểm tra cách phá hòa; chứng minh h admissible |
| 3. Cục bộ | Một hướng đông gấp đôi hướng kia, so `waiting_time` của HC, SA, Beam với baseline | Lưu lượng 4 hướng bằng nhau (kết quả gần chia đều); có xe chờ sẵn thì đổi thứ tự pha; điểm xuất phát làm HC kẹt cực trị địa phương |
| 4. Môi trường phức tạp | AND-OR lập kế hoạch có điều kiện xả hết hàng đợi; Sensorless tìm chuỗi pha xả hết xe dù không quan sát; LRTA\* đổi tuyến khi cạnh E–F bị chặn lúc xe đã tới E | Bị chặn đến mức đích không tới được; ghi bảng H sau mỗi bước LRTA\* |
| 5. CSP | Xếp 8 luồng vào 4 pha, ghi miền sau mỗi bước FC; AC-3 trước khi tìm | Chỉ cho 3 pha hoặc lưu lượng quá tải (không có lời giải); xe ưu tiên xuất hiện, Min-conflicts sửa lịch |
| 6. Đối kháng | Cây sâu 3 tầng, mỗi nút ít nhất 3 nhánh; chỉ ra nhánh bị tỉa | So số nút Minimax và Alpha-Beta; trường hợp Expectimax chọn khác Minimax |

---

## 5. Phân chia công việc

| | Lê Huy Phát (24110118) | Mai Viết Thành (24110129) | Nguyễn Huỳnh Minh Tuyết (24110144) |
| --- | --- | --- | --- |
| **Chủ đề** | Tìm đường | Đèn tín hiệu | Tình huống bất thường |
| **Thuật toán** | Nhóm 1: BFS, UCS, IDS<br>Nhóm 6: Minimax, Alpha-Beta, Expectimax | Nhóm 3: Hill Climbing, SA, Local Beam<br>Nhóm 5: Backtracking + FC, AC-3, Min-conflicts | Nhóm 4: AND-OR, Sensorless, LRTA\*<br>Nhóm 2: Greedy, A\*, RBFS |
| **Phần dùng chung** | `graph.py`, dữ liệu bản đồ, `app.py`, `web/index.html` | `traffic_model.py` (`waiting_time`, baseline đèn cố định) | `events.py`, `simulator.py`, `agent.py` |
| **Báo cáo** | Tổng quan, kiến trúc hệ thống | Đạo đức AI, chương so sánh kết quả | PEAS và loại môi trường |

**Việc chung của cả nhóm:**

- Mỗi người viết phần thuật toán của mình trong báo cáo, kèm bảng chạy tay trên bản đồ 3×3, và test trong `tests/`.
- Giảng viên hỏi mọi thành viên về tất cả thuật toán, nên ai cũng phải chạy tay và giải thích được cả 18 thuật toán và code của cả nhóm.
- Buổi báo cáo gọi ngẫu nhiên 1 người trình bày, nên ai cũng phải trình bày được toàn bộ đồ án và thao tác demo.
- Học thuật toán nào trên lớp thì tích hợp ngay vào đồ án.
- Tự viết code, không dùng nguyên template (quy định trùng code dưới 40%).
