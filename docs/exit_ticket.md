# Exit Ticket — Lab 20: Multi-Agent Research System

## Câu 1: Case nào nên dùng multi-agent? Vì sao?

Nên dùng multi-agent khi pipeline có **nhiều giai đoạn độc lập, mỗi giai đoạn cần context và expertise khác nhau**.

Trong lab này, Researcher cần system prompt thiên về "tóm tắt nguồn trung lập", Analyst cần prompt thiên về "tư duy phản biện", Writer cần prompt thiên về "hành văn rõ ràng" — nhét cả 3 vào một prompt sẽ làm model bị xung đột mục tiêu.

Ngoài ra, khi cần:
- **Debug và trace từng bước** (LangSmith trace cho thấy researcher tốn 2.94s, writer tốn 7.69s — biết ngay bottleneck ở đâu)
- **Thay thế từng khâu độc lập** (đổi search provider mà không chạm Writer)
- **Separation of concerns** rõ ràng trong team nhiều người cùng phát triển

...multi-agent rõ ràng vượt trội.

## Câu 2: Case nào không nên dùng multi-agent? Vì sao?

Không nên dùng multi-agent khi task **đơn giản, một bước, không cần handoff**.

Trong benchmark, latency baseline (~19.5s) và multi-agent (~19.5s) gần như bằng nhau với mock search — nhưng với task thực tế ngắn như "dịch câu này sang tiếng Anh" hay "tóm tắt đoạn văn", multi-agent tốn thêm 3 lần gọi LLM (~$0.0005/query) và 4 iterations mà không mang lại giá trị gì thêm.

Chi phí orchestration (routing, state management, trace overhead) chỉ justify được khi task đủ phức tạp để các agent chuyên biệt tạo ra chất lượng output cao hơn rõ rệt so với single-agent.
