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

Trong benchmark thực tế với Tavily search, multi-agent chậm hơn 108% (27s vs 13s) và đắt hơn 3.8× ($0.0016 vs $0.0004/query). Với task đơn giản như "dịch câu này sang tiếng Anh" hay "tóm tắt đoạn văn", 4 lần gọi LLM (researcher + analyst + writer + critic) không mang lại giá trị gì thêm so với 1 lần duy nhất của baseline.

Chi phí orchestration (routing, state management, trace overhead) chỉ justify được khi task đủ phức tạp để các agent chuyên biệt tạo ra chất lượng output cao hơn rõ rệt — ví dụ citation coverage 5/5 vs baseline không track nguồn.
