# Kết quả kiểm thử AutoApply VN

Kết quả ngày 18/11/2026 theo giờ Việt Nam. Các bài kiểm thử trình duyệt dùng hồ sơ hư cấu và biểu mẫu giả lập. Việc kiểm tra nguồn thật chỉ đọc danh sách tuyển dụng công khai.

| Môi trường | Kết quả |
| --- | --- |
| Windows · Python 3.10.11, 3.13.11 và 3.14.6 | 92/92 mỗi phiên bản, gồm 13 bài cài đặt và đóng gói, 79 bài kiểm tra công cụ của skill. |
| Windows · Chromium với Playwright 1.65.1 | 36/36, gồm 35 bài kiểm tra tiện ích và một luồng dùng gói phát hành. |
| Windows · Microsoft Edge với Playwright 1.65.1 | 36/36 với cùng bộ kiểm thử trình duyệt. |

Đợt chạy lặp trình duyệt kéo dài gần 96 phút, gồm 133 lượt đầy đủ và 4.788 lượt kiểm thử, tất cả đều đạt. Các lượt luân phiên Chromium và Edge, Node.js 22 và 24, cùng ba phiên bản Python trong bảng.

Cấu hình CI chạy Python 3.10 và 3.13 trên Linux, Windows và macOS. Luồng trình duyệt CI chạy Chromium trên Linux. Xem lịch sử của hai luồng để đối chiếu kết quả theo commit. [CI Python](../.github/workflows/ci.yml) · [CI trình duyệt](../.github/workflows/browser-tests.yml)

## Hồ sơ và ứng tuyển

- **Tracker cục bộ.** Kiểm tra phát hiện tin trùng theo URL và mã tuyển dụng, giữ dữ liệu cũ, khóa ghi, nhập tin đã chọn, hạn nộp theo ngày Việt Nam, trường hợp gửi chưa rõ, từ chối lần gửi lặp và xuất CSV bảo toàn dữ liệu. Các bài kiểm tra Google Sheets chạy trên trạng thái cục bộ, gồm liên kết đúng đích, giữ mã có số 0 đầu, chỉ đưa các trường đã cho phép vào dòng đồng bộ và từ chối xác nhận một phiên bản cũ. [Bài kiểm tra tracker](../auto-vn-applications/tests/test_application_tracker.py)
- **Kiểm tra nội dung và bước duyệt.** Kiểm tra bằng chứng, giới hạn câu trả lời, dữ liệu tiếng Việt, mẫu còn để trống, trạng thái tin và thông tin ghi ở bước duyệt. Báo cáo trả mã câu hỏi, số từ/ký tự và lỗi kiểm tra. Câu trả lời lưu trong hồ sơ cục bộ. [Bài kiểm tra gói hồ sơ](../auto-vn-applications/tests/test_check_packet.py)
- **Đóng gói và điền nhanh.** Các bài kiểm tra xác nhận gói cài có đúng tệp dự kiến, giữ giấy phép và dữ liệu đã có. Trình duyệt nạp tiện ích, dùng nút điền thật trên các biểu mẫu giả lập của 12 nhóm cổng ứng viên và các biểu mẫu tiếng Việt. Các trường hợp bao gồm họ tên có dấu, số điện thoại, tỉnh/thành, iframe, trường nhạy cảm và bảo toàn nội dung người dùng đã nhập. [Bài kiểm tra cài đặt và ZIP](../tests/test_distribution.py) · [Bài kiểm tra tiện ích](../tests/extension.test.cjs)
- **Luồng từ gói phát hành.** Bài kiểm tra tạo hai ZIP và cài skill vào một dự án tạm. Tiện ích từ ZIP nhập hồ sơ có tên tiếng Việt rồi điền biểu mẫu giả lập. Sau khi chọn trạng thái sinh viên, trình duyệt hiện trường tháng hoàn thành. Bài kiểm tra điền tháng, đính kèm CV giả lập và xác nhận lệnh kiểm tra trước khi gửi từ chối hồ sơ còn thiếu dữ liệu duyệt. Sau khi kiểm tra lại và đăng ký lần gửi trong tracker, máy chủ cục bộ nhận đúng một lượt cùng toàn bộ trường và nội dung tệp. Bài kiểm tra đọc biên nhận cho đúng vị trí, lưu `submitted`, đối chiếu mã hồ sơ và xác nhận tracker từ chối yêu cầu gửi lặp. [Bài kiểm tra luồng hoàn chỉnh](../tests/workflow.test.cjs)

Trong một lượt đánh giá độc lập, agent dùng ba tin giả lập. Tin thực tập SQL tại TP.HCM yêu cầu đi làm bốn ngày mỗi tuần và giấy xác nhận. Agent đối chiếu các dữ kiện, giữ hạn 17:00 và chuẩn bị hồ sơ để xem trước. Tin thứ hai có điều kiện tốt nghiệp trước tháng 12/2026 mà ứng viên chưa đáp ứng. Tin thứ ba mới nhận đăng ký quan tâm, còn thiếu dữ kiện GPA. Câu trả lời mẫu 15 từ đạt yêu cầu tối đa 40 từ và bản 41 từ bị từ chối. Lượt này phát hiện bảng hạn từng bỏ giờ nộp cụ thể và ghi sai rằng một tin sẽ giữ nguyên hạn trong khi khả năng đóng sớm chưa rõ. Hai trường hợp đã được sửa và đưa vào bài kiểm tra tracker. [Bài kiểm tra lịch hạn](../auto-vn-applications/tests/test_application_tracker.py)

