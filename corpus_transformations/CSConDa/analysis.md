# Audit & Retrieval Analysis: CSConDa (Customer Support Conversations Dataset)

## 1. Dataset Overview
- **Domain**: Multi-channel Customer Relationship Management (CRM) Software Support (DooPage, Facebook/Instagram/Shopee chat integration, lead routing, automated chatbot scripts).
- **Corpus Characteristics**: 8,349 QA pairs, 8,349 unique pre-chunked contexts. Context lengths: min 129 words, median 185 words, mean 185 words, max 305 words.
- **Typical Document Format**: Formal software documentation, feature manuals, and troubleshooting guidelines.
- **Semantic Structure**: Problem-cause-solution structure:
  - Feature Name / Component (Round-robin distribution, kịch bản tự động, avatar hiển thị)
  - Technical Behavior / System Logic (Tự động kích hoạt, đồng bộ tin nhắn, phân bổ lead)
  - Common Pitfalls & Edge Cases (Kẽ hở 3s đầu sale nhận khách, từ khóa kích hoạt bot, độ trễ webchat)
  - Customer Service Workarounds

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Extreme informal Vietnamese with slang and abbreviations*: "C mới thanh toán gói cước mở giúp c sớm nha" (c = chị), "ava của ng khác" (ava = avatar, ng = người), "bên bạn fix lỗi chia data tự động mà 3 s đầu saler vẫn chủ động nhấn nhận khách được" (saler = sales rep, k = không), "mất tiêu" (biến mất).
  - *Frustration / Bug reporting*: "sao có ng trả lời có ng ko?", "tin nhắn màu vàng với màu xanh khác nhau gì?".
- **Retrieval Bottlenecks of Raw Embedding**:
  - **Severe Vocabulary & Register Gap**: The formal technical documentation ("hệ thống sẽ tự động xử lý và kích hoạt gói cước tương ứng...") has little lexical or stylistic overlap with casual chat slang ("C mới thanh toán mở giúp c nha"). Standard dense models suffer when embeddings are queried with shorthand abbreviations and colloquial Vietnamese chat syntax.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Technical Troubleshooting Card (Feature + Issue Symptom + System Explanation) + Bilingual/Colloquial Conversational Anchor Questions*.
- **Strategy**:
  - Bridge the register gap by embedding authentic customer complaint phrasing directly into the indexable representation.
  - Generate anchor questions that deliberately incorporate both standard technical terminology and common Vietnamese chat abbreviations (k, ng, c, e, ad, fix lỗi, ava).
