# Thiết kế và kiểm tra giao diện với AI-OS

AI-OS 2.1 có skill `auto-ui-ux-designer` trong CORE. Khi bạn yêu cầu tạo hoặc sửa giao diện, hướng dẫn AUTO và các workflow Vibe Coding, Development chọn skill này để phân tích luồng sử dụng, quyết định thiết kế, triển khai và kiểm tra bằng công cụ sẵn có.

## Cách dùng

Mô tả chức năng, người dùng và thiết bị cần hỗ trợ trong chat Codex. Có thể gọi trực tiếp khi muốn tập trung vào UI.

```text
$auto-ui-ux-designer Tạo màn hình quản lý tác vụ bằng tiếng Việt.
Người dùng cần nhập công việc, chạy hoặc hủy và xem lỗi.
Ưu tiên thao tác nhanh trên desktop và sử dụng được trên điện thoại.
```

```text
$ai-os-dev FAST. Sửa thông báo lỗi bị tràn ở màn hình 390 px.
Giữ nguyên màu sắc, component và nội dung của ứng dụng hiện tại.
```

Skill phân loại sản phẩm, chọn hướng bố cục và hệ thống token phù hợp. Với giao diện mới, Codex tự quyết định font, bảng màu, khoảng cách và component trong phạm vi yêu cầu. Với thay đổi nhỏ, skill dùng lại thiết kế hiện có. Chỉ tạo ghi chú thiết kế khi dự án đã bật lưu kiến thức hoặc bạn yêu cầu.

Để thêm vào hồ sơ AI-OS đã cài, mở PowerShell trong thư mục gói và kiểm tra kế hoạch nâng cấp.

```powershell
python -B .\ai_os.py upgrade --dry-run
python -B .\ai_os.py upgrade --apply
python -B .\ai_os.py doctor
```

Lưu Transaction ID để hoàn tác nếu cần, rồi mở phiên Codex mới. Nếu hồ sơ chưa có AI-OS, dùng `install` thay cho `upgrade`.

## Quy trình thiết kế

Skill xác định hành động chính và luồng quan trọng trước, rồi triển khai màn hình với các trạng thái liên quan. Kiểm tra responsive dùng các chiều rộng phù hợp từ 390, 768, 1440 và 1920 px. Kiểm tra accessibility hướng tới các tiêu chí WCAG 2.2 AA áp dụng cho thay đổi, gồm nhãn, bàn phím, focus, độ tương phản và thông báo lỗi.

UI UX Pro Max, Frontend Design, Superpowers, thư viện component và công cụ QA được dùng khi đã có, phù hợp và được phép. Gói có hướng dẫn cục bộ cho phân loại sản phẩm, thiết kế và kiểm tra khi các thành phần đó chưa có. [Kiểm toán 15 repo ứng viên UI](../security/ui-repository-audit.md)

## Bằng chứng thử nghiệm

Giao diện mẫu quản lý tác vụ dùng HTML, CSS và JavaScript cục bộ. Thiết kế dùng màu xanh đậm, nền sáng, font hệ thống và danh sách tác vụ gọn. Trạng thái chạy và hủy được mô phỏng rõ ràng trong môi trường kiểm thử.

| Kiểm tra | Kết quả và phạm vi |
| --- | --- |
| Thêm tác vụ, chạy, hủy, lọc, lỗi đầu vào | PASS qua Playwright trên Edge |
| Bàn phím | PASS cho đường Tab, Enter, focus sau thao tác và outline nhìn thấy |
| Responsive | PASS tại 390, 768, 1440 và 1920 px, chiều cao viewport 960 px |
| Kích thước điều khiển | PASS với chiều cao tối thiểu 44 px trong mẫu |
| Nhãn và phản hồi | PASS cho nhãn input/select, liên kết lỗi, vùng status và ngôn ngữ tài liệu |
| Độ tương phản | PASS cho bốn cặp màu chữ đã đo, từ 5,40 đến 13,58 |
| Visual QA | Đã xem ảnh desktop, tablet, mobile và các trạng thái được ghi trong báo cáo QA |
| axe-core, Lighthouse, screen reader | NOT RUN |
| Dữ liệu gửi ra ngoài từ trang mẫu | Không ghi nhận yêu cầu HTTP hoặc HTTPS trong lần kiểm thử |

Các kết quả áp dụng cho giao diện mẫu và các đường kiểm tra đã thực hiện. Mỗi ứng dụng cần chạy lại trên dữ liệu và luồng riêng. [Ảnh và kết quả QA](ui-qa/README.md)

## Chạy lại QA mẫu

Máy cần Node.js, package Playwright có sẵn và Edge. Trên môi trường hiện tại có thể dùng runtime đi kèm Codex. Trong PowerShell, đặt `$env:NODE_PATH` tới thư mục node_modules của runtime, rồi chạy bằng đường dẫn Node tương ứng.

```powershell
node .\tests\ui_smoke.cjs
```

Lệnh tạo ảnh và `results.json` trong `docs/ui-qa`. Trường `screenshot_review` được để NOT RUN vì người chạy cần mở ảnh và đánh giá. Báo cáo đọc ảnh được lưu riêng. Các kiểm tra bằng máy hỗ trợ việc đánh giá hình ảnh và thao tác thực tế. [Quy trình QA chi tiết](../skills/auto-ui-ux-designer/references/visual-qa.md)
