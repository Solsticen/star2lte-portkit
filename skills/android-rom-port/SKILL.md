---
name: android-rom-port
description: Plan, build, diagnose, package, and validate Android ROM ports for Samsung and similar devices, including recovery installation and device-specific hardware compatibility.
---

# Port ROM Android theo yêu cầu của người dùng

Xử lý công việc port ROM như một chuỗi có thể tái lập: xác định đúng source và thiết bị, kiểm khả năng tương thích, thay đổi có bằng chứng, build, xác minh artifact và kiểm trên máy thật trong phạm vi được giao. Trả lời bằng tiếng Việt rõ ràng, báo tiến độ khi chờ build hoặc thiết bị; không hứa ROM đã đạt production nếu chưa có bằng chứng tương ứng.

## Chốt phạm vi và đọc dự án

- Đọc `AGENTS.md`, tài liệu và trạng thái build hiện tại trước; phân biệt quyết định mới nhất với kế hoạch cũ. Kiểm Git status, các thay đổi chưa commit, source, patch, config, toolchain, signing và output. Không dựa vào tên ZIP, `ro.product.model` hay tài liệu cũ để kết luận bản đang chạy.
- Xác định model phần cứng, biến thể, bootloader, SoC, donor Android/One UI, recovery và mục tiêu sử dụng. Với S9+, `star2lte` và G965F/N có thể cần DTB, modem, vendor và điều kiện cài khác nhau; không coi một biến thể đã được kiểm là bằng chứng cho biến thể kia.
- Mặc định ưu tiên ROM gọn, cài recovery không Aroma và ít thao tác, nhưng giữ chức năng cần thiết mà người dùng đã chọn. Khóa scope, nêu những mục chưa chắc và tiếp tục phần độc lập trong khi chờ câu trả lời.
- Các lựa chọn từng dùng trong dự án phonefarm là **profile theo yêu cầu**: USB debugging bật, ADB keyless/root, model công khai tùy biến, hoặc offset uptime 14 ngày. Xác định yêu cầu mới nhất của ROM cụ thể trước khi áp dụng; các lựa chọn này thay đổi tính bảo mật hoặc thông tin app nhìn thấy.

## Thực hiện

- Xác minh nguồn và SHA-256 của firmware, kernel, patch và artifact; khóa commit/toolchain khi có thể. Đánh giá kernel, VNDK, HAL, SELinux, ABI, APEX và vendor trước khi chọn donor. Giữ các bản đã hoạt động và ghi provenance cho mỗi bản mới.
- Ưu tiên backend thật của phần cứng. Nếu một tính năng thực sự không dùng hoặc không được hỗ trợ và người dùng chọn tắt, gate cả consumer và khai báo capability nhất quán; giữ framework mà app thông thường cần. Không dựng backend giả, giả báo thành công bảo vệ, hoặc xóa toàn bộ telephony chỉ để dừng log.
- Giữ SELinux Enforcing khi có thể. Không coi thay property, testkey, keybox giả hoặc kết quả checker cục bộ là chứng nhận Play Integrity hay bằng chứng TEE thật. Phân biệt API error, verdict rỗng và nhãn không đạt.
- Chỉ thay kernel, identity, đồng hồ hoặc firmware trong phạm vi yêu cầu. Uptime có offset là thay đổi đồng hồ app nhìn thấy, không phải thời gian hoạt động thật; kiểm cả API Android và đồng hồ kernel, timer, sleep/wake cùng các backend nhạy thời gian.
- Khi cần build hoặc đóng gói, đọc [build và phát hành](references/build-release.md). Khi kiểm trên máy hoặc xử lý bootloop, đọc [thiết bị và chẩn đoán](references/device-validation.md).

## Bằng chứng và bàn giao

Ghi lại bản nguồn, target, hash artifact, input, cách build, thay đổi, kết quả và giới hạn. Phân biệt source test, kiểm ZIP, flash thành công, first boot, reboot persistence và soak; không suy từ một mức sang mức khác. Trạng thái PASS chỉ áp dụng cho đúng model, bản build và phép thử có bằng chứng.

Khi người dùng yêu cầu GitHub hoặc chuẩn bị cài lại máy, kiểm quyền riêng tư, secrets và dữ liệu thiết bị trước khi đẩy. Làm rõ firmware, payload build, khóa ký và cache nào không nằm trong repo và cần lấy lại; không đưa secret hoặc state riêng thiết bị lên Git.
