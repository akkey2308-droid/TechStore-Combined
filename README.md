# TechStore – ứng dụng quản lý và website bán hàng

Repo này chứa hai thư mục ngang cấp:

- `DACN123`: ứng dụng desktop Tkinter và các dịch vụ nghiệp vụ.
- `TechStoreWeb`: website Flask, giao diện khách hàng và kiểm thử.

Website dùng lại `DACN123/app` và cùng cơ sở dữ liệu MongoDB. Giữ nguyên cấu trúc hai thư mục khi clone. Xem `README.md` trong từng thư mục để cài đặt và chạy.

Tạo `DACN123/.env` từ `DACN123/.env.example`, rồi điền cấu hình riêng. Dữ liệu chạy, ảnh khuôn mặt, phiên đăng nhập và khóa API không nằm trong repo.

Trên máy mới, sau khi cài MongoDB và các thư viện Python, chạy `python DACN123/seed_data.py --force` từ thư mục repo để tạo dữ liệu phát triển đầy đủ. Seed dùng các manifest và ảnh sản phẩm đã lưu trong repo; không cần tải ảnh từ mạng. Lệnh `--force` thay thế dữ liệu nghiệp vụ đang có trong database đã cấu hình, nên chỉ dùng cho database phát triển hoặc database mới.
