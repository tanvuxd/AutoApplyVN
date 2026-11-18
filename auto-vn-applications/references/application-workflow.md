# Hồ sơ, gói ứng tuyển và tracker

## Thư mục dữ liệu

Dùng cùng một thư mục riêng khi chuyển giữa Codex và Claude Code. Thư mục cài skill chứa mã, hướng dẫn và mẫu trống.

```text
application-data/
  profile.json
  applications.json
  documents/
    master-cv.docx
    transcript.pdf
  applications/
    <application-id>/
      packet.json
      tailored-cv.pdf
      review.md
      confirmation.txt
```

Dùng mã đầy đủ do tracker trả về. Chọn định dạng tệp theo tin tuyển dụng. Tạo tệp xác nhận khi có bằng chứng thực tế. Giữ CV gốc và chỉ đặt bản sao tài liệu cần dùng trong mỗi thư mục ứng tuyển.

## Hồ sơ ứng viên

Điền [mẫu profile](../assets/profile.template.json) bằng dữ kiện đã xác nhận. Giữ `null` cho điều chưa rõ. Gộp câu hỏi còn thiếu theo mức độ ảnh hưởng. Để tìm việc thường cần ngành, thời điểm hoàn thành, địa điểm và lịch rảnh trước khi cần thông tin liên hệ.

- `person` lưu tên và thông tin liên hệ dưới dạng chuỗi. Dùng `legal_name` cho Họ và tên, `family_name` cho Họ, `middle_name` cho Tên đệm và `given_name` cho Tên, theo thông tin ứng viên cung cấp. Giữ dấu và cách viết của ứng viên. Khi chỉ có họ tên đầy đủ, xin các phần tên nếu cổng bắt buộc nhập riêng. Dùng `province_or_municipality` và `ward_or_commune` theo địa chỉ người dùng xác nhận. Giữ điện thoại và mã bưu chính dưới dạng chuỗi để giữ số 0 đầu.
- `education` có một mục cho mỗi chương trình, gồm `institution`, `degree`, `major`, `qualification_level`, `start_date`, `expected_completion_date`, `actual_completion_date`, `graduation_ceremony_date`, `academic_result`, `academic_scale` và `evidence_ids`. Dùng `YYYY-MM-DD` nếu biết chính xác ngày, `YYYY-MM` nếu chỉ biết tháng. Lưu năm học hoặc tình trạng sinh viên theo mốc thực tế nếu JD cần. Giữ điểm và thang điểm đúng như bảng điểm, kể cả năm hoặc kỳ áp dụng.
- `work_rights` chỉ dùng tình trạng, điều kiện hiện tại và ngày hết hạn khi ứng viên đã xác nhận. Giữ riêng quốc tịch, nơi cư trú, quyền làm việc, giấy tờ và nhu cầu bảo lãnh hiện tại hoặc sau này. Dùng dữ kiện phù hợp với câu hỏi của từng nhà tuyển dụng.
- `preferences` lưu nhóm vai trò, ngành, nơi làm việc, ngày có thể bắt đầu, thời lượng và điều kiện loại trừ. Dùng `application_languages` cho ngôn ngữ hồ sơ. Ghi số ngày hoặc giờ rảnh mỗi tuần ở `days_per_week_available` và `hours_per_week_available`. Ghi lịch có thể đi làm và yêu cầu lên văn phòng ở `schedule_in_users_words`, giấy giới thiệu/xác nhận ở `internship_paperwork_in_users_words`. Ghi nguyên kỳ vọng lương hoặc phụ cấp, với đơn vị, kỳ trả và cách tính khi có. Quyền gửi hồ sơ dựa vào yêu cầu hiện hành của người dùng.
- `documents` lưu đường dẫn tuyệt đối hoặc đường dẫn tương đối với thư mục dữ liệu. Kiểm tra sự tồn tại của tệp trước khi dùng.
- `evidence` gồm các mục như `{ "id": "ev-thoi-gian-tot-nghiep", "source": "documents/transcript.pdf trang 1", "summary": "Xác nhận mốc hoàn thành chương trình", "verified": true }`. Dùng nguồn cụ thể, ví dụ trang tài liệu hoặc xác nhận của ứng viên có ngày. Chỉ đánh `verified` sau khi kiểm tra. Đọc lại nguồn để chắc rằng nó thực sự làm căn cứ cho câu trả lời.
- `experience_examples` lưu `id`, `topic`, `situation`, `task`, `action`, `result`, `skills` và `evidence_ids`. Giữ đúng phần đóng góp cá nhân và chỉ dùng chỉ số có căn cứ.
- `standard_answers` lưu `prompt`, `answer`, `context`, `evidence_ids` và `confirmed_at`. Dùng lại khi nội dung câu hỏi và hoàn cảnh vẫn phù hợp.
- `optional_disclosures` lưu lựa chọn tự nguyện do người dùng cung cấp. `unresolved_facts` lưu dữ kiện vướng, nguồn liên quan và hồ sơ bị ảnh hưởng.

