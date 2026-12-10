# TechStore Online

Website nằm riêng tại `D:\Project\TechStoreWeb`. API Flask dùng lại models/services của `..\DACN123\app` và cùng MongoDB từ `DACN123\.env`. Frontend dùng HTML/CSS/JavaScript, không cần Node để chạy.

## Chạy

1. Khởi động MongoDB hoặc bảo đảm MONGO_URI hiện có truy cập được.
2. Nếu chuyển máy, cài `..\venv\Scripts\python.exe -m pip install -r requirements.txt` và các dependency của app desktop.
3. Chạy `run.bat`, mở http://localhost:8080.
4. Mở app desktop như cũ, vào **Đơn online** để xử lý đơn. Bấm **Làm mới** để nhận trạng thái mới.

Khách tự đăng ký tài khoản trên website. Tài khoản khách hàng tách khỏi tài khoản nhân viên; không dùng admin để đăng nhập web.

## Ảnh và dữ liệu

Trong app: **Sản phẩm > Chọn ảnh > Cập nhật** (tối đa 3 ảnh). Website đọc trực tiếp ảnh trong `DACN123/assets/images`; dữ liệu cũ dạng chuỗi hoặc danh sách đều được hỗ trợ. Chưa có ảnh thật thì hiển thị ô thay thế, không tự gán ảnh sai sản phẩm.

Đơn online lưu tại `orders`, thêm `channel`, `customer_id`, `payment_method`, `payment_status`, `shipping_address`, `carrier`, `tracking_code`. Collection `customer_accounts` giữ mật khẩu PBKDF2 có salt; `web_sessions` giữ hash của token có hạn sử dụng. Không thay database hiện có. Migration desktop chỉ bổ sung trường thiếu.

## Thanh toán và giao hàng

Website hỗ trợ COD và **QR chuyển khoản minh họa**, không cần đăng ký merchant hoặc cấu hình ngân hàng. QR được tạo offline trên server, chứa tên ngân hàng giả, tài khoản `DEMO-000123456789`, số tiền của đơn (gồm phí giao hàng) và nội dung `TECHSTORE <mã đơn>`. Đây là QR văn bản để camera đọc thông tin mẫu, không phải VietQR thanh toán thật. Trang thanh toán ghi rõ dữ liệu demo và có nút sao chép nội dung.

Mã chỉ được xem bởi chủ đơn đang chờ thanh toán; quét hoặc tải ảnh không tự xác nhận đã thanh toán. App ghi nhận `payment_demo` cho đơn mới dùng QR, nhân viên có thể xác nhận thanh toán mô phỏng để chạy luồng đồ án. COD vẫn hoạt động như trước. Phần POS cấu hình chuyển khoản hiện có không thay đổi.

Luồng: Chờ xác nhận > Đã xác nhận > Đang giao > Hoàn tất. Chuyển khoản phải nhận đủ tiền trước khi giao; COD phải xác nhận thu đủ tiền trước khi hoàn tất. Nhập đơn vị vận chuyển và mã vận đơn trước khi giao. Vận chuyển được cập nhật thủ công, chưa tích hợp API hãng vận chuyển. Phí giao hàng theo lựa chọn: GHN 30.000đ, GHTK 25.000đ, Viettel Post 35.000đ. Đây là mức phí cấu hình của cửa hàng trong `DACN123/app/services/shipping_service.py`, không phải báo giá trực tiếp từ hãng.

Tồn kho được giữ ngay khi đặt. Hủy trước khi giao hoàn kho một lần; đơn đã trả tiền chuyển sang chờ hoàn tiền để nhân viên xử lý thực tế và xác nhận trong app. Doanh thu hàng hóa chỉ tính đơn hoàn tất và loại phí giao hàng thu hộ; phí này có dòng riêng trong báo cáo Excel. Hồ sơ khách hàng mua hàng được cập nhật khi đơn hoàn tất.

## Kiểm thử

`..\venv\Scripts\python.exe -m pip install mongomock`

`..\venv\Scripts\python.exe test_commerce.py`

Tests dùng MongoDB giả lập riêng, không ghi dữ liệu kinh doanh. Kiểm tra thêm bằng giao diện với database thực trước khi demo.

## Triển khai

