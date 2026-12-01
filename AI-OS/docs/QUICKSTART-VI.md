# Hướng dẫn nhanh AI-OS cho Codex

Trong PowerShell, mở thư mục AI-OS, kiểm tra gói và xem các đường dẫn mà bộ cài dự kiến sửa.

```powershell
python -B .\ai_os.py validate
python -B .\ai_os.py install --dry-run
```

Khi bạn muốn cài vào hồ sơ Codex đang dùng, chạy:

```powershell
python -B .\ai_os.py install --apply
python -B .\ai_os.py doctor
```

Nếu dry run báo `AGENTS.override.md` đang có hiệu lực, dùng `--allow-override` để xem trước phương án ghép. Khi bạn đồng ý với đích và phương án đó, chạy lại với cả `--allow-override` và `--apply`.

Mở phiên Codex mới trong repo hoặc thư mục làm việc. Bạn có thể gửi yêu cầu tự nhiên để Codex chọn workflow tự động, hoặc chọn skill trực tiếp:

- **Tự động** — “Dùng AI-OS AUTO để chọn workflow và hoàn thành yêu cầu này.”
- **Vibe Coding** — `$ai-os-vibe FAST. Tạo tiện ích xem TSV chỉ đọc và kiểm tra với một tệp UTF-8.`
- **Development** — `$ai-os-dev DEEP. Tái hiện lỗi bộ phân tích ngày, sửa và chạy lại kiểm thử hồi quy.`
- **Work** — `$ai-os-work Đối chiếu tổng tiền và tạo báo cáo một trang có nguồn.`
- **Content** — `$ai-os-content Dùng profile YouTube Nhật để viết tiêu đề và mô tả cho truyện đã gửi.`
- **Context** — `$ai-os-context Loại phần tài liệu tham khảo lặp lại, giữ nguyên yêu cầu và trích dẫn.`
- **Kiến thức dự án** — `$ai-os-learn Ghi lệnh kiểm thử đã xác minh vào hồ sơ dự án này.`

Để dùng tùy chọn cho riêng một repo, thêm các lệnh build hoặc test, quy ước hoặc profile nội dung vào `AGENTS.md` hiện có của repo. Để khởi tạo ghi chú, yêu cầu Codex ngay trong dự án muốn lưu. Bạn có thể dùng cả bốn workflow trong thư mục thường ngay sau khi cài global.

Kiểm tra gói và chạy suite có Codex CLI:

```powershell
$env:AI_OS_NATIVE = '1'
python -B -m unittest discover -s .\tests -v
```

Nâng cấp từ gói mới với `python -B .\ai_os.py upgrade --dry-run`, rồi thay `--dry-run` bằng `--apply`. Để gỡ, dùng `uninstall` theo cùng quy trình. Nếu có thao tác gián đoạn, dùng `python -B .\ai_os.py recover --apply` với đúng hồ sơ đã chọn.

AI-OS 2.0 có skill `$ai-os-guardian` trong CORE. Thêm `--profile SECURITY` khi cài hoặc nâng cấp để dùng `$ai-os-repo-audit`. Lưu ID của lần cài hoặc nâng cấp. Để hoàn tác giao dịch đã hoàn thành, chạy `python -B .\ai_os.py rollback --transaction ID --dry-run`, rồi xem kết quả trước khi dùng `--apply`. [Quy trình và lệnh kiểm tra bảo mật](SECURITY-2.md)
