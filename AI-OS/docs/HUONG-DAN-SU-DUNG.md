# Hướng dẫn sử dụng AI-OS 2.1 trên Windows

AI-OS bổ sung các quy trình làm việc và kỹ năng cho Codex. Bạn cài một lần cho hồ sơ Codex của mình, sau đó dùng trong các dự án và thư mục làm việc trên máy. Hướng dẫn này dùng PowerShell và giả định bạn đã có Codex CLI cùng Python 3.10 trở lên.

## Cài đặt và kiểm tra lần đầu

Mở PowerShell và chạy hai lệnh kiểm tra gói và xem trước thay đổi sau khi vào thư mục AI-OS.

```powershell
Set-Location 'C:\Users\phong\Documents\ChatGPT\Agents\AI-OS'
python -B .\ai_os.py validate
python -B .\ai_os.py install --dry-run
```

Xem lại hai đường dẫn `Codex home` và `User skill root` trong kết quả. Nếu đúng hồ sơ bạn muốn dùng, chạy lệnh cài đặt và lưu `Transaction ID` được in ra để có thể hoàn tác.

```powershell
python -B .\ai_os.py install --apply
python -B .\ai_os.py doctor
```

**CORE** là lựa chọn mặc định và có đủ bốn quy trình chính. Nếu cần skill kiểm toán repo GitHub, thêm `--profile SECURITY` vào cả lệnh xem trước và lệnh cài. Nếu hồ sơ đã có AI-OS, dùng `upgrade` thay cho `install`.

Nếu bộ cài báo `AGENTS.override.md` đang có hiệu lực, chạy lại bản xem trước với `--allow-override` để kiểm tra phương án ghép. Chỉ thêm cờ đó vào lệnh `--apply` khi bạn đã xem đúng tệp đích.

## Sử dụng trong Codex

Sau khi cài, mở phiên Codex mới từ thư mục bạn muốn làm việc. Gõ yêu cầu như bình thường để dùng **AUTO**, hoặc dán một trong các ví dụ dưới đây vào ô chat Codex.

| Việc cần làm | Ví dụ gửi trong Codex |
| --- | --- |
| Tạo công cụ mới | `$ai-os-vibe FAST. Tạo tiện ích xem TSV ở chế độ chỉ đọc và kiểm tra bằng một tệp UTF-8 mẫu.` |
| Thiết kế và làm giao diện | `$auto-ui-ux-designer Tạo màn hình quản lý tác vụ bằng tiếng Việt, có chạy và hủy, phù hợp điện thoại và desktop.` |
| Sửa lỗi trong dự án | `$ai-os-dev DEEP. Tái hiện lỗi bộ phân tích ngày, tìm nguyên nhân và chạy lại kiểm thử hồi quy sau khi sửa.` |
| Phân tích công việc | `$ai-os-work Đối chiếu số liệu trong bảng tính và viết báo cáo một trang, có nguồn và giả định.` |
| Làm nội dung | `$ai-os-content Dịch lời thoại sang tiếng Nhật, giữ thứ tự và mốc thời gian của phụ đề.` |
| Rút gọn tài liệu tham khảo | `$ai-os-context Bỏ các đoạn log lặp, giữ nguyên yêu cầu và các dòng liên quan đến lỗi.` |
| Lưu kiến thức dự án | `$ai-os-learn Ghi lệnh kiểm thử đã xác minh vào ghi chú của dự án này.` |
| Kiểm tra rủi ro | `$ai-os-guardian Xem xét quyền cần thiết và nguồn phát hành trước khi thêm công cụ này.` |
| Kiểm toán repo công khai | `$ai-os-repo-audit Đọc bản kiểm toán Gitleaks trong gói và nêu các bước xác minh còn thiếu.` |

Chọn **FAST** cho việc nhỏ, dễ hoàn tác, **STANDARD** cho công việc thông thường và **DEEP** khi cần phân tích kỹ hoặc có rủi ro cao. AI-OS mặc định dùng STANDARD và trả lời theo kiểu COMPACT. Bạn có thể yêu cầu NORMAL khi cần giải thích đầy đủ hoặc ULTRA_COMPACT khi cần câu trả lời rất ngắn.

Từ bản 2.1, AUTO, VIBE_CODE và DEVELOP chọn `auto-ui-ux-designer` khi yêu cầu liên quan đến màn hình, tương tác, responsive hoặc lỗi hiển thị. Bạn có thể mô tả chức năng, đối tượng dùng và thiết bị cần hỗ trợ để Codex tự chọn hướng thiết kế. [Cách dùng và kết quả kiểm tra UI](UI-UX-VI.md)

Để áp dụng lệnh kiểm thử hoặc quy ước riêng cho một dự án, ghi chúng vào `AGENTS.md` của dự án. Với tùy chọn cá nhân dùng chung, đặt nội dung ngoài khối AI-OS được đánh dấu trong tệp hướng dẫn global để bộ cài có thể giữ lại khi nâng cấp.

## Quét bí mật và chọn ngữ cảnh cục bộ

Chạy từ thư mục AI-OS. Thay `C:\DuAn\BaoCao` và `README.md` bằng thư mục dự án và tệp bạn muốn kiểm tra. Mỗi `--path` tính từ thư mục dự án.