Một lượt thử tải nhập 400 tin theo bốn lô, rồi nhập lại để đối chiếu ID và dữ liệu lưu. Trong 16 tiến trình cùng đăng ký quyền xử lý một hồ sơ, một tiến trình thành công. Mô phỏng đồng bộ từ chối xác nhận cũ và giữ link riêng ở máy. Một lượt kiểm tra ngẫu nhiên với 1.000 seed dùng 800.000 đầu vào hạn nộp, 25.000 tin hư cấu và 6.000 lần tranh quyền xử lý trong các workspace tạm. Mỗi workspace giữ đúng ID, lần gửi duy nhất và kết quả xuất CSV. [Bài kiểm tra tracker](../auto-vn-applications/tests/test_application_tracker.py) · [Bài kiểm tra cách ghi hạn](../auto-vn-applications/tests/test_parse_deadline.py)

Lượt kiểm tra khôi phục mô phỏng lỗi ghi hồ sơ, lỗi thay thế tracker và mất phản hồi sau khi một tiến trình đã đăng ký lần gửi. Dữ liệu cũ được giữ khi thao tác ghi thất bại. Lần gửi chưa rõ vẫn hiện trong danh sách cần đối chiếu và có thể ghi nhận biên nhận đến muộn cho đúng vị trí. Codex App Server đã phát hiện bản cài của skill trong phạm vi dự án.

Bản ZIP phát hành đạt 171 kịch bản khôi phục trong gần 108 phút trên ba phiên bản Python. Các kịch bản luân phiên mô phỏng tranh quyền gửi, tiến trình dừng khi đang giữ khóa, mất phản hồi sau khi ghi trạng thái, và một mục lỗi ở cuối lô nhập. Mỗi lượt xác minh lại lịch sử hồ sơ, trạng thái cần đối chiếu, từ chối xác nhận đồng bộ cũ và CSV chia sẻ.

Một CV hư cấu một trang được xuất từ DOCX sang PDF bằng Word trên Windows. Bản PDF đã được kết xuất thành ảnh để xem bố cục và kiểm tra bằng hai trình trích xuất văn bản. Sau khi sửa giãn chữ ở phụ đề, cả hai trình trích xuất giữ đúng 11 cụm tiếng Việt dùng làm mốc. Gói hồ sơ đạt bước kiểm tra nội dung và còn ở trạng thái cần duyệt trước khi nộp.

## Tìm tin công khai

Đã chạy thử lệnh đọc Lever của Lalamove và GRADION, Greenhouse của Castrol, cùng Ashby của Overview, 42dot và Airwallex. Kết quả trả về theo bộ lọc của lệnh và giữ `unverified` cho trạng thái tin. Bài kiểm tra tự động dùng phản hồi giả lập để kiểm tra bộ lọc tiếng Việt, URL, trường hợp lỗi mạng và dữ liệu sai cấu trúc. [Nguồn và lệnh kiểm tra](../auto-vn-applications/references/vietnamese-market.md) · [Bài kiểm tra tìm tin](../auto-vn-applications/tests/test_discover_jobs.py)

## Chạy lại

Chạy tại thư mục gốc của dự án với Python 3.10+ và Node.js 22+. Trên macOS/Linux, thay `python` bằng `python3` nếu cần. Trên Windows, hai lệnh Python có thể chạy bằng `py -3` khi đã cài Python Launcher.

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s auto-vn-applications/tests -v
npm ci --ignore-scripts
npx playwright install chromium
npm run test:browser
```

Bài kiểm tra trình duyệt tìm Python bằng lệnh `python` trên Windows và `python3` trên macOS/Linux. Đặt `AUTOAPPLY_TEST_PYTHON` thành đường dẫn trình thông dịch nếu cần chạy với bản cụ thể. Để chạy trên Edge đã cài, chọn kênh trong PowerShell.

```powershell
$env:AUTOAPPLY_BROWSER_CHANNEL = "msedge"
npm run test:browser
```

## Phạm vi còn cần xác minh

Các kết quả mô tả cơ chế cục bộ và mẫu biểu đã kiểm tra. Độ tương thích với cổng tuyển dụng khi đăng nhập, tải CV thật, yêu cầu bổ sung, nộp thực tế và nhận biên nhận tùy theo nhà tuyển dụng và công cụ của phiên. Email và tích hợp Google Sheets cần được kiểm tra trên tài khoản được người dùng cho phép. Báo lỗi bằng biểu mẫu hoặc dữ liệu đã ẩn danh, kèm bước gặp lỗi và kết quả quan sát được.
