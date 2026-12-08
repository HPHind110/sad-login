# Kết quả thực hiện UC-01

## Chương 5 · Cài đặt và chạy minh họa

Ứng dụng chạy bằng Python 3.13.15, FastAPI 0.162.6, Uvicorn 0.54.0, SQLite 3.50.4 và HTML/CSS. main.py hiện thực sáu lớp ở Hình 4.1. LoginController nhận yêu cầu từ form do LoginUI hiển thị. AuthService lấy User qua UserRepository và gọi PasswordHasher trước khi trả kết quả. LoginController quyết định trả form lỗi hay thiết lập phiên rồi chuyển đến trang chính. schema.sql hiện thực ba cột ở Hình 4.3. Bảng cấu trúc tệp, trách nhiệm từng lớp, route và lệnh chạy nằm trong README.md.

Edge 158.0.4370.61 đã chạy với ngữ cảnh trình duyệt riêng cho từng ảnh. Nhật ký HTTP thực từ Uvicorn nằm trong browser.txt. Các đường dẫn ảnh trong bảng bên dưới tính từ thư mục screenshots/ ở gốc dự án. Ảnh 05 chụp Edge đang mở bản xuất truy vấn database.txt đọc từ chính cơ sở dữ liệu dùng để chạy demo.

## Chương 6 · Kiểm thử

Lệnh `python -m pytest -q` chạy bằng Python trong venv: **25 đạt, 0 lỗi, 0 bỏ qua**, 25,78 giây. Lần chạy chi tiết bằng `python -m pytest -v tests/test_login.py` cũng đạt 25/25. Cả hai lần có một cảnh báo thư viện về việc Starlette sẽ dừng hỗ trợ httpx trong TestClient. Mỗi tình huống HTTP bắt đầu bằng client mới và DB tạm. Các bước nhập lại hoặc làm mới dùng cùng client để kiểm tra phiên.

| Mã / yêu cầu | Đầu vào | Mong đợi | Thực tế | Minh chứng |
|---|---|---|---|---|
| TC-01 · Basic · FR-03/04/06 | demo / demo123 | 303 /home, cookie ký, trang chính 200 | Đạt; xác minh chữ ký và nội dung chỉ có user_id | pytest-cases.txt, browser.txt, 02-LoginSuccess.png |
| TC-02a/b · A2 · FR-03/05, NFR-03/05 | demo / wrong123; absent / demo123 | Cùng lỗi 401, từ chối /home | Đạt cả hai; cùng nội dung HTML, client chưa có phiên | pytest-cases.txt, 03-InvalidPassword.png |
| TC-02 · A2 nội bộ | Không tìm thấy User; mock verify trả True hoặc False | Gọi verify với dummy_hash, luôn trả None | Đạt cả hai | pytest-cases.txt |
| TC-03a/b/c · A1 · FR-02/05, NFR-05 | Thiếu hoặc rỗng username, password, cả hai; tên chỉ chứa dấu cách | 400, báo nhập đầy đủ, bỏ qua AuthService | Đạt 7 biến thể; /home chuyển lại /login | pytest-cases.txt, 04-EmptyInput.png |
| TC-04 · FR-04 | GET /home, chưa có phiên | 303 /login | Đạt | pytest-cases.txt |
| TC-05 · FR-06 | Cùng cookie, GET /home hai lần; mở hoặc gửi lại /login | /home luôn 200; /login chuyển về /home | Đạt | pytest-cases.txt |
| TC-06 · Hình 4.3 · NFR-01 | Khởi tạo hai lần; chèn trùng/NULL; so hai salt; thử mật khẩu đúng/sai, hash hỏng | Ràng buộc có hiệu lực; giữ bản ghi; hash có salt; hash hỏng bị từ chối | Đạt; đối chiếu cả kiểu cột, PK và AUTOINCREMENT | pytest-cases.txt, database.txt, 05-Database.png |
| TC-07 · FR-01, NFR-02 | GET /login | 200, nhãn gắn với ô nhập, form POST và type=password | Đạt; kiểm tra thêm escape HTML | pytest-cases.txt, 01-LoginForm.png |
| TC-08 · FR-03/04 | Username chứa dấu nháy đơn và dấu chú thích SQL | Được tra cứu như một giá trị, trả 401, /home bị chặn | Đạt; đối chiếu truy vấn có placeholder | pytest-cases.txt, main.py |
| TC-09 · A1/A2 → Basic · FR-02/03/04/05 | Bỏ trống hoặc sai mật khẩu, sau đó nhập đúng | Thử lại trên cùng client, 303 rồi /home 200 | Đạt từ cả hai nhánh | pytest-cases.txt |
| TC-10 · FR-04/06 | Sửa một ký tự chữ ký cookie hợp lệ | /home trả 303 /login | Đạt | pytest-cases.txt |
| Biên · FR-02/03 | Mật khẩu có dấu cách ở hai đầu hoặc chỉ có một dấu cách | Xử lý nguyên văn, trả 401 | Đạt | pytest-cases.txt |

**Quan sát giao diện (NFR-04).** Đã xem bốn ảnh trình duyệt ở kích thước 1120 × 700. Hai nhãn ở ngay trên ô nhập, nút gửi có tên rõ ràng, cả hai lỗi xuất hiện phía trên form và vẫn còn nút để thử lại. Trang chính hiển thị “Đăng nhập thành công.” Chưa thực hiện khảo sát người dùng, kiểm tra bằng trình đọc màn hình hoặc kiểm tra trên thiết bị di động thật.

**Đối chiếu độc lập.** smoke.txt ghi ba lượt gọi qua TestClient. uvicorn.txt ghi GET /login qua kết nối HTTP thật. browser.txt ghi trình duyệt gửi form đến Uvicorn và nhận đúng 303 → 200, 401, 400. GET /favicon.ico trả 404 do trình duyệt tự yêu cầu biểu tượng; các URL của UC-01 đều có kết quả như bảng trên.

## Chương 7 · Kết luận

Ba luồng ở Hình 4.2a–c đã chạy được từ biểu mẫu đến phản hồi HTTP. Khi thiếu dữ liệu, bộ điều khiển trả lỗi trước bước xác thực. Khi sai thông tin, người dùng có thể nhập lại mà vẫn chưa truy cập được trang chính. Khi đăng nhập đúng, phiên đã ký cho phép tải lại trang chính. Các kiểm tra bao phủ FR-01–06 và cung cấp bằng chứng cho NFR-01, 02, 03, 05. NFR-04 có quan sát giao diện ở phạm vi nêu trên.

V3 quy định lưu salt kèm hash. Triển khai cụ thể chọn PBKDF2-HMAC-SHA256 600.000 vòng với salt ngẫu nhiên 16 byte. Redirect người đã đăng nhập về /home là quyết định ngoài tiền điều kiện UC-01. Chưa đánh giá tải, HTTPS thực tế, CSRF hoặc giới hạn số lần thử.

**Hoàn thiện bản Word.** Điền 5.1–5.2 bằng phần công nghệ và cấu trúc trong README. Chèn ảnh 01–04 tại 5.3 và ảnh 05 khi mô tả dữ liệu. Điền cột thực tế của TC-01–03 trong Bảng 6.1, thêm các ca còn lại nếu cần, rồi đưa kết luận trên vào chương 7. Giữ nguyên bản duyệt chương 1–4.