Khi chuyển từ hồ sơ AutoApplyAU, đối chiếu ý nghĩa từng trường. Giữ dữ kiện cá nhân còn đúng và xác minh lại mục tiêu thị trường, địa chỉ, quyền làm việc, thang điểm, lịch và loại chương trình trước khi dùng. Chỉ đưa vào công cụ điền các dữ kiện cần cho ứng tuyển. Mật khẩu, MFA, CCCD, hộ chiếu và giấy tờ nhạy cảm cần được người dùng xử lý trực tiếp khi một quy trình đã xác minh yêu cầu.

## Tin tuyển dụng và gói ứng tuyển

Bắt đầu từ [mẫu packet](../assets/packet.template.json) và dùng `application_id` do tracker trả về. Lưu công ty, vai trò, loại chương trình, địa điểm, đợt, mã, link phát hiện, link ứng tuyển đã kiểm tra, trạng thái tin và thời điểm kiểm tra trong `opportunity`. Dùng `work_mode` cho hình thức làm việc, `application_language` cho ngôn ngữ hồ sơ và `compensation_in_source_words` cho nguyên văn thông tin lương hoặc phụ cấp. `deadline` giữ nguyên văn, nguồn và các phần ngày, giờ, múi giờ biết được. Nếu công ty có giới hạn số đơn, lưu chính sách và ngày kiểm tra. Nếu chưa tìm thấy chính sách công bố, ghi đúng tình trạng đó.

`eligibility.status` nhận `eligible`, `ineligible` hoặc `needs-clarification`. Mỗi tiêu chí cần đúng yêu cầu bắt buộc của nhà tuyển dụng và có nguồn tương ứng.

```json
{
  "criterion": "Có thể làm tại văn phòng tối thiểu 3 ngày mỗi tuần",
  "verdict": "met",
  "applicant_evidence_ids": ["ev-lich-lam"],
  "source_url": "https://employer.example/careers/requisition-024"
}
```

Dùng `not-met` hoặc `unknown` theo dữ kiện. Với `met`, lưu nguồn của yêu cầu và bằng chứng ứng viên thực sự đáp ứng. Bao phủ từng điều kiện bắt buộc, kể cả lịch, ngoại ngữ và tiêu chí về giấy tờ hay quyền làm việc khi có. Nếu đã xác minh nguồn chính thức cho vị trí thực sự không có điều kiện bắt buộc, để `criteria` trống và ghi URL đó vào `no_mandatory_criteria_source_url`. Nếu JD và cổng nộp khác nhau, lưu cả hai và giải quyết điều kiện còn mâu thuẫn trước khi kết luận đủ điều kiện.

`documents` ghi mục đích, đường dẫn thật, phiên bản và vấn đề còn vướng của tệp. `questions` ghi câu hỏi, giới hạn và dữ kiện đã dùng.

```json
{
  "id": "q-trai-nghiem",
  "prompt": "Hãy kể về một lần bạn phối hợp để hoàn thành dự án đúng hạn.",
  "kind": "competency",
  "required": true,
  "answer": null,
  "max_words": 250,
  "max_characters": null,
  "evidence_ids": [],
  "needs_user_input": true
}
```

`kind` nhận `factual`, `competency`, `motivation`, `self-report` hoặc `other`. Câu đã điền thuộc `factual` hay `competency` cần ít nhất một mã bằng chứng đã kiểm tra. Với câu động lực, dựa trên mục tiêu thực của ứng viên và thông tin công ty có nguồn. Với câu tự khai, dùng lựa chọn của ứng viên. Ghi số từ hoặc ký tự đúng theo trường thực tế.

`blockers` ghi việc còn vướng. Cập nhật `review` sau khi kiểm tra trường và tệp, hoặc khi đã xác nhận vị trí không yêu cầu tệp. Một danh sách câu hỏi trống vẫn cần đối chiếu với biểu mẫu hoặc chỉ dẫn hiện hành. Với email, ghi chi tiết đích nhận, quy cách chủ đề, nội dung và tệp đã kiểm tra trong `review.md`. Chỉ lưu thời gian thử gửi hoặc xác nhận sau khi chúng thực sự xảy ra.

## Kiểm tra gói ứng tuyển

