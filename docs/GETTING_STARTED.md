# Cài và chạy AutoApply VN

## 1. Chuẩn bị

- Python từ 3.10. Kiểm tra bằng `py -3 --version` (Windows) hoặc `python3 --version` (macOS/Linux).
- Codex hoặc Claude Code. Khả năng xem trang, điền form và tạo tài liệu tùy bộ công cụ của từng phiên.
- Chrome hoặc Edge nếu dùng tiện ích điền nhanh. Chỉ dùng Node.js khi chạy bài kiểm thử của tiện ích.

## 2. Cài skill

Mở terminal trong bản dự án AutoApply VN, sau đó chọn agent bạn dùng.

```powershell
py -3 scripts/install.py --agent codex --scope project --dry-run
py -3 scripts/install.py --agent codex --scope project
```

Trên macOS/Linux, dùng `python3` thay `py -3`. Chọn `--agent claude` hoặc `--agent both` để cài cho Claude Code hoặc cả hai. Bỏ `--scope project` nếu muốn cài ở phạm vi tài khoản. Installer in đường dẫn thực tế.

| Agent | Phạm vi dự án | Phạm vi tài khoản mặc định |
| --- | --- | --- |
| Codex | `.agents/skills/auto-vn-applications` | `~/.agents/skills/auto-vn-applications` |
| Claude Code | `.claude/skills/auto-vn-applications` | `~/.claude/skills/auto-vn-applications` |

Khi cài bản mới cho thư mục đã có skill, chạy cùng lệnh với `--update`. Installer cập nhật các tệp phát hành, giữ các tệp còn lại và báo đường dẫn bản sao thư mục cũ. Dùng thêm `--dry-run` nếu chỉ cần xem đích.

Dùng `py -3 scripts/install.py --agent codex --scope project --verify` để rà bản cài sau khi sao chép hoặc cập nhật. Kết quả liệt kê tệp phát hành còn thiếu hoặc khác bản đang mở.

### Cài từ ZIP

Giải nén gói `auto-vn-applications-v0.1.0.zip`. Chép nguyên thư mục `auto-vn-applications` vào thư mục `skills` của agent theo bảng trên. Giữ `SKILL.md`, `scripts`, `references` và `assets` chung một thư mục.

## 3. Tạo hồ sơ và tìm việc

Mở chat mới trong thư mục làm việc. Dùng `$auto-vn-applications` trong Codex hoặc `/auto-vn-applications` trong Claude Code, kèm CV và tiêu chí bạn muốn chia sẻ.

```text
Dùng $auto-vn-applications. Tạo hồ sơ ở ./application-data từ CV mình tải lên.
Mình muốn tìm thực tập thiết kế ở Hà Nội, có thể làm 3 ngày/tuần.
Đối chiếu điều kiện về thời gian, ngôn ngữ CV và hạn nộp cho mỗi vị trí.
```

Nếu dùng lại hồ sơ, chỉ rõ thư mục đã có và yêu cầu bổ sung các mục còn thiếu. Có thể chọn một thư mục hồ sơ bên ngoài kho mã để lưu tài liệu và tracker.

Nếu muốn tạo workspace bằng dòng lệnh trước khi dùng agent, chạy lệnh sau. Hồ sơ đã có được giữ lại.

```powershell
py -3 auto-vn-applications/scripts/application_tracker.py init --directory application-data --with-profile
```

## 4. Chuẩn bị và nộp

Gửi URL vị trí và nói rõ bạn muốn chuẩn bị tài liệu, điền để xem trước hay nộp cho vị trí đó. Khi có bước đăng nhập, OTP, CAPTCHA hoặc xác nhận cá nhân, làm bước đó trong trình duyệt rồi tiếp tục phiên. Kiểm tra địa chỉ nhận và tệp đính kèm khi tin chính thức yêu cầu gửi email.

[Ví dụ cho từng bước](EXAMPLES.md) · [Hướng dẫn tiện ích](../README.md#tiện-ích-chrome-và-edge) · [Quy trình xử lý form](../auto-vn-applications/references/browser-workflow.md)

## 5. Lưu tiến độ

Tracker cục bộ hoạt động ngay khi skill khởi tạo thư mục. Nếu muốn đồng bộ, mở quyền cho công cụ Google Sheets trong phiên và cung cấp đúng spreadsheet/tab. Có thể xuất CSV đầy đủ hoặc dùng `--share-summary` để lấy bản tóm tắt chỉ gồm các cột dùng để đồng bộ.

[Google Sheets](../auto-vn-applications/references/google-sheets.md) · [Quản lý workspace và tracker](../auto-vn-applications/references/application-workflow.md)
