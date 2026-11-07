# Build và phát hành ROM

## Đầu vào và source

1. Đọc script và manifest thực tế của dự án, bao gồm chỉ dẫn khôi phục; xác định ROM gốc và biến thể F/N trước khi sửa. Kiểm đủ dung lượng và RAM cho cả giải nén, image, ZIP tạm và bản cũ được giữ lại.
2. Ghi model, build donor/target, hash firmware, commit, patch, config, compiler, kernel, DTB, ramdisk, key công khai và output. Nêu input còn thiếu và cách lấy lại; không lộ khóa riêng hay thông tin đăng nhập.
3. Dùng workspace/output riêng, không ghi đè artifact hoặc source người dùng. Bảo toàn hành vi rollback và tránh thay đổi ngoài scope. Xem việc port kernel và HAL là bài toán tương thích riêng, không suy đoán từ tên thiết bị.

## Payload và cài đặt

- Gói ROM chỉ chứa các image/payload chung đã được audit. Không clone hay đưa vào bản phát hành `/data`, userdata, metadata cá nhân, EFS, persist, NV/modem calibration, FRP, RPMB, secure storage hoặc keystore của máy dev. Format USERDATA/CACHE là thao tác riêng có tính phá hủy; chỉ thực hiện theo phạm vi người dùng đã cho phép.
- Không tự thay modem, bootloader, phân vùng hiệu chuẩn hoặc layout. Nếu cài đặt cần repartition hay format, mô tả chính xác thứ tự và đối chiếu model, geometry, recovery, dung lượng, hash, log cùng đường hoàn nguyên trước khi ghi.
- Khóa đúng biến thể bằng bằng chứng phần cứng từ bootloader/recovery và xác thực lại sau reboot recovery. Với ROM universal F/N, test lựa chọn payload và cài riêng trên từng biến thể; không gán trạng thái PASS chung khi chỉ thử một máy.
- Ưu tiên cài một bước qua TWRP, không Aroma khi người dùng muốn. Kiểm `updater-script` và helper thực tế, xác định format và repartition trước khi chạy. Hash cục bộ chỉ chứng minh nhận dạng file, không chứng minh nguồn hay độ an toàn của updater bên ngoài.
- Với ZIP lớn, phân biệt giới hạn FAT32 từng file, ZIP32/ZIP64 của recovery và giới hạn RAM/dung lượng. Chia file để truyền rồi ghép lại không biến ZIP64 thành ZIP32. Xác minh entry, offset, size, CRC, chữ ký và thử chính recovery mục tiêu; không suy từ kích thước một ZIP khác từng cài được.
- Khi updater còn giữ ZIP trên USERDATA, một bước unmount/format DATA có thể thất bại. Chỉ resume bước cuối khi đã xác minh gói, thứ tự, mã thoát, log và helper chính xác; không tự chạy lại toàn bộ updater hoặc xóa file staging sau lỗi mơ hồ. Có thể cần storage ngoài hoặc quy trình preformatted riêng.

## Release gate

Xác minh hash, chữ ký theo key dự kiến, layout payload, giới hạn ZIP, filesystem, assert model, SELinux context và danh sách phân vùng thực sự bị ghi. Không tự gọi bản đã qua kiểm tĩnh là đã boot hay production. Khi ký bằng testkey hoặc không có bản sao private OTA key, nêu hệ quả cho update cùng chữ ký. Ghi đường dẫn, kích thước, SHA-256, model, điều kiện cài và kết quả thực nghiệm.
