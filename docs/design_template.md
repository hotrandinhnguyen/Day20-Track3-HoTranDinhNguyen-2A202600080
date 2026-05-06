# Design Template

## Problem

Xây dựng hệ thống research assistant nhận câu hỏi kỹ thuật từ người dùng, tự động tìm kiếm thông tin, phân tích và tổng hợp thành câu trả lời có dẫn nguồn. Ví dụ query: *"GraphRAG state-of-the-art là gì và hoạt động như thế nào?"*

## Why multi-agent?

Single-agent thực hiện toàn bộ pipeline trong một lần gọi LLM: tìm kiếm + phân tích + viết cùng lúc, dẫn đến:

- **Không thể kiểm soát từng bước** — khi output sai, không biết lỗi ở khâu search, analysis hay writing.
- **Context bị pha trộn** — một prompt gánh quá nhiều nhiệm vụ, model dễ bỏ sót hoặc hallucinate.
- **Không có separation of concerns** — khó thay thế hay nâng cấp từng khâu độc lập (ví dụ: đổi search provider mà không ảnh hưởng writer).

Multi-agent tách rõ 3 giai đoạn: **thu thập → phân tích → tổng hợp**, mỗi agent có system prompt chuyên biệt, cho phép trace và debug từng bước qua LangSmith.

## Agent roles

| Agent | Responsibility | Input | Output | Failure mode |
|---|---|---|---|---|
| Supervisor | Quyết định agent nào chạy tiếp; enforce stop condition | `ResearchState` (toàn bộ) | Cập nhật `route_history`, `iteration` | Vòng lặp vô hạn → chặn bởi `max_iterations` |
| Researcher | Tìm kiếm nguồn, viết research notes tóm tắt | `request.query`, `request.max_sources` | `state.sources`, `state.research_notes` | Search API timeout / không có kết quả → notes rỗng |
| Analyst | Phân tích notes, extract claims, flag weak evidence | `state.research_notes` | `state.analysis_notes` | LLM trả về phân tích không có cấu trúc |
| Writer | Tổng hợp câu trả lời cuối có trích dẫn nguồn | `state.research_notes`, `state.analysis_notes`, `state.sources` | `state.final_answer` | Mất context từ sources → thiếu citations |

## Shared state

| Field | Kiểu | Lý do cần |
|---|---|---|
| `request` | `ResearchQuery` | Giữ query gốc và config (max_sources, audience) để tất cả agents đọc |
| `iteration` | `int` | Đếm số lần supervisor chạy để enforce max_iterations |
| `route_history` | `list[str]` | Ghi lại lịch sử routing để debug và phát hiện loop |
| `sources` | `list[SourceDocument]` | Kết quả search cho Researcher → Writer đọc để tạo citations |
| `research_notes` | `str` | Handoff từ Researcher → Analyst; tín hiệu để Supervisor biết research đã xong |
| `analysis_notes` | `str` | Handoff từ Analyst → Writer; tín hiệu để Supervisor biết analysis đã xong |
| `final_answer` | `str` | Output cuối; tín hiệu để Supervisor route "done" |
| `trace` | `list[dict]` | Ghi lại payload từng bước để debug không cần LangSmith |
| `errors` | `list[str]` | Tập hợp lỗi xảy ra để báo cáo trong benchmark |

## Routing policy

```
START
  │
  ▼
supervisor
  │
  ├─ research_notes is None  ──────────────► researcher ──┐
  │                                                        │
  ├─ analysis_notes is None  ──────────────► analyst ─────┤
  │                                                        │
  ├─ final_answer is None    ──────────────► writer ───────┤
  │                                                        │
  ├─ all fields present      ──────────────► END (done)   │
  │                                                        │
  └─ iteration >= max_iterations ──────────► END (done)   │
                                              ▲            │
                                              └────────────┘
                               (mỗi worker xong → quay lại supervisor)
```

Mỗi worker sau khi chạy xong đều quay lại Supervisor để Supervisor quyết định bước tiếp theo, thay vì hardcode thứ tự researcher → analyst → writer. Điều này cho phép mở rộng sau này (ví dụ: Supervisor gọi Researcher thêm lần nữa nếu notes không đủ).

## Guardrails

- **Max iterations**: 6 (cấu hình qua `MAX_ITERATIONS` trong `.env` / `configs/lab_default.yaml`)
- **Timeout**: 60 giây mỗi LLM call (cấu hình qua `TIMEOUT_SECONDS`)
- **Retry**: LLMClient tự retry tối đa 3 lần với exponential backoff (2s → 4s → 8s) dùng `tenacity`
- **Fallback**: Nếu đạt max_iterations mà pipeline chưa hoàn thành, Supervisor route "done" và ghi lỗi vào `state.errors`
- **Validation**: Input query tối thiểu 5 ký tự (`ResearchQuery.query: str = Field(..., min_length=5)`); tất cả schema dùng Pydantic v2

## Benchmark plan

### Queries

| # | Query |
|---|---|
| 1 | "What is GraphRAG and how does it work?" |
| 2 | "Compare single-agent and multi-agent workflows for customer support" |
| 3 | "Summarize production guardrails for LLM agents" |

### Metrics

| Metric | Cách đo | Baseline | Multi-agent |
|---|---|---|---|
| Latency (s) | Wall-clock time toàn pipeline | ~13s | ~28s |
| Estimated cost (USD) | (input × $0.00015 + output × $0.0006) / 1K tokens | ~$0.0004 | ~$0.0016 |
| Citation coverage | Số [N] có trong final_answer / tổng sources | n/a | 5/5 (100%) |
| Failure rate | `len(state.errors)` / tổng query | 0 | 0 |
| Iterations | `state.iteration` | 0 | 4 |

### Kết luận sơ bộ

Multi-agent chậm hơn 108% và đắt hơn 3.8× so với baseline (Tavily thật, 4 LLM calls: researcher + analyst + writer + critic). Đổi lại, citation coverage đạt 100% (5/5 Tavily sources) và toàn bộ pipeline trace được qua LangSmith. Tradeoff justify được trong use case nghiên cứu kỹ thuật cần nguồn rõ ràng.
