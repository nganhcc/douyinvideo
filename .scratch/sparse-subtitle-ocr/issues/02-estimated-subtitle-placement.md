# 02: Đặt chữ theo vị trí ước lượng

Status: ready-for-agent

**Blocked by:**01.

**What to build:** Vị trí phụ đề dùng mẫu gần nhất theo thời gian nguồn và giữ suốt câu, theo [kế hoạch](../spec.md). Không còn yêu cầu chống va chạm mọi chữ trên mọi frame.

- [ ] Ứng viên không đủ căn cứ dùng gần đáy; mẫu sau không tốt giữ vị trí cũ.
- [ ] Không nhảy vị trí giữa câu hoặc giữa các lượt chữ của cùng câu.
- [ ] Giữ chữ trong khung, tối đa hai dòng và câu Việt không chồng về thời gian.
- [ ] CLI kiểm chứng intro không phụ đề, đổi vùng và chữ trong cảnh; trường hợp chồng chữ được chấp nhận không bị kiểm thử coi là lỗi.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.
