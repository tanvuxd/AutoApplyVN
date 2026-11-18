# Cài đặt và gọi AutoApply VN

AutoApply VN dùng Python 3.10+ và thư viện chuẩn cho các lệnh đi kèm. Phiên Codex hoặc Claude Code cần có quyền đọc thư mục hồ sơ đã chọn. Tìm tin dùng công cụ tìm kiếm hoặc trình duyệt của phiên. Điền, tải tài liệu và gửi qua cổng dùng trình duyệt đã cấu hình. Các chức năng email và Google Sheets dùng tích hợp của phiên, theo quyền của tài khoản người dùng. Việc cài skill đưa hướng dẫn và script lên máy. Người dùng kết nối công cụ theo từng nhu cầu.

## Cài từ bản dự án đã tải

Mở terminal ở thư mục có cả `scripts/install.py` và `auto-vn-applications`. Nếu chỉ dùng một sản phẩm, thay `both` bằng `codex` hoặc `claude`.

Windows PowerShell:

```powershell
py -3 --version
py -3 scripts/install.py --agent both --dry-run
py -3 scripts/install.py --agent both
```

macOS/Linux:

```sh
python3 --version
python3 scripts/install.py --agent both --dry-run
python3 scripts/install.py --agent both
```

Trên Windows có thể dùng `python` khi trỏ đúng Python 3.10+ và máy thiếu `py`. Để cài riêng cho dự án, dùng `--scope project`. Có thể chọn thư mục hiện có bằng `--project-dir`.

```powershell
py -3 scripts/install.py --agent codex --scope project --project-dir "C:\duong-dan\den\thu-muc-tim-viec"
```

| Sản phẩm | Phạm vi người dùng mặc định | Phạm vi dự án |
| --- | --- | --- |
| Codex | `~/.agents/skills/auto-vn-applications` | `<project>/.agents/skills/auto-vn-applications` |
| Claude Code | `~/.claude/skills/auto-vn-applications` | `<project>/.claude/skills/auto-vn-applications` |

Ở phạm vi người dùng, installer dùng `CODEX_HOME/skills` hoặc `CLAUDE_CONFIG_DIR/skills` nếu biến tương ứng đã được đặt. Xem `--dry-run` để đối chiếu đích trên máy của bạn. Với bản đã cài, chạy cùng các tùy chọn và thêm `--update` để cập nhật các tệp được phát hành. Đường dẫn bản sao trước cập nhật nằm trong kết quả installer. Giữ một bản skill ở phạm vi sử dụng để tránh nhầm phiên bản khi chọn.

Nếu chỉ nhận ZIP của skill, giải nén và đặt nguyên thư mục `auto-vn-applications` dưới thư mục `skills` phù hợp trong bảng. Kiểm tra tệp `<skills>/auto-vn-applications/SKILL.md`. ZIP của skill chứa các tệp chạy cần thiết sau khi cài. Dùng bản dự án đầy đủ nếu cần installer hoặc mã tiện ích.

## Tiện ích Chrome hoặc Edge

Có thể nạp thư mục `browser-extension` từ dự án theo chế độ Load unpacked tại `chrome://extensions` hoặc `edge://extensions`. Chọn thư mục chứa `manifest.json`. Mở cửa sổ tiện ích và nhập `profile.json` từ thư mục tìm việc riêng. Dùng trình duyệt mà bạn hoặc công cụ của phiên thực sự điều khiển. Nếu tiện ích không có sẵn, tiếp tục điền bằng công cụ trình duyệt hoặc nhận bản bàn giao. [Hướng dẫn theo cổng](ats-platforms.md)

## Bắt đầu trong một phiên

Trong Codex, nhập yêu cầu như sau.

```text
Dùng $auto-vn-applications và lưu dữ liệu trong thư mục riêng tôi chỉ định.
Lập hồ sơ từ CV tôi cung cấp rồi tìm tối đa 8 việc thực tập phân tích dữ liệu
tại Hà Nội. Tôi có thể đi làm tại văn phòng 3 ngày mỗi tuần.
Kiểm tra link chính thức, hạn nộp, thời lượng và giấy xác nhận thực tập.
```

Trong Claude Code, gọi `/auto-vn-applications` và nhập yêu cầu tương tự. Nếu chưa thấy skill, đối chiếu đường dẫn và kiểm tra lại trong phiên mới theo tài liệu chính thức.

Các ví dụ tiếp theo giữ nguyên thư mục ứng viên.

```text
Chuẩn bị hồ sơ tiếng Anh cho vị trí này <link>. Điền đến bước tôi có thể xem lại.

Nộp hồ sơ cho đúng vị trí tại link này <link> qua cổng công ty và ghi lại kết quả.

Nguồn chính thức yêu cầu nộp qua email cho vị trí tại <link>.
Tôi cho phép gửi qua email cho vị trí này bằng tài khoản đã kết nối, đúng chỉ dẫn của công ty.

Liên kết Google Sheet của tôi <link> rồi xem hạn trong 7 ngày tới.

Kiểm tra các lần gửi chưa rõ kết quả trước khi làm tiếp hồ sơ đã lưu.
```

Xem tài liệu sản phẩm về đường dẫn cài đặt, quyền hoặc chế độ tải skill khác. [Codex](https://learn.chatgpt.com/docs/build-skills) · [Claude Code](https://code.claude.com/docs/en/skills)
