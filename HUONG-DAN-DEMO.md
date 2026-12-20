# Demo ảnh trường và logo HUST

Giải nén toàn bộ gói rồi mở start-demo.cmd. Cần Python 3.10 trở lên, NumPy và Pillow. Nếu thiếu thư viện, trình khởi chạy thử cài bằng pip. Giữ cửa sổ lệnh mở trong lúc trình diễn. Nhấn Ctrl+C để dừng. Máy chủ chỉ nghe trên 127.0.0.1.

1. Giữ ảnh trường, logo HUST, 64 px và DCT-QIM. Nhấn Tạo chuỗi bit. Theo dõi bit 153 mặc định hoặc bấm lên một điểm logo. Mức xám 57 nhỏ hơn 128 nên điểm này là màu đen, tức bit 0.
2. Bấm Nhúng vào ảnh. Khung vàng đánh dấu khối DCT. Hệ số đích −16 là 8 nhân −2. Chỉ số chẵn biểu diễn 0. Bản đồ sai khác phóng đại 32 lần, không phải ảnh gửi đi.
3. Bấm Trích xuất từ PNG. Hệ số −15,9032 chia 8 làm tròn thành −2. Bit 153 đúng, nhưng toàn ảnh vẫn sai 4 bit trên 4096. Chỉ kết luận chính xác nếu BER bằng 0.
4. Nhấn Nén ảnh nhúng ở JPEG 75 rồi Đọc lại từ JPEG. Hệ số −20,122 cho chỉ số −3, lẻ nên đọc nhầm thành 1. PNG sai 4 bit, JPEG làm sai thêm 128 và sửa tình cờ 1 bit. Tổng 131 bit sai. Dùng nút Lỗi mới do JPEG, Tìm bit đúng và Tìm bit sai để đối chiếu. Đổi mức nén và bấm Nén lại từ ảnh nhúng để thử kênh khác.
5. Chọn So sánh benchmark để đo cùng ảnh với các thuật toán khác và xuất CSV. Benchmark riêng trên thanh tiêu đề mở trang độc lập dùng ảnh mặc định.
6. F5 tùy chọn cần Node.js, npm và f5stegojs 0.1.2. Chạy setup-f5.cmd khi có mạng rồi mở lại dashboard. Nếu đã có CLI, có thể đặt biến F5_CLI thành đường dẫn tuyệt đối tới bin/f5stego. F5 dùng JPEG 95 và thời gian gồm cả tiến trình Node. Bảng capacity.csv thuộc bộ ảnh mẫu riêng.

Chạy python dashboard.py --export để tạo lại demo-results với ảnh mặc định. Lệnh ghi đè các tệp cùng tên trong thư mục này. Giao diện web chạy trong bộ nhớ, không sửa các kết quả cũ.

Khi có đủ phụ thuộc của benchmark.py, dashboard dùng hàm transform_channel gốc. Nếu thiếu, dashboard dùng NumPy. Phiên đo trong báo cáo dùng NumPy. So sánh với metric-run cho thấy 33/36 ảnh QIM khớp từng pixel. Ba ảnh DCT khác 48–96 pixel trên 262.144 pixel (camera 0,005 và 0,020 bpp, brick 0,020 bpp). Giữ cùng bộ thư viện để tái lập. Thời gian là trung vị 5 lượt, phụ thuộc máy. JPEG q=0 trong CSV biểu thị giữ nguyên.
