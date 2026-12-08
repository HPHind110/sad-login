# UC-01 · Đăng nhập

Ứng dụng minh họa ca sử dụng Đăng nhập của môn Phân tích thiết kế hệ thống. Tài khoản công khai dùng để trình diễn là **demo** với mật khẩu **demo123**.

## Chạy trên Windows PowerShell

Giải nén toàn bộ dự án, mở PowerShell tại thư mục chứa `main.py`. Bộ phiên bản đã kiểm thử dùng Python 3.13.15 trên Windows và SQLite 3.50.4 tích hợp trong Python. FastAPI và Starlette ở các phiên bản đã ghim yêu cầu Python từ 3.11. Nếu lệnh `python` trỏ đến bản khác, dùng đường dẫn đầy đủ đến Python 3.13 để tạo môi trường.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Mở **http://127.0.0.1:8000/login**. Nhấn Ctrl+C để dừng. Các lệnh gọi trực tiếp Python trong venv nên dùng được cả khi PowerShell chặn script kích hoạt. Để chỉ chạy ứng dụng, cài `requirements.txt`. Các phiên bản trực tiếp được ghim theo lần chạy thực tế. Trong môi trường thực hiện bài, PyPI bị chặn DNS nên lần chạy dùng các gói có sẵn trên máy cùng mã nguồn chính thức itsdangerous 2.2.0 và python-multipart 0.0.20. Lệnh cài mới từ PyPI cần kết nối mạng và chưa được kiểm chứng trong môi trường này.

## Từ mô hình đến mã nguồn

| Lớp thiết kế (Hình 4.1) | Trách nhiệm trong main.py |
|---|---|
| LoginUI | Đọc login.html, escape thông báo và trả HTMLResponse. |
| LoginController | Hiển thị form, kiểm tra đầu vào, gọi dịch vụ, tạo phiên, bảo vệ trang chính. |
| AuthService | Tra tài khoản, chọn hash thật hoặc dummy_hash, chỉ trả User khi có tài khoản và mật khẩu đúng. |
| UserRepository | Khởi tạo bảng, bổ sung demo nếu thiếu, tra cứu theo tham số SQL và đóng kết nối. |
| User | Dataclass chứa id, username, password_hash, tương ứng một hàng trong users. |
| PasswordHasher | Sinh salt và hash, kiểm tra định dạng rồi so sánh digest bằng compare_digest. |

Ở mức phân tích, LoginControl được cụ thể hóa chủ yếu thành LoginController, AuthService và PasswordHasher. UserDirectory được cụ thể hóa thành UserRepository. Tab 06 của V3 liên kết các lớp thành trình tự HTTP; các tab 06a, 06b, 06c thể hiện từng luồng. Tab 07 tương ứng với schema.sql.

| Yêu cầu HTTP | Kết quả quan sát được |
|---|---|
| GET /login, chưa có phiên | 200, form tiếng Việt, mật khẩu được che. |
| POST /login, thiếu trường hoặc username chỉ có khoảng trắng | 400, “Vui lòng nhập đầy đủ thông tin.” Có thể nhập lại ngay. |
| POST /login, sai mật khẩu hoặc tài khoản không tồn tại | 401, “Tên đăng nhập hoặc mật khẩu không chính xác.” |
| POST /login, đúng thông tin | Xóa nội dung phiên cũ, ghi user_id, trả cookie đã ký và 303 đến /home. |
| GET /home | Có phiên hợp lệ trả 200; thiếu phiên hoặc chữ ký sai trả 303 đến /login. |
| GET hoặc POST /login khi đã đăng nhập | 303 đến /home. Đây là cách xử lý ngoài tiền điều kiện UC-01. |

Tên đăng nhập được so khớp nguyên văn sau bước kiểm tra trống. Mật khẩu được giữ nguyên cả khoảng trắng. Form cho phép gửi thiếu để trình diễn A1. Để thử lại các luồng từ đầu, đóng toàn bộ cửa sổ ẩn danh rồi mở cửa sổ ẩn danh mới, hoặc xóa cookie `session` của địa chỉ ứng dụng.

## Dữ liệu và phiên

Khi Uvicorn khởi động, repository chạy schema.sql và tạo users.db cạnh main.py. Khởi động lại giữ nguyên tài khoản đã có. Để dùng DB khác, đặt biến môi trường LOGIN_DB_PATH thành đường dẫn tệp trong một thư mục đã tồn tại. Test dùng DB tạm biệt lập.

V3 quy định salt và hash nằm trong cùng trường TEXT. Chương trình chọn PBKDF2-HMAC-SHA256, 600.000 vòng, salt ngẫu nhiên 16 byte, digest 32 byte. Chuỗi lưu gồm tên thuật toán, số vòng, salt hex và digest hex, ngăn bằng dấu $. Khi username không tồn tại, dịch vụ vẫn kiểm tra mật khẩu với dummy_hash cùng cấu hình.

SessionMiddleware ký cookie chỉ chứa user_id. Nội dung cookie có thể đọc được. HttpOnly và SameSite=Lax luôn bật. Đặt SESSION_HTTPS_ONLY=1 khi phục vụ qua HTTPS; mặc định cho phép HTTP trên localhost. SESSION_SECRET có thể cấp qua môi trường. Khi bỏ trống, ứng dụng sinh khóa mới mỗi lần khởi động, vì vậy phiên cũ mất hiệu lực. Bản minh họa chạy một tiến trình, dùng tài khoản công khai. HTTPS, phòng vệ CSRF chuyên biệt, giới hạn số lần thử và quản lý khóa cho môi trường vận hành nằm ngoài phạm vi đã kiểm thử.

## Tệp và minh chứng

| Đường dẫn | Nội dung |
|---|---|
| main.py, login.html, schema.sql | Sáu lớp, định tuyến, form HTML/CSS và lược đồ. |
| requirements.txt, requirements-dev.txt | Gói chạy và gói kiểm thử. |
| tests/test_login.py | TC-01–TC-10 cùng các biến thể biên. |
| docs/ | Mô hình UML được duyệt trong Login_Model_v3.drawio. Báo cáo Word được lưu riêng. |
| screenshots/ | Bốn ảnh ứng dụng và một ảnh kết quả SQL thực. |
| artifacts/test-results.md | Bảng truy vết, kết quả và nội dung dùng cho chương 5–7. |
| artifacts/pytest.txt, artifacts/pytest-cases.txt | Đầu ra pytest tổng hợp và từng trường hợp. |
| artifacts/smoke.txt, artifacts/uvicorn.txt, artifacts/browser.txt | Kiểm tra qua TestClient, HTTP qua Uvicorn và nhật ký trình duyệt. |
| artifacts/database.txt | DDL và dữ liệu đọc trực tiếp từ SQLite của lần trình diễn. |

Để tái hiện ảnh, dùng các dữ liệu trong bảng kiểm thử. Với ảnh CSDL, mở users.db bằng công cụ SQLite, xem DDL của users và chạy `SELECT id, username, password_hash FROM users;`. Salt ngẫu nhiên nên hash hiển thị ở lần tạo DB mới sẽ khác.
