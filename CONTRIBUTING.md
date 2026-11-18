# Đóng góp cho AutoApply VN

Chào đón cập nhật nguồn việc làm trong nước, ví dụ điều kiện tuyển fresher/thực tập, form tiếng Việt giả lập và bản sửa có thể tái hiện. Dùng dữ liệu tổng hợp hoặc đã xoá thông tin nhận diện khi gửi mẫu.

## Kiểm thử trước khi gửi thay đổi

```powershell
py -3 -m unittest discover -s tests -v
py -3 -m unittest discover -s auto-vn-applications/tests -v
npm ci --ignore-scripts
npx playwright install chromium
npm run test:browser
```

Trên macOS/Linux, thay `py -3` bằng `python3`. Bộ kiểm thử chạy Chromium ở chế độ headless. Trên Linux có thể dùng `npx playwright install --with-deps chromium` để cài các thư viện hệ thống cần thiết.

Nếu thêm nguồn tuyển dụng, lưu link của nhà tuyển dụng hoặc tài liệu nhà cung cấp và mô tả cách kiểm tra. Giữ tên lệnh, trạng thái tracker và các trường hồ sơ đang dùng tương thích khi có thể. Kiểm tra [danh sách tệp đóng gói](scripts/package_skill.py) nếu đổi tên hoặc thêm tài nguyên trong skill.

## Báo lỗi

Ghi hệ điều hành, agent, phiên bản Python hoặc Chromium, bước bị lỗi và kết quả mong đợi. Dùng hồ sơ hư cấu để người khác có thể tái hiện.