Mặc định chỉ nghe `127.0.0.1:8080`. Để phục vụ Internet cần máy chủ chạy API, HTTPS/reverse proxy, `COOKIE_SECURE=1`, cấu hình MongoDB riêng và sao lưu. Chưa publish website ra Internet.

Giới hạn kế thừa: app hỗ trợ MongoDB standalone nên ghi đơn/hoàn kho qua nhiều thao tác có bù trừ, chưa có transaction liên collection. Lỗi dừng tiến trình hoặc đứt kết nối đúng giữa các thao tác có thể cần đối soát kho. Khi triển khai thực tế nên dùng replica set và transaction, tích hợp webhook ngân hàng và API vận chuyển.


## Bản nâng cấp giao diện và quản trị

- Trang chủ: menu danh mục, banner tự chuyển mỗi 6 giây, các nhóm 5 sản phẩm chuyển mỗi 8 giây; có nút chuyển và tạm dừng. Dừng khi rê chuột, focus hoặc bật giảm chuyển động. Khối không có sản phẩm được ẩn.
- Trang riêng: `/products`, `/categories/<tên>`, `/product/<id>`, `/offers`, `/bestsellers`, `/cart`, `/checkout`, `/login`, `/register`, `/account`, `/orders`, `/orders/<id>`.
- Tìm kiếm, lọc khoảng giá/còn hàng, sắp xếp và phân trang. Giỏ hàng lưu trên thiết bị; đăng nhập giữ qua cookie HttpOnly.
- Tài khoản: sửa họ tên/điện thoại, đổi mật khẩu (thu hồi các phiên), xem lịch sử đơn, xem QR và hủy trước khi giao.
- Trang hỗ trợ: giới thiệu, mua hàng, giao nhận/thanh toán, bảo hành/đổi trả và thông tin bảo mật. Cửa hàng cần hoàn thiện các điều kiện kinh doanh thực tế trước khi mở bán công khai.
- Bố cục tham khảo TTG Shop (https://ttgshop.vn/); sử dụng thương hiệu, nội dung và đồ họa TechStore riêng.

### Cập nhật sản phẩm trong app

Màn Sản phẩm có 3 tab: **Thông tin & giá**, **Bán online**, **Hình ảnh**.

Trong Bán online, nhập giá niêm yết, thương hiệu, bảo hành và thông số theo từng dòng `RAM: 16GB`. Giá bán là giá thanh toán; giá niêm yết cao hơn giá bán mới xuất hiện tại mục ưu đãi. Có thể ẩn riêng trên website hoặc đánh dấu nổi bật. Nút xem website mở đúng trang chi tiết. Không tự tạo giá giảm hay số lượt bán giả. Sản phẩm bán chạy dựa trên số lượng đơn hoàn tất trừ hàng đã trả. Sản phẩm thiếu ảnh dùng ảnh minh họa có ghi nhãn; thêm ảnh thật qua tab Hình ảnh.

### Địa chỉ qua API

API nguồn: https://provinces.open-api.vn/ . Server chỉ gửi mã tỉnh/huyện đến dịch vụ, có timeout 8 giây và cache 24 giờ. Không gửi tên khách, số điện thoại hay địa chỉ đường.

- Mặc định dữ liệu **v2 sau 07/2025**, tỉnh/thành phố và phường/xã.
- Khách có thể chọn **v1 trước 07/2025**, gồm tỉnh–huyện–xã theo yêu cầu.
- Server xác minh phường/xã thuộc tỉnh/huyện đã chọn, không tin tên và phí từ trình duyệt. API lỗi sẽ báo tải lại, không tự ghi địa chỉ sai.

### Đơn hàng trong app

Màn Đơn online có tìm theo mã/khách/điện thoại/vận đơn, lọc trạng thái đơn và thanh toán, số lượng chờ xử lý, xuất Excel. Chi tiết chia tab khách hàng/sản phẩm, thanh toán/vận chuyển và lịch sử. Lưu ghi chú nội bộ (không gửi ra API khách), đơn vị giao hàng, mã vận đơn, đối soát và xuất PDF. Đơn hoàn tất/đã hủy không cho đảo trạng thái.

QR demo trên website được xác nhận mô phỏng thủ công. Vận chuyển chưa gọi API tạo vận đơn tự động; quản trị nhập mã vận đơn sau khi bàn giao. Server tự tính phí, cộng vào tổng thanh toán/PDF và lưu cùng đơn; hoàn trả sản phẩm không hoàn nhầm phần phí giao hàng.

### Khuyến mãi, vận chuyển và chatbot

- Tab **Khuyến mãi** trong app: tạo/sửa/bật/tắt chương trình giảm theo phần trăm hoặc số tiền; chọn danh mục, sản phẩm và thời gian hiệu lực. Website lấy ưu đãi tốt nhất, không cộng dồn. Giá được tính lại trên server khi đặt hàng và lưu vào đơn; sửa chương trình không đổi đơn cũ. Khuyến mãi này áp dụng cho bán online.
- Tab **Đơn online** xác nhận đơn; tab **Vận chuyển** chỉ nhận đơn đã xác nhận, đang giao và hoàn tất. Tại đây nhập vận đơn, cập nhật giao hàng và đối soát thanh toán. Lưu các mốc xác nhận, gửi hàng, giao thành công.
- Chatbot nổi ở góc dưới phải dùng cùng `GEMINI_API_KEY` và `GEMINI_MODEL` trong `.env` của app admin. Chỉ gửi danh mục công khai và hội thoại khách tới Gemini, không sử dụng dữ liệu quản trị/RAG nội bộ. Có giới hạn lượt gọi, timeout và trả lời bằng danh mục khi dịch vụ AI lỗi. Khóa API không gửi xuống trình duyệt.

### Dữ liệu demo và ảnh

Đã bổ sung ảnh sản phẩm thật cho 31 sản phẩm cũ và thêm 23 sản phẩm mẫu: tổng cộng 54 sản phẩm, 110 ảnh. Ảnh lưu tại `DACN123/assets/images/catalog`; nguồn được ghi trong `tools/image-sources.json`, `tools/new-products-manifest.json` và trường dữ liệu sản phẩm. Giá/tồn kho của 23 sản phẩm mới là dữ liệu minh họa cho đồ án, không phải giá thị trường đã xác minh.

Trên bản cài mới, chạy `python DACN123/seed_data.py --force` từ thư mục gốc repo để nhập toàn bộ 54 sản phẩm, ảnh, nội dung chi tiết, chương trình ưu đãi và đánh giá. Seed kiểm tra đủ ảnh và manifest trước khi thay thế dữ liệu; không cần chạy các script bên dưới. Chỉ dùng `--force` với database phát triển hoặc database mới.

Ba chương trình mẫu giảm 10% tai nghe, 12% phụ kiện và 5% laptop có hiệu lực 30 ngày kể từ khi nhập. Có thể chỉnh hoặc tắt trong app. Script `tools/expand_catalog.py --apply` thêm theo SKU, tránh trùng và sao lưu sản phẩm/danh mục/khuyến mãi trước khi ghi vào `DACN123/data/backups`.

Bộ kiểm thử hiện có 23 trường hợp, gồm giá khuyến mãi, hạn hiệu lực, giá lưu trên đơn, lịch sử vận chuyển và giới hạn dữ liệu gửi chatbot. Kiểm tra bổ sung đã mở được form khuyến mãi và hàng chờ vận chuyển bằng Tkinter với database giả lập.

### Banner chương trình và nội dung sản phẩm

Banner trang chủ lấy trực tiếp tên, mức giảm và hạn kết thúc của chương trình đang áp dụng; sử dụng ảnh sản phẩm trong chương trình. Đổi hoặc tắt chương trình trong app sẽ cập nhật banner khi tải lại web. Trang `/offers` chia từng chương trình với banner và nhóm sản phẩm riêng; `/offers?campaign=<id>` mở chương trình được chọn. Sản phẩm được xếp theo ưu đãi tốt nhất đang áp dụng, không hiển thị chương trình rỗng. Nếu hết ưu đãi, trang chủ dùng banner khám phá sản phẩm.

Thêm hiệu ứng xuất hiện khi cuộn, ảnh banner chuyển động nhẹ và hiệu ứng rê chuột. Tôn trọng cài đặt giảm chuyển động của thiết bị và giữ nút tạm dừng banner.

54 sản phẩm đã được bổ sung mô tả, thương hiệu và thông số; nguồn nằm trong `tools/content-manifest.json`, `tools/spec-cache` và liên kết cuối bảng thông số trên trang chi tiết. Với dữ liệu mẫu không xác định đời máy hoặc cấu hình, chỉ ghi đặc tính đã biết và nêu rõ phần cần xác nhận; không suy đoán CPU, RAM hoặc công suất. Thông số laptop tham khảo có ghi rõ cấu hình nguồn trong mô tả. Script `tools/enrich_content.py --apply` sao lưu dữ liệu trước khi cập nhật, không đổi giá hoặc tồn kho.

Kiểm tra phần dựng banner và lọc chương trình: `node test_campaigns.cjs`. Thanh menu app đã sửa nền theo theme, neo nội dung lên đầu và cuộn theo chiều cao cửa sổ; cuộn chuột không ghi đè handler của các màn khác.

### Tìm kiếm, bảo hành và đánh giá

- Ô tìm kiếm gợi ý tối đa 6 sản phẩm theo tên, SKU, thương hiệu hoặc danh mục; hỗ trợ gõ không dấu, phím lên/xuống và Escape. Nút ưu đãi dùng chữ đỏ, nền hồng nhạt và icon tia sét. Banner dùng bố cục nhiều ảnh sản phẩm, nhãn giảm giá và liên kết tới từng sản phẩm.
- `/help/warranty` có biểu mẫu bảo hành/đổi trả/tư vấn, yêu cầu đăng nhập; lưu MongoDB và hiển thị lịch sử, trạng thái, phản hồi riêng cho khách. Tối đa 5 yêu cầu mỗi ngày; mã đơn online phải thuộc tài khoản gửi. Hóa đơn mua trực tiếp có thể ghi trong mô tả để nhân viên kiểm tra.
- Mở app → **Chăm sóc KH** để xử lý yêu cầu và phản hồi. Admin chọn **Thông tin liên hệ trên website** để nhập điện thoại, email, địa chỉ thật; mặc định không tạo thông tin liên hệ giả. Có thể dùng `SHOP_PHONE`, `SHOP_EMAIL`, `SHOP_ADDRESS` trong `.env` làm cấu hình dự phòng.
- Trang chi tiết có đánh giá sao và nhận xét. Mỗi tài khoản có một đánh giá mỗi sản phẩm, có thể cập nhật; nhãn đã mua chỉ khi có đơn hoàn tất. App cho phép ẩn/hiện đánh giá. Nội dung được hiển thị như văn bản, không thực thi HTML.
- Đã thêm 162 đánh giá **minh họa** (3 mỗi sản phẩm) bằng `tools/seed_reviews.py`; chạy lại không nhân đôi. Dữ liệu này có nhãn rõ ràng và không tính vào điểm đánh giá khách hàng. Bộ kiểm thử hiện có 25 trường hợp.


### Thay cổng thanh toán bằng QR demo

Đã gỡ các lựa chọn, endpoint và module VNPay/ZaloPay. Không cần ngrok, merchant key hoặc HTTPS công khai để demo QR. Tài liệu kích hoạt cổng trước đây không còn áp dụng. Dữ liệu đơn cũ được giữ nguyên.

Ảnh mẫu: `static/assets/demo-transfer-qr.png`, số tiền 1.250.000đ, nội dung `TECHSTORE DH-DEMO-001`. QR thực tế được tạo theo từng đơn, không dùng chung nội dung mẫu. Cài dependency bằng `pip install -r requirements.txt` nếu cần.

### Nội dung bản trình diễn

Giao diện bản đồ án đã bỏ các nhãn demo/minh họa ở đánh giá, mô tả và QR. Dữ liệu dựng sẵn vẫn giữ cờ `sample_data`/`payment_demo` trong database để truy vết; không phải phản hồi khách hàng thực tế. Điểm hiển thị dùng `display_average` và `display_count` cho toàn bộ đánh giá đang hiện; thống kê `average`/`count` vẫn tách đánh giá phát sinh từ tài khoản người dùng. Không tự gắn nhãn đã mua cho dữ liệu dựng sẵn.

QR chứa văn bản thông tin chuyển khoản, tài khoản `TS-000123456789` thuộc ngân hàng hư cấu TechStore Bank; không phải mã thanh toán ngân hàng. Đổi nội dung giao diện không tạo tích hợp ngân hàng hoặc xác minh nhận tiền. Các hướng dẫn về nhãn demo ở những mục trước phản ánh phiên bản cũ.