```powershell
$duAn = 'C:\DuAn\BaoCao'
$baoMat = '.\skills\ai-os-guardian\scripts\security_gate.py'

python -B $baoMat scan-secrets --workspace $duAn --path README.md
python -B $baoMat pack-context --workspace $duAn --path README.md
```

Nếu muốn quét nội dung đã đưa vào Git index bằng `git add`, dùng `--staged` thay cho `--path`. Chế độ này cần Git và repo có thư mục `.git` cục bộ.

```powershell
python -B $baoMat scan-secrets --workspace $duAn --staged
```

| Kết quả quét | Cách đọc |
| --- | --- |
| `NO_MATCHES` | Trình quét cục bộ không tìm thấy mẫu khớp trong phạm vi đã đọc. |
| `FINDINGS` | Kiểm tra tệp, dòng và quy tắc được báo. Báo cáo chỉ hiển thị thông tin định vị phát hiện. |
| `INCOMPLETE` hoặc mã thoát `2` | Có tệp bị bỏ qua, vượt giới hạn hoặc thao tác bị từ chối. Xem lý do trước khi kết luận. |

`pack-context` xuất JSON chứa nội dung của các tệp được chọn. Giữ kết quả trong phạm vi làm việc được phép. Khi dùng `--references`, các tệp tham khảo phù hợp mới được đánh dấu để xử lý tiếp. Bước nén bằng LLMLingua cần mô hình và phụ thuộc được chuẩn bị riêng. [Chi tiết về xử lý ngữ cảnh](SECURITY.md)

## Xem kiểm toán GitHub và kiểm tra nội dung

Để đọc lại điểm từ bản kiểm toán có sẵn, hoặc lấy metadata mới của một repo đã đăng ký, dùng các lệnh sau. Lệnh thứ nhất đọc tệp trên máy. Lệnh thứ hai gửi định danh repo công khai đến GitHub.

```powershell
$kiemToan = '.\skills\ai-os-repo-audit\scripts\repo_audit.py'
python -B $kiemToan score .\security\github-audit.json
python -B $kiemToan collect --repo gitleaks/gitleaks --github-only
```

Điểm kiểm toán và trạng thái phê duyệt giúp quyết định còn cần xem xét gì trước khi cài một công cụ. Profile SECURITY cung cấp skill kiểm toán. Việc chọn profile giữ các repo ứng viên ở trạng thái phê duyệt hiện có. [Bảng kiểm toán repo](../security/repository-audit.md)

Để kiểm tra tệp phụ đề SRT, thay đường dẫn mẫu bằng tệp UTF-8 cần kiểm tra. Công cụ báo lỗi đánh số, mốc thời gian, chồng lấn hoặc lời thoại trống.

```powershell
python -B .\skills\ai-os-content\scripts\content_check.py srt 'C:\DuAn\BaoCao\phu-de.srt'
```

## Nâng cấp hoặc hoàn tác

Chạy các lệnh từ thư mục chứa gói AI-OS mới. Khi bỏ qua `--profile`, bộ cài giữ lựa chọn của hồ sơ hiện tại.

```powershell
python -B .\ai_os.py upgrade --dry-run
python -B .\ai_os.py upgrade --apply
python -B .\ai_os.py doctor
```

Để hoàn tác một lần cài hoặc nâng cấp đã hoàn thành, nhập đúng ID được in ra từ giao dịch đó. Xem kết quả của lệnh đầu trước khi chạy lệnh áp dụng.

```powershell
$giaoDich = Read-Host 'Nhap Transaction ID'
python -B .\ai_os.py rollback --transaction $giaoDich --dry-run
python -B .\ai_os.py rollback --transaction $giaoDich --apply
```

Nếu thao tác trước đó bị gián đoạn, dùng `python -B .\ai_os.py recover --apply` trên cùng hồ sơ. Để gỡ, chạy `uninstall --dry-run` trước, rồi `uninstall --apply`. Nếu từng dùng `--codex-home` hoặc `--skills-root`, truyền lại đúng các đường dẫn đó khi nâng cấp, hoàn tác hoặc gỡ.

## Khi Codex chưa hiện skill

1. Chạy `python -B .\ai_os.py doctor` trong thư mục AI-OS để kiểm tra hồ sơ, profile và tệp skill trên đĩa.
2. Mở phiên Codex mới trong đúng thư mục làm việc. Nếu thiếu `$ai-os-repo-audit`, kiểm tra hồ sơ đã chọn SECURITY.
3. Đối chiếu đường dẫn hồ sơ mà bộ cài báo với `CODEX_HOME` của phiên đang chạy. Nếu `AGENTS.override.md` được tạo sau khi cài, dùng `doctor` để kiểm tra tệp hướng dẫn đang có hiệu lực.

Trong thư mục dự án, Codex CLI có thể hiển thị phần hướng dẫn và skill nạp vào phiên.

```powershell
codex debug prompt-input 'Kiểm tra hướng dẫn hiện tại.' |
  Select-String -SimpleMatch 'AI-OS workflow defaults','- ai-os-dev:'
```