Các script tracker và kiểm hồ sơ dùng thư viện chuẩn Python 3.10+ và đọc dữ liệu trên máy. Dùng `python3` hoặc `py -3` nếu có Python Launcher trên Windows.

```text
python3 "<skill-dir>/scripts/check_packet.py" "<data-dir>/applications/<id>/packet.json" --profile "<data-dir>/profile.json"
```

| Mã thoát | Kết quả |
| --- | --- |
| `0` | Đạt các kiểm tra cấu trúc, mã bằng chứng và độ dài đã triển khai. |
| `1` | Còn nội dung hoặc điều kiện sẵn sàng cần xử lý. |
| `2` | Dữ liệu sai định dạng hoặc lỗi đọc tệp. |

Kết quả kiểm tra trả mã câu hỏi, bộ đếm và lỗi mà giữ nội dung câu trả lời trong hồ sơ cục bộ. Trình kiểm đếm từ theo khoảng trắng và ký tự Unicode. Dùng giới hạn và bộ đếm trên biểu mẫu để kiểm tra lần cuối. Xác minh riêng từng dữ kiện, điều kiện, tệp, đích và quyền gửi.

Khi chuẩn bị gửi, thêm `--for-submission` sau khi đã kiểm tra trực tiếp. Đặt `opportunity.live_state` là `open`, ghi URL và thời điểm xác minh có múi giờ vào `application_url` và `checked_at`. Đặt `submission.channel` là `portal` hoặc `email`. Trong `review`, ghi `reviewed_at` có múi giờ và đặt `uploads_verified` sau khi kiểm tra tệp. Đặt `portal_fields_inspected` cho cổng nộp hoặc `email_destination_verified` cho email sau khi đối chiếu thực tế. Cờ này đọc metadata cục bộ. Vẫn kiểm tra lại tình trạng trực tiếp và quyền gửi trong phiên.

## Lệnh tracker

```text
python3 "<skill-dir>/scripts/application_tracker.py" init --directory "<data-dir>" --with-profile
python3 "<skill-dir>/scripts/application_tracker.py" add --directory "<data-dir>" --employer "Công ty Ví Dụ" --program "Thực tập phân tích dữ liệu" --intake "2027-Q1" --url "https://employer.example/careers/requisition-024"
python3 "<skill-dir>/scripts/application_tracker.py" list --directory "<data-dir>"
python3 "<skill-dir>/scripts/application_tracker.py" import-discovery --directory "<data-dir>" --input "<leads.json>" --posting-id "<source_posting_id>" --intake "2027-Q1" --dry-run
python3 "<skill-dir>/scripts/application_tracker.py" agenda --directory "<data-dir>" --days 7
python3 "<skill-dir>/scripts/application_tracker.py" update --directory "<data-dir>" --id <id> --expect-status shortlisted --status drafting
python3 "<skill-dir>/scripts/application_tracker.py" update --directory "<data-dir>" --id <id> --expect-status drafting --status ready
python3 "<skill-dir>/scripts/application_tracker.py" update --directory "<data-dir>" --id <id> --expect-status ready --status filled
python3 "<skill-dir>/scripts/application_tracker.py" update --directory "<data-dir>" --id <id> --expect-status filled --status submission-pending
python3 "<skill-dir>/scripts/application_tracker.py" update --directory "<data-dir>" --id <id> --expect-status submission-pending --status submitted --confirmation "<xác nhận thực tế đã quan sát>" --evidence-url "https://employer.example/candidate/applications"
python3 "<skill-dir>/scripts/application_tracker.py" export --directory "<data-dir>" --output "<đường-dẫn-mới>.csv"
```

Thay các phần trong dấu `< >` bằng giá trị thật và đặt đường dẫn hoặc văn bản trong dấu nháy. Cung cấp `--location`, `--program-type`, `--stream` và `--requisition-id` khi biết. Dùng `--url` là link HTTP(S) ổn định đúng vai trò, không chứa token, link đăng nhập hoặc thông tin phiên. Với hồ sơ gửi email, dùng link tin chính thức theo vị trí. Chỉ dùng `--public-url` khi đã xác minh đó là tin công khai có thể chia sẻ lên Sheet. `--evidence-url` nhận HTTP(S). Dùng `--evidence-file "xac-nhan.txt"` nếu bằng chứng là tệp trong `applications/<id>/`. Tracker lưu đường dẫn tương đối trong lịch sử cục bộ.

Trạng thái khả dụng gồm `shortlisted`, `researching`, `needs-info`, `drafting`, `ready`, `filled`, `submission-pending`, `submitted`, `submission-unknown`, `assessment`, `interview`, `offer`, `rejected`, `withdrawn` và `closed`. Dùng trạng thái quan sát gần nhất cho `--expect-status`. Nếu kết quả gửi mơ hồ, dùng `--expect-status submission-pending --status submission-unknown`. Khi tracker báo khóa, sai trạng thái, lần gửi đang chờ hoặc mất phản hồi, đọc lại hồ sơ trước mọi thao tác gửi.

