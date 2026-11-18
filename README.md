# AutoApply VN

Quy trình tìm việc và chuẩn bị hồ sơ ứng tuyển tại Việt Nam cho **Codex** và **Claude Code**. Dùng cho thực tập, fresher, chương trình tuyển sinh viên mới tốt nghiệp, Management Trainee và vị trí junior.

A job search and application workflow for Vietnam in **Codex** and **Claude Code**. Find internships, fresher and graduate programs, management trainee openings, and junior roles.

[Tiếng Việt](#tiếng-việt) · [English](#english)

## Tiếng Việt

| Việc bạn muốn làm | AutoApply VN hỗ trợ |
| --- | --- |
| Tìm việc | Tìm trên nguồn phù hợp, đối chiếu với tin gốc, lọc theo địa điểm, lịch làm và điều kiện tuyển dụng. |
| Chuẩn bị hồ sơ | Tạo bản CV và câu trả lời theo từng vị trí từ kinh nghiệm bạn đã xác nhận. Dùng tiếng Việt hoặc tiếng Anh theo yêu cầu của tin tuyển dụng. |
| Điền để xem trước | Điền các trường quan sát được, kiểm tra nội dung và tệp đính kèm, dừng để bạn duyệt. |
| Nộp một vị trí đã chọn | Xác minh đúng vị trí, điều kiện và đích nộp. Công cụ của phiên làm việc thực hiện thao tác được bạn cho phép và ghi lại xác nhận quan sát được. |
| Theo dõi | Lưu hồ sơ cục bộ, tránh nộp trùng, xem hạn theo giờ Việt Nam, đối soát lần gửi chưa rõ kết quả. Có thể đồng bộ Google Sheets nếu bạn kết nối. |

### Bắt đầu

Cần Python 3.10 trở lên. Các công cụ Python dùng thư viện chuẩn. Việc tìm trên web, soạn tài liệu và mở form dùng công cụ mà phiên Codex hoặc Claude Code có quyền truy cập.

Trong thư mục dự án, chạy lệnh cài theo phạm vi dự án. Thay `both` bằng `codex` hoặc `claude` nếu chỉ dùng một công cụ.

**Windows PowerShell**

```powershell
py -3 scripts/install.py --agent both --scope project
```

**macOS hoặc Linux**

```bash
python3 scripts/install.py --agent both --scope project
```

Mở chat mới trong thư mục dự án. Dùng `$auto-vn-applications` với Codex hoặc `/auto-vn-applications` với Claude Code.

```text
Dùng $auto-vn-applications. Lập hồ sơ từ CV mình cung cấp.
Tìm 5 vị trí thực tập phân tích dữ liệu ở TP.HCM hoặc hybrid.
Mình có thể làm 4 ngày/tuần và cần xác nhận thực tập.
Cho mình link tin gốc, hạn nộp và điều kiện còn phải xác minh.
```

```text
Dùng $auto-vn-applications. Chuẩn bị hồ sơ cho link dưới đây và điền để mình xem.
Giữ CV gốc và lưu bản đã chỉnh theo vị trí vào thư mục application-data.
<URL tin tuyển dụng>
```

[Hướng dẫn cài đặt](docs/GETTING_STARTED.md) · [Lời nhắc ví dụ](docs/EXAMPLES.md)

### Nguồn việc làm

Skill chọn nguồn theo ngành, khu vực và khả năng truy cập. Danh mục có TopCV, VietnamWorks, CareerViet, ITviec, Glints, cổng nghề nghiệp của trường và trang tuyển dụng của doanh nghiệp. Công cụ dòng lệnh có thể đọc tin công khai từ bảng tuyển dụng Ashby, Greenhouse và Lever của doanh nghiệp bạn chỉ định. Đối chiếu tin, hạn, ca làm và yêu cầu thực tập trên nguồn gốc trước khi chọn hồ sơ.

[Danh mục và hướng dẫn xác minh](auto-vn-applications/references/vietnamese-market.md)

### Tiện ích Chrome và Edge

1. Mở `chrome://extensions` hoặc `edge://extensions`, bật chế độ nhà phát triển và chọn **Load unpacked** hoặc **Tải tiện ích đã giải nén**.
2. Chọn thư mục `browser-extension` hoặc thư mục cùng tên trong bản ZIP.
3. Mở tiện ích và nhập `profile.json` từ thư mục hồ sơ riêng.
4. Trên form ứng tuyển, bấm **Điền bằng AutoApply VN** ở trang được nhận diện hoặc **Điền trang này** trong popup ở trang doanh nghiệp. Rà soát các trường đã điền và hoàn tất các câu hỏi riêng của nhà tuyển dụng.

Tiện ích điền các trường thông tin phổ biến khi được bấm. Hồ sơ tiện ích được lưu trong trình duyệt đó và có nút xoá. Công cụ chuẩn bị CV, tải tệp hoặc gửi đơn vẫn phụ thuộc vào phiên làm việc và quyền của bạn.

[Hướng dẫn xử lý form](auto-vn-applications/references/browser-workflow.md) · [Hướng dẫn theo nền tảng tuyển dụng](auto-vn-applications/references/ats-platforms.md)

### Theo dõi hồ sơ

Tracker mặc định dùng `application-data/` để lưu vai trò, trạng thái và xác nhận. Mỗi hồ sơ giữ riêng bản CV đã chỉnh, nguồn yêu cầu tuyển dụng và các dữ liệu cần kiểm tra. Lệnh dưới đây tóm tắt hạn trong 7 ngày tiếp theo theo giờ Việt Nam và các lần gửi cần đối soát.

```powershell
py -3 auto-vn-applications/scripts/application_tracker.py agenda --directory application-data --days 7
```

Google Sheets là tuỳ chọn. Bạn chọn tài khoản, bảng tính và tab đích. Tracker lưu kết quả tại máy trước, rồi cập nhật đúng dòng theo mã hồ sơ khi đồng bộ. Các câu trả lời, tệp CV, link nội bộ và biên nhận lưu ở máy.

[Đồng bộ Google Sheets](auto-vn-applications/references/google-sheets.md) · [Lệnh tracker và cấu trúc hồ sơ](auto-vn-applications/references/application-workflow.md)

### Kiểm thử và đóng gói

```powershell
py -3 -m unittest discover -s tests -v
py -3 -m unittest discover -s auto-vn-applications/tests -v
npm ci --ignore-scripts
npx playwright install chromium
npm run test:browser
py -3 scripts/package_skill.py
py -3 scripts/package_skill.py --extension
```

Dùng `python3` thay `py -3` trên macOS hoặc Linux. Hai gói ZIP được tạo trong `dist/`. Xem [kết quả và phạm vi kiểm thử](docs/VALIDATION.md).

AutoApply VN phát triển từ [AutoApplyAU của Gia Minh Hoang](https://github.com/Minhhh13/AutoApplyAU) theo [giấy phép MIT](LICENSE). Xem [nguồn gốc các thành phần](auto-vn-applications/references/upstream-reference.md).

## English

AutoApply VN helps you find suitable roles, verify listings against employer sources, and check location, schedule, eligibility, and deadlines. Prepare tailored CVs and application answers in Vietnamese or English from experience you confirm. Ask to fill a form for review, or explicitly authorize submission to a specific role.

### Quick start

You need Python 3.10 or newer. The Python tools use the standard library. Web search, document editing, and browser interaction depend on the tools and permissions available in your Codex or Claude Code session.

From the repository root, install the skill for the current project. Replace `both` with `codex` or `claude` to install for a single tool.

**Windows PowerShell**

```powershell
py -3 scripts/install.py --agent both --scope project
```

**macOS or Linux**

```bash
python3 scripts/install.py --agent both --scope project
```

Start a new session in the project directory. Invoke `$auto-vn-applications` in Codex or `/auto-vn-applications` in Claude Code.

```text
Use $auto-vn-applications. Create my profile from the CV I provide.
Find five hybrid or on-site data analyst internships in Ho Chi Minh City.
I can work four days per week and need an internship confirmation letter.
Show the original listings, deadlines, and any requirements I still need to verify.
```

To review an application before sending it, give the skill the original listing URL and ask it to tailor a copy of your CV and fill the form for review. [Setup guide in Vietnamese](docs/GETTING_STARTED.md) · [Example prompts in Vietnamese](docs/EXAMPLES.md)

### Job sources and browser extension

The skill chooses sources by field, location, and access. The source guide covers Vietnamese job boards, university career portals, and employer sites. The command-line discovery tool reads public listings from selected employers on Ashby, Greenhouse, and Lever. [Vietnam job sources and verification guide](auto-vn-applications/references/vietnamese-market.md)

1. Open `chrome://extensions` or `edge://extensions`, enable Developer mode, and select **Load unpacked**.
2. Choose `browser-extension` from the repository or from the extracted extension ZIP.
3. Open the extension and import `profile.json` from your local application workspace.
4. Click **Điền bằng AutoApply VN** on a recognized form or **Điền trang này** in the extension popup. Review the filled fields and answer employer-specific questions.

The extension fills common fields when you ask it to and includes a control for removing the imported profile from that browser. Check the role, form answers, and attachments before sending. A confirmed submission requires an observed receipt. Attempts with an unclear result go into reconciliation for review before another attempt. [Browser workflow](auto-vn-applications/references/browser-workflow.md) · [Recruiting platform guide](auto-vn-applications/references/ats-platforms.md)

### Application tracking

The tracker uses `application-data/` by default for roles, status, and receipts. Each application can keep its tailored CV, source links, and remaining checks. View upcoming deadlines in Vietnam time and submissions that need reconciliation.

```powershell
py -3 auto-vn-applications/scripts/application_tracker.py agenda --directory application-data --days 7
```

Google Sheets sync is optional. Choose the account, spreadsheet, and tab. The tracker records results locally, then updates the matching row by application ID. Answers, CV files, private links, and receipts stay local. [Google Sheets sync](auto-vn-applications/references/google-sheets.md) · [Tracker commands and workspace layout](auto-vn-applications/references/application-workflow.md)

### Testing and packaging

Use Node.js 22 or newer for browser tests. Run the following from the repository root. Replace `py -3` with `python3` on macOS or Linux.

```powershell
py -3 -m unittest discover -s tests -v
py -3 -m unittest discover -s auto-vn-applications/tests -v
npm ci --ignore-scripts
npx playwright install chromium
npm run test:browser
py -3 scripts/package_skill.py
py -3 scripts/package_skill.py --extension
```

Both ZIPs are written to `dist/`. Browser submission tests use a mock application portal. Live email submission and Google Sheets sync still need verification on authorized accounts. [Test results and scope](docs/VALIDATION.md)

AutoApply VN is derived from [AutoApplyAU by Gia Minh Hoang](https://github.com/Minhhh13/AutoApplyAU) and released under the [MIT license](LICENSE). [Component attribution](auto-vn-applications/references/upstream-reference.md)
