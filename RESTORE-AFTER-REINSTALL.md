# Khôi phục PortKit sau khi cài lại máy

Repo này giữ tài liệu, source, patch, script và manifest. Theo lựa chọn của chủ dự án, repo không chứa firmware, cache hay payload đã biên dịch. `BINARY-INPUTS-MANIFEST.txt` ghi tên, kích thước và SHA-256 các payload đã loại tại thời điểm tạo repo.

Để build lại, phải lấy lại hoặc tái tạo các input không nằm trong repo và kiểm hash trước khi dùng:

- `firmware/`: ba ZIP firmware Samsung gốc được liệt kê trong `firmware/README.md` và khóa trong `manifests/firmware-sealed.json`.
- `cache/`: source bundle, snapshot Git LFS, submodule và các cache build được khóa trong `manifests/source-lock.json`. Các bước build hiện tại dùng những file này; không giả định chỉ clone GitHub là có đủ input.
- `assets/`: kernel và ramdisk đã khóa trong `manifests/asset-lock.json`.
- Các payload đã biên dịch trong `overlay/` và `patches/`: xem `BINARY-INPUTS-MANIFEST.txt`; không giả định tất cả đều có thể tự dựng từ source đã giữ.
- `private/ota/portkit_ota.pk8`: khóa ký riêng không được đưa lên GitHub. Nếu không giữ khóa này, bản build tiếp theo cần khóa khác và sẽ không có cùng danh tính ký OTA.
- `private/device-markers.txt`: ba dòng ASCII lần lượt là serial G965F, serial máy đối chiếu và IMEI dùng trong các phép kiểm cũ. Các script clean build và chẩn đoán liên quan sẽ dừng an toàn nếu thiếu file này; sau khi cài lại cần tự tạo từ thông tin của những máy tương ứng. Không đưa file lên GitHub.

Giữ tên và byte của các file đã khóa. Repo này không đủ để chạy build ngay sau khi clone; các input bị loại cần được cung cấp lại trước.

Sau khi cài lại, cài Git rồi clone repo bằng tài khoản được cấp quyền. Trên Windows hãy chọn đường dẫn ngắn, ví dụ `C:\src`; các tên file trong overlay có thể vượt giới hạn đường dẫn mặc định:

```bash
git -c core.longpaths=true clone https://github.com/Solsticen/star2lte-portkit.git
cd star2lte-portkit
git config core.longpaths true
```

Khôi phục các thư mục đầu vào và khóa ký vào đúng vị trí trong repo. Kiểm tra hash theo các manifest trong `manifests/`, rồi làm theo `README.md`, `VPS-HANDOFF.md` và `firmware/README.md` trên máy Linux build phù hợp. Chạy `python3 tools/portkit.py status --full` trước khi build; trạng thái lỗi cần được xử lý, không sửa manifest để bỏ qua kiểm tra.

Một số script chẩn đoán và đóng gói cũ còn dùng đường dẫn tuyệt đối của VPS hoặc `C:\adb`. Kiểm tra và điều chỉnh các đường dẫn theo máy mới trước khi dùng; các script chẩn đoán có marker thiết bị cũng yêu cầu file marker riêng nêu trên.

## Khôi phục skill port ROM

Skill nằm trong `skills/android-rom-port/`. Sau khi clone repo trên Windows, chạy trong PowerShell tại thư mục repo để cài skill vào Codex:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.codex\skills" | Out-Null
Copy-Item -Recurse -LiteralPath 'skills\android-rom-port' -Destination "$env:USERPROFILE\.codex\skills\android-rom-port"
```

Lệnh trên dành cho lần cài khi chưa có thư mục đích. Khi đã có skill, đối chiếu và cập nhật bản cũ thay vì chạy lệnh sao chép lồng thư mục. Mở lại Codex nếu skill chưa xuất hiện.

Repo GitHub không tự sao lưu EFS, IMEI, dữ liệu người dùng, modem calibration hoặc state riêng của điện thoại. Mỗi máy cần giữ nguyên state của chính nó.
