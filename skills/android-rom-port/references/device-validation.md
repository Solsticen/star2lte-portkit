# Chẩn đoán và nghiệm thu trên thiết bị

## Trước thao tác

- Phân biệt thiết bị đích và máy đối chiếu bằng serial ADB, model phần cứng, bootloader và trạng thái Android/recovery; luôn chỉ định serial cho lệnh. `Build.MODEL` có thể là identity donor và không đủ để chọn BOOT, vendor hoặc radio.
- Tôn trọng phạm vi flash, format và rollback đã được người dùng cho phép trong phiên; không hỏi lại quyền đã cấp. Trước ghi, kiểm target, hash, danh sách phân vùng và phương án phục hồi. Không đọc, sửa, sao chép hoặc xuất EFS và các state riêng chỉ để làm bản ROM chung.
- Không yêu cầu người dùng gửi PIN, mật khẩu, mã OTP, IMEI hay khóa riêng. Tránh ghi thông tin thiết bị vào repo, artifact và báo cáo công khai.

## Bootloop và ADB

Thu log theo giai đoạn: logcat/kmsg khi ADB có, pstore/ramoops/last_kmsg, recovery log, tình trạng partition/mount và timestamp nếu có. Nếu không có UART, thử logger trước đó, pstore hoặc boot thử có kiểm soát; chứng minh logger thực sự chạy và giữ lại được dữ liệu. Không suy ra nguyên nhân khi chỉ có logo hoặc log trống.

Giữ một thay đổi có thể đối chiếu mỗi vòng thử; kiểm hash, thực hiện, đợi boot, lấy log và so với baseline. Lưu boot/image đã biết hoạt động để rollback. Khi ADB offline, treo, hay có nhiều server/driver/scrcpy cùng chạy, phân biệt PC, cáp, recovery và adbd bằng phép thử nhỏ; tránh truyền hoặc ghi lặp khi trạng thái lệnh chưa rõ. Nếu cần người dùng đưa máy về TWRP hoặc mở khóa, hỏi đúng thao tác cần thiết.

## Các kiểm tra theo mục tiêu

- Fresh install: trạng thái format như thiết kế, first boot, Setup Wizard, `sys.boot_completed`, reboot persistence, SELinux, model/capability và trạng thái ADB. Ghi nhận testkey hay bootloader mở, không tự gọi thiết bị certified.
- Phần cứng theo nhu cầu: Wi-Fi và HTTPS thực, Bluetooth bật/tắt, scan, pairing/reconnect và profile đã chọn; SIM READY, đăng ký mạng, data, gọi hai chiều, SMS và IMS/VoLTE tùy hạ tầng. `unknown number` một mình không chứng minh SIM lỗi. Đánh dấu chức năng chưa thử thay vì PASS.
- Keystore/RKP/TEE: kiểm tạo và dùng lại key sau reboot, backend và KeyInfo/attestation có bằng chứng. Khi capability không có, khai báo unsupported và xác nhận consumer không retry hoặc thấy capability giả; không trả success khi không có bảo vệ.
- fs-verity và cgroup/cpuset: tìm caller, operation, file/path, lỗi kernel/SELinux/DAC và fallback trước khi sửa. Đường unsupported phải báo thật; không giả thành công.
- Uptime offset: đo `/proc/uptime`, `CLOCK_MONOTONIC`, `CLOCK_BOOTTIME`, `CLOCK_MONOTONIC_RAW`, `SystemClock.uptimeMillis()` và `SystemClock.elapsedRealtime()` ở first boot, sau reboot và sleep/wake; kiểm timer, lịch, Keystore/TEE, core PID và tác dụng phụ. Không suy từ một giao diện sang toàn bộ đồng hồ.
- Soak theo yêu cầu, ví dụ 15–30 phút: theo dõi crash loop, binder wait, service restart, wakeup, nhiệt và log spam có ảnh hưởng. Đừng tối ưu tới zero-warning; phân biệt lỗi thực, optional, chưa xác minh và chấp nhận theo yêu cầu.

Báo chi tiết lỗi còn lại bằng triệu chứng, bằng chứng, ảnh hưởng, nên sửa hay để lại và mức kiểm thực tế. Không tuyên bố production cho lô lớn chỉ từ một lượt boot.