`import-discovery` đọc kết quả JSON của công cụ tìm tin và lưu những `--posting-id` được chọn làm `shortlisted`. Có thể lặp cờ để chọn nhiều tin trong cùng đợt. Kiểm tra trước với `--dry-run` và bỏ cờ đó để ghi. Dùng nhãn đợt thực tế hoặc nhãn quản lý cục bộ đã thống nhất. Đối chiếu nguồn gốc và tạo packet sau khi chọn tin. Các trường để chia sẻ lên Sheet vẫn cần được xác minh riêng.

`agenda` đọc các packet đã lưu mà không ghi tệp. Với ngày có link nguồn hợp lệ và múi giờ Việt Nam được nhận diện, nó nhóm hạn theo ngày đã qua, hôm nay, trong khung đã chọn hoặc xa hơn. Trong cùng ngày, hạn có giờ đã ghi được sắp theo thứ tự giờ. Kết quả giữ trống giờ và khả năng đóng sớm khi nguồn chưa xác nhận. Lệnh cũng trả danh sách hạn cần kiểm tra và lần gửi đang chờ hoặc chưa rõ. Dùng `--as-of YYYY-MM-DD` khi cần chạy lại theo một ngày cụ thể. Kiểm tra lại tin gốc trước khi quyết định nộp.

Tracker đối chiếu mã bài đăng của từng bảng, công ty, vai trò, đợt, chuyên nhánh, nơi làm việc, mã tuyển dụng và link ứng tuyển đã chuẩn hóa. Nó bỏ các tham số theo dõi thông dụng và giữ tham số, fragment xác định tin. Kiểm tra thủ công khi cùng một tin có tên/link khác nhau, một link dẫn về cổng chung hoặc công ty dùng lại link cho đợt mới. Một lượt thêm trùng trả lại hồ sơ cũ và có thể bổ sung link công khai đầu tiên đã xác minh.

Tracker khóa ghi độc quyền và thay thế tệp nguyên tử. Đợi phiên đang ghi hoặc xác minh phiên đã dừng trước khi xử lý khóa. Khi gặp tệp lỗi, giữ nguyên dữ liệu để kiểm tra. Xuất CSV vào tệp mới và dùng giá trị an toàn với công thức. Dữ liệu cục bộ là văn bản thuần. Giữ tracker ngoài nơi chia sẻ mã nguồn và bảo vệ như CV gốc.

Tùy chọn `--with-profile` tạo hồ sơ mẫu khi thư mục chưa có `profile.json`. Với CSV để chia sẻ, thêm `--share-summary` để chọn các cột tóm tắt như trên Google Sheets. Link công khai có trong bản tóm tắt nếu đã xác minh và lưu từ trước. Link nộp riêng và biên nhận nằm trong bản xuất đầy đủ.

`submitted` cần thông tin xác nhận đã quan sát. Khi một lần gửi ở trạng thái chờ hoặc chưa rõ, cần ghi nhận bằng chứng đối chiếu nguồn tương ứng trước khi quay về trạng thái chỉnh sửa. Với lần thử cũ do ứng viên báo và tracker chưa có, dùng `submission-unknown` kèm `--note` ghi rõ lời báo. Giữ hồ sơ đã gửi hoặc đã tiến sang vòng sau ở đúng tiến độ. Cập nhật Sheet theo [quy trình đồng bộ](google-sheets.md) sau khi lưu cục bộ.

## Luyện tập và các vòng sau

Tạo bài luyện gốc, giờ làm và phản hồi nếu người dùng yêu cầu. Với câu hỏi tự đánh giá, giúp họ hiểu câu chữ và lựa chọn đúng với bản thân.

Đọc quy định trợ giúp của bài đánh giá thật. Chỉ tham gia phạm vi được bài đánh giá cho phép và người dùng giao. Nếu có yêu cầu làm bài độc lập, bàn giao phần thi hoặc phỏng vấn thật cho ứng viên. Ứng viên trực tiếp xử lý giám sát và xác minh danh tính.

Chỉ đọc email hoặc lịch, tạo lời nhắc, hay gửi phản hồi cho nhà tuyển dụng khi yêu cầu của người dùng bao gồm thao tác đó và công cụ hỗ trợ. Ghi vòng mới dựa trên thông báo thực tế. Tái sử dụng kho ví dụ đã xác nhận và thông tin mới từ công ty khi luyện phỏng vấn.
