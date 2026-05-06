# Benchmark Report

## LangSmith Trace

![LangGraph trace — supervisor → researcher → analyst → writer → critic → done](trace_langsmith.png)

*Trace cho thấy toàn bộ flow: supervisor routing 4 lần, researcher 8.80s, analyst 7.88s, writer 13.4s, critic 1.34s. Tổng 31.38s.*

---

## Kết quả

| Run | Latency (s) | Cost (USD) | Quality | Notes |
|---|---:|---:|---:|---|
| single-agent-baseline | 13.31 | ~$0.0004 | — | citations=n/a | 0 errors | iterations=0 |
| multi-agent-workflow | 27.75 | ~$0.0016 | — | citations=5/5 | 0 errors | iterations=4 |

## Phân tích so sánh

**Latency**: `multi-agent-workflow` chậm hơn `single-agent-baseline` 14.44s (108%). Chênh lệch đến từ số lần gọi LLM: multi-agent gọi 4 lần (researcher + analyst + writer + critic) thay vì 1 lần duy nhất của baseline.

**Cost**: `multi-agent-workflow` tốn ~$0.0016/query (input × $0.00015/1K + output × $0.0006/1K). `single-agent-baseline` tốn ~$0.0004/query. Multi-agent đắt hơn 3.8× do số lần gọi LLM nhiều hơn.

**Citation coverage**: Multi-agent đạt 100% nhờ Writer agent được thiết kế riêng với system prompt yêu cầu dùng ký hiệu `[N]`. Baseline không track sources nên không đo được.

**Kết luận**: Multi-agent chậm hơn và tốn chi phí hơn, nhưng đổi lại có citation coverage 100% và khả năng trace từng bước qua LangSmith. Tradeoff này justify được trong use case nghiên cứu kỹ thuật cần nguồn rõ ràng.

---

## Failure Mode Analysis

### Failure 1: Baseline không track token/cost (đã fix)

**Mô tả**: `baseline_runner` ban đầu không lưu token usage vào `ResearchState.trace` nên benchmark hiển thị cost = '—'.

**Cách fix đã áp dụng**: Thêm `add_trace_event('baseline_done', {tokens_in, tokens_out})` vào baseline runner. Cost baseline hiện tính đầy đủ cả input + output tokens.

### Failure 2: Mock search trả về nội dung không liên quan (đã fix)

**Mô tả**: Khi chưa có `TAVILY_API_KEY`, SearchClient dùng mock snippet cố định — hallucination risk cao.

**Cách fix đã áp dụng**: Thêm `TAVILY_API_KEY` vào `.env`. SearchClient tự động chuyển sang Tavily thật. Citation coverage tăng từ 3/3 mock lên 5/5 thật.

### Failure 3: Agent crash khi search hoặc LLM fail (đã fix)

**Mô tả**: Nếu SearchClient raise exception hoặc LLM fail sau 3 retry, pipeline dừng hoàn toàn thay vì graceful degradation.

**Cách fix đã áp dụng**: Bọc SearchClient và LLMClient trong try/except tại từng agent. Lỗi được ghi vào `state.errors`, pipeline tiếp tục với fallback message thay vì crash.
