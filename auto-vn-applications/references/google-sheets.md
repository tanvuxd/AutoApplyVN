# Đồng bộ hồ sơ với Google Sheets

Khi người dùng yêu cầu tạo hoặc liên kết Google Sheet, lưu đích đồng bộ cho thư mục hồ sơ đã chọn. Mỗi hồ sơ cập nhật vào một dòng dựa trên mã ứng tuyển. Lưu kết quả vào tracker cục bộ trước.

## Liên kết một tab

1. Dùng tích hợp Google Sheets đã xác thực, có quyền đọc và sửa. Nếu chỉ đọc hoặc chưa kết nối, tiếp tục theo dõi cục bộ và báo việc cần để đồng bộ.
2. Với link có sẵn, lấy ID bảng tính và ID số của tab (`gid`) từ siêu dữ liệu. Với bảng mới, dùng tab `Applications` trong bảng tính riêng của tài khoản người dùng. Với bảng có sẵn, dùng tab tương thích hoặc tạo tab theo phạm vi đã giao. Giữ nguyên bảng dữ liệu hiện có khi tab được chỉ định có bố cục xung đột. Giữ quyền chia sẻ hiện có.
3. Chạy `init` cho thư mục cục bộ mới. Dùng `sheet-bind` chỉ sau khi xác minh bảng và tab. Khi người dùng chọn chuyển sang đích khác, thêm `--replace`. ID số tiếp tục nhận diện tab nếu người dùng đổi tên.

```text
python3 "<skill-dir>/scripts/application_tracker.py" sheet-bind --directory "<data-dir>" --spreadsheet-id "<ID bảng tính>" --sheet-id <gid>
python3 "<skill-dir>/scripts/application_tracker.py" sheet-pending --directory "<data-dir>"
```

Liên kết áp dụng cho hồ sơ mới và thay đổi sau đó. Với dữ liệu đã có, thêm `--include-id <application-id>` hoặc `--include-existing` khi người dùng muốn chuyển một hồ sơ hoặc toàn bộ lịch sử. Dùng `py -3` nếu chạy qua Python Launcher trên Windows.

Dùng nguyên văn `headers` do `sheet-pending` trả về tại `A1:L1`. Trên tab mới, cố định hàng tiêu đề. Các cột gồm mã ứng tuyển, công ty, vị trí/chương trình, đợt, loại chương trình, chuyên nhánh, nơi làm việc, mã tuyển dụng, trạng thái, link tin công khai và thời gian tạo/cập nhật theo UTC. Người dùng có thể thêm cột riêng bên phải vùng này. Trả link đúng bảng và tab sau khi kiểm tra.

Nếu người dùng yêu cầu dừng đồng bộ, kết thúc thao tác ghi đang chạy rồi dùng `sheet-unbind --directory "<data-dir>"`. Sau đó tracker tiếp tục ghi kết quả cục bộ.

## Cập nhật và đọc lại

Chỉ dùng `add --public-url` cho link tin công khai đã xác minh. Link mời riêng, link chứa token hoặc trang tài khoản cần ở ngoài Sheet. Dùng đúng `values` do tracker xuất. Tên ứng viên, thông tin liên hệ, CV, câu trả lời, quyền làm việc, địa chỉ email nhận hồ sơ, link riêng, ghi chú và biên nhận lưu trong thư mục riêng.

Trước khi bắt đầu một hồ sơ từ tracker mới liên kết tab cũ, kiểm tra trùng mã, công ty, vai trò, đợt và mã tuyển dụng. Nếu dòng có dấu hiệu đã gửi hoặc đã sang vòng sau, đối chiếu cổng hoặc bằng chứng email đã được cấp quyền. Giữ dòng trong lúc chưa rõ kết quả. Khi có nhiều mã cho cùng vai trò, xác minh danh tính hồ sơ trước khi thêm dòng.

1. Chạy `sheet-pending --directory "<data-dir>" --id <application-id>` sau khi lưu thay đổi. Bỏ `--id` để lấy tất cả lượt đang chờ. Dùng `--audit` khi cần đối chiếu hồ sơ đã xác nhận sau khi dòng bị sửa hoặc xóa. Mỗi lượt có `id`, `revision` và `values`. Đích ghi ở `binding`. Mỗi tab nên chỉ có một tiến trình đồng bộ đang ghi để tránh cạnh tranh giữa thao tác tìm và tạo dòng.
2. Xác minh tiêu đề và tìm mã chính xác trong cột A. Đọc hết các dải có dữ liệu nếu cần kiểm tra sự vắng mặt của mã. Giữ ánh xạ mã → số dòng trong lô và kiểm tra lại nếu tab vừa sắp xếp hoặc thay đổi.
3. Khi tìm một dòng, cập nhật ô thay đổi trên dòng đó. Khi mã chưa tồn tại, thêm một dòng. Khi có nhiều dòng cùng mã, giữ chúng và báo số dòng để đối chiếu. Giữ cột riêng, ghi chú, bộ lọc và định dạng. Báo ô bị ảnh hưởng nếu công thức hoặc quy tắc kiểm tra dữ liệu xung đột với vùng cần ghi.
4. Ghi chuỗi với `valueInputOption=RAW` hoặc `userEnteredValue.stringValue`. Cách này giữ số 0 đầu của mã `0012` và giữ nguyên văn bản bắt đầu bằng `=`. [Thông số đầu vào của Google Sheets](https://developers.google.com/workspace/sheets/api/reference/rest/v4/ValueInputOption)
5. Đọc lại các ô đã quản lý và so với `values`. Coi ô trống là chuỗi rỗng. Chỉ xác nhận `revision` của dữ liệu vừa kiểm tra.

```text
python3 "<skill-dir>/scripts/application_tracker.py" sheet-ack --directory "<data-dir>" --id <application-id> --revision <revision-đã-kiểm-tra>
```

Nếu tracker báo revision đã cũ, đọc phiên bản đang chờ và đồng bộ bản mới tới đích hiện hành. Nếu kết nối ngắt giữa chừng, tìm mã và đọc lại dòng trước khi thử ghi. Khi quyền truy cập bị mất, giữ các cập nhật đang chờ và tiếp tục sau khi có lại quyền.

Báo riêng kết quả nộp và kết quả đồng bộ. Ví dụ “Cổng đã xác nhận hồ sơ. Google Sheets đang chờ kết nối lại.” Với email, chữ `submitted` trên Sheet phản ánh đã có bằng chứng gửi theo tracker. Chi tiết xác nhận của nhà tuyển dụng nằm trong packet cục bộ. Xử lý chỉnh sửa trực tiếp trên Sheet như ghi chú của người dùng cho đến khi có yêu cầu cập nhật và bằng chứng cho trạng thái cục bộ.
