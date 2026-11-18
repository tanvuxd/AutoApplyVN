# Tìm và kiểm tra việc làm tại Việt Nam

Ưu tiên ngành, cấp bậc, địa điểm và lịch làm việc mà ứng viên đã xác nhận. Dùng các địa chỉ bên dưới để bắt đầu tìm kiếm. Danh mục nguồn được kiểm tra ngày 18/11/2026. Hãy mở trang gốc trong mỗi đợt tìm để kiểm tra tin còn nhận hồ sơ.

## Nguồn tìm việc

| Nguồn | Phạm vi |
|---|---|
| [TopCV](https://www.topcv.vn/viec-lam/) | Nhiều ngành và cấp bậc. Dùng bộ lọc địa điểm, kinh nghiệm, hình thức làm việc và mức lương theo nhu cầu. |
| [VietnamWorks](https://www.vietnamworks.com/tim-viec-lam) | Việc làm nhiều ngành. Kiểm tra ngôn ngữ và địa điểm trên từng tin. |
| [CareerViet](https://careerviet.vn/viec-lam/tat-ca-viec-lam-sortdv-vi.html) | Việc làm phổ thông đến quản lý. So khớp các tin được đăng lại với mã tuyển dụng hoặc trang gốc. |
| [ITviec](https://itviec.com/viec-lam/) | Việc làm công nghệ. Một số tin yêu cầu đăng nhập để xem lương. |
| [Glints Việt Nam](https://glints.com/vn/viec-lam) | Thực tập, bán thời gian, toàn thời gian và từ xa. Xác nhận khu vực được phép làm từ xa. |
| [LinkedIn Jobs Việt Nam](https://www.linkedin.com/jobs/search/?location=Vietnam) | Tìm thủ công theo từ khóa, địa điểm và cấp bậc. Mở trang công ty hoặc đường dẫn nộp hồ sơ được công bố. |
| [Sàn giao dịch việc làm quốc gia](https://vieclam.gov.vn/) | Kênh do Bộ Nội vụ triển khai. Dùng trình duyệt và kiểm tra trang tuyển dụng của đơn vị đăng tin. [Thông tin ra mắt](https://vista.gov.vn/vi/news/khoa-hoc-nhan-van/bo-noi-vu-khai-truong-san-giao-dich-viec-lam-quoc-gia-12948.html). |
| [Cổng việc làm UEH](https://vieclam.ueh.edu.vn/) và [cổng việc làm NEU](https://jobs.neu.edu.vn/) | Nguồn thực tập và việc làm cho sinh viên. Xem thêm cổng của trường mà ứng viên đang học hoặc đã tốt nghiệp, cùng điều kiện sử dụng của trường. |
| [Tuyển dụng Viettel](https://tuyendung.viettel.vn/recruitment-information/search) và [Unilever Việt Nam](https://careers.unilever.com/en/vietnam) | Ví dụ trang tuyển dụng của nhà tuyển dụng. Kiểm tra trang chương trình và đợt tuyển tương ứng, nhất là các chương trình thực tập và quản trị viên tập sự. |

Tìm thủ công trên các bảng việc làm và dùng trang tuyển dụng chính thức để xác minh. Khi gặp trang yêu cầu đăng nhập hoặc CAPTCHA, chuyển bước đó cho người dùng và tiếp tục trên các nguồn có thể truy cập. Điều kiện giao dịch TopCV mô tả API dành cho nhà tuyển dụng có quy trình thỏa thuận bảo mật. LinkedIn công bố quy định về truy cập tự động. [Điều kiện TopCV](https://www.topcv.vn/dieu-kien-giao-dich-chung), [quy định LinkedIn](https://www.linkedin.com/help/linkedin/answer/a1341543).

## Tìm theo bảng tuyển dụng công khai của công ty

`scripts/discover_jobs.py` đọc API danh sách công khai của Greenhouse (`greenhouse`), Lever toàn cầu (`lever`), Lever khu vực EU (`lever-eu`) hoặc Ashby (`ashby`). Lấy mã bảng từ đường dẫn tuyển dụng của công ty, ví dụ `lalamove` trong `jobs.lever.co/lalamove`. Mỗi lượt chạy gửi một yêu cầu GET đến API, chỉ truyền mã bảng. Tên công ty và bộ lọc được dùng trên máy người chạy. [Greenhouse Job Board API](https://docs.greenhouse.io/job-board.html), [Lever Postings API](https://github.com/lever/postings-api), [Ashby Job Postings API](https://developers.ashbyhq.com/docs/public-job-posting-api).

Ví dụ chạy từ thư mục gốc. Các mã bảng dưới đây đã trả kết quả có địa điểm ở Việt Nam ngày 18/11/2026.

```powershell
python -X utf8 auto-vn-applications/scripts/discover_jobs.py lever lalamove --employer Lalamove
python -X utf8 auto-vn-applications/scripts/discover_jobs.py lever gradion --employer GRADION --location "Đà Nẵng" --location "Bắc Ninh"
python -X utf8 auto-vn-applications/scripts/discover_jobs.py greenhouse castrol --employer Castrol --keyword Sales --limit 5
python -X utf8 auto-vn-applications/scripts/discover_jobs.py ashby overview --employer Overview --location "Bắc Ninh"
python -X utf8 auto-vn-applications/scripts/discover_jobs.py ashby 42dot --employer 42dot
```

- Bộ lọc mặc định tìm tên địa điểm Việt Nam trong dữ liệu vị trí. Nó cũng dùng mã quốc gia `VN` của Lever và trường quốc gia hoặc địa chỉ chính hoặc phụ từ Ashby. Có thể nhập có dấu hoặc không dấu. `--location` thay bộ lọc mặc định và có thể lặp lại để chọn một trong các địa điểm. Dùng tên khác của một địa điểm nếu bảng ghi khác, chẳng hạn `--location "Đà Nẵng" --location Danang`.
- `--keyword` khớp nguyên từ hoặc cụm từ liên tiếp trong chức danh. Bộ lọc chấp nhận cách gõ có dấu hoặc không dấu. Lặp lại để chọn tin khớp bất kỳ cụm nào, ví dụ `--keyword Intern --keyword Internship --keyword "Thực tập sinh"`. `--limit` giới hạn số tin xuất từ 1 đến 100. `matched_postings` cho biết tổng tin khớp trong phản hồi. `unusable_postings` đếm các mục thiếu mã tin, chức danh hoặc liên kết ứng tuyển hợp lệ. Kết quả rỗng chỉ phản ánh bảng và bộ lọc đã dùng.
- JSON ghi mã tin nguồn, địa điểm nguyên văn, nơi đã khớp, liên kết nguồn và thời điểm đọc theo UTC. Mở liên kết `discovery_urls` để xem mô tả và `application_url` để kiểm tra trạng thái nhận hồ sơ. `live_state` là `unverified` cho tới khi kiểm tra trang thật. Ghi `deadline_source_text` nếu API có công bố, rồi đối chiếu với tin gốc. `posting_kind` có thể là `prospect` nếu Greenhouse đánh dấu đây là trang thu nhận hồ sơ quan tâm.
- Kết quả Ashby gồm các tin được đánh dấu hiển thị công khai trên bảng. Xác minh hạn nộp và kênh nhận hồ sơ trên tin gốc. Lượt kiểm tra ngày 18/11 tìm được tin tại Bắc Ninh của Overview, tin tại TP.HCM của 42dot và tin tại TP.HCM của Airwallex. Airwallex hướng dẫn ứng viên nộp qua trang tuyển dụng của hãng hoặc trang LinkedIn chính thức. [Overview](https://jobs.ashbyhq.com/overview), [42dot](https://jobs.ashbyhq.com/42dot), [Airwallex](https://careers.airwallex.com/job/51493378-715f-4cfa-a80c-d0a7ba799ff5/go-to-market-partnerships-manager-sme-growth/).
- Với Lever và Ashby, công cụ đối chiếu mã bảng và mã bài đăng trong link trả về. Khi link tới form trỏ sang tin khác, kết quả dùng link tin đã khớp để người dùng kiểm tra lại.
- Mỗi lượt chạy đọc tối đa 8 MiB dữ liệu. Bảng lớn như `bjakcareer` có thể vượt giới hạn. Khi nguồn gặp lỗi mạng, giới hạn truy cập, dữ liệu quá lớn hoặc cấu trúc thay đổi, mở bảng tuyển dụng công khai trong trình duyệt để tiếp tục. Lever hỗ trợ phân trang cho bảng công khai. Dùng `board_postings` để biết số tin trong phản hồi đã nhận.

### Đưa tin đã chọn vào tracker

Lệnh tìm việc in JSON ra màn hình theo mặc định. Dùng `--output` để ghi kết quả vào tệp JSON UTF-8 mới trong một thư mục đã có. Chọn mã `source_posting_id` trong kết quả và điền nhãn đợt tuyển đã xác nhận. `--posting-id` có thể lặp lại cho các tin cùng đợt.

```powershell
python -X utf8 auto-vn-applications/scripts/application_tracker.py init --directory application-data
python -X utf8 auto-vn-applications/scripts/discover_jobs.py lever lalamove --employer Lalamove --output application-data/tin-lalamove.json
python -X utf8 auto-vn-applications/scripts/application_tracker.py import-discovery --directory application-data --input application-data/tin-lalamove.json --posting-id "<source_posting_id>" --intake "<đợt tuyển>" --dry-run
```

Xem trước bằng `--dry-run`. Sau khi kiểm tra tin gốc và các mã đã chọn, chạy lại lệnh nhập với các tham số đã duyệt, bỏ `--dry-run`. Tracker thêm tin vào danh sách `shortlisted` và dùng lại hồ sơ đã tồn tại khi phát hiện tin trùng. Tệp nhập có giới hạn 1 MiB. Nếu cần, dùng `--limit` hoặc lọc cụ thể hơn để tạo tệp nhỏ hơn.

## Từ khóa tiếng Việt và tiếng Anh

| Nhu cầu | Cụm tìm kiếm |
|---|---|
| Thực tập | `thực tập sinh`, `thực tập tốt nghiệp`, `intern`, `internship` |
| Mới tốt nghiệp | `mới tốt nghiệp`, `fresher`, `fresh graduate`, `graduate program`, `entry level` |
| Chương trình phát triển nhân sự | `quản trị viên tập sự`, `management trainee`, `young talent`, `future leaders` |
| Việc làm chính thức | Tên chức danh ở cả hai ngôn ngữ, ví dụ `phân tích dữ liệu`, `data analyst` hoặc `kế toán tổng hợp`, `general accountant`. |
| Lịch và nơi làm việc | `toàn thời gian`, `bán thời gian`, `từ xa`, `hybrid`, `TP.HCM`, `Hồ Chí Minh`, `Hanoi`, `Đà Nẵng`, tên tỉnh, khu công nghiệp hoặc văn phòng cụ thể. |

Ghép ngành hoặc chức danh với địa điểm và hình thức làm việc. Thêm năm tuyển nếu đó là chương trình theo đợt, ví dụ `"quản trị viên tập sự" marketing 2027` hoặc `site:itviec.com "data analyst" "Đà Nẵng"`. Thử cả tên địa danh hiện hành và tên mà nhà tuyển dụng dùng trong tin. Lưu địa điểm nguyên văn và xác minh cơ sở làm việc đối với tin ghi nhiều tỉnh, nhiều điểm làm việc hoặc `Remote`.

## Xác minh tin và điều kiện ứng tuyển

1. Giữ URL phát hiện và URL nhận hồ sơ. Ghi nhà tuyển dụng, vị trí, mã tuyển dụng, địa điểm, loại hình hợp đồng hoặc chương trình, ngày bắt đầu và trạng thái hiện tại. Với ứng tuyển qua một bảng việc làm, đối chiếu trang công ty và tin gốc trước khi dùng mẫu của bảng đó. Giữ nguồn và điểm khác nhau nếu tin, thông báo chương trình và trang ứng tuyển mâu thuẫn.
2. Ghi hạn nộp nguyên văn và ngày kiểm tra có múi giờ. Trong phần trình bày tiếng Việt, hiển thị `dd/mm/yyyy`. Với giờ Việt Nam đã được xác định, dùng `Asia/Ho_Chi_Minh` hoặc `+07:00`. Nếu nguồn chỉ có ngày, để trống giờ. Nếu nguồn không nêu múi giờ, đánh dấu chưa rõ. Kiểm tra lại mô tả `còn N ngày`, tuyển liên tục hoặc đóng sớm trước khi nộp.
3. Ghi lương và phụ cấp theo đơn vị, kỳ trả và cách ghi của nguồn. Ví dụ `15–20 triệu ₫/tháng, gross` chỉ khi tin xác nhận gross. Giữ nguyên `thỏa thuận` hoặc `chưa công bố` khi nguồn ghi như vậy. Phân biệt thực tập có trợ cấp, việc làm trả lương, tình nguyện, chương trình đào tạo có phí và thu hồ sơ quan tâm. Nếu tin yêu cầu đóng phí hoặc đặt cọc, xác minh kênh chính thức của doanh nghiệp trước khi đưa hồ sơ hay tiền.
4. Kiểm tra từng điều kiện bắt buộc bằng dữ liệu ứng viên đã xác nhận. Ví dụ ngành học, năm học, ngày tốt nghiệp, số tháng kinh nghiệm, khả năng làm toàn thời gian, thời gian cam kết, ngoại ngữ, giấy giới thiệu của trường và điều kiện được phép làm việc nếu tin nêu. Ngưỡng GPA giữ đúng thang điểm và cách tính của nhà tuyển dụng. Chỉ đánh giá theo điều kiện công bố của vị trí cụ thể. Cần thêm thông tin khi hồ sơ hoặc nguồn chưa đủ để kết luận.
5. Tra cứu lịch sử trong tracker theo mã tuyển dụng hoặc URL gốc trước khi tạo hồ sơ. Nếu thiếu mã, so sánh nhà tuyển dụng, chức danh, đợt, địa điểm và nhóm tuyển dụng. Giữ các URL khác nhau làm bằng chứng cho cùng một tin khi đã xác định trùng. Với chương trình nhiều nguyện vọng, kiểm tra quy định nộp hồ sơ trong cùng kỳ tuyển.

Khi trả danh sách, cung cấp vị trí và nhà tuyển dụng, nơi làm việc, loại công việc, hạn nộp kèm độ chắc chắn, trạng thái nhận hồ sơ, điều kiện đã xác minh, lý do phù hợp và liên kết. Nếu cần, chỉ rõ nơi có thông tin ngày hoặc địa điểm đang mâu thuẫn và nguồn nào chưa thể mở.

## Đọc hạn nộp từ trích đoạn

Lệnh cục bộ nhận một đoạn ghi hạn và trả về đối tượng `deadline` phù hợp với packet. Lệnh hiểu ngày `DD/MM/YYYY`, ngày ISO và cách ghi “ngày 27 tháng 11 năm 2026”, cùng giờ dạng `17:30`, `17h30` hoặc “lúc 17 giờ 30”.

```powershell
python -X utf8 auto-vn-applications/scripts/parse_deadline.py "Hạn lúc 17 giờ 30 ngày 27/11/2026 (GMT+7)." --source-url "https://employer.example/jobs/123"
```

Cung cấp `--source-timezone Asia/Ho_Chi_Minh` khi đã tìm thấy nguồn riêng xác nhận múi giờ Việt Nam cho hạn đó. Trường chưa rõ để `null`. Nếu có nhiều ngày, giờ hoặc múi giờ khác nhau, xem `issues` rồi quay lại tin gốc để xác định phần nói về hạn nộp. Đoạn chỉ ghi “còn 3 ngày” hoặc “đến khi tuyển đủ” vẫn cần xác minh ngày nếu nhà tuyển dụng đã công bố.
