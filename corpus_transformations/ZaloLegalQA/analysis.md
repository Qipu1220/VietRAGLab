# Audit & Retrieval Analysis: ZaloLegalQA

## 1. Dataset Overview
- **Domain**: Comprehensive Legal Text Retrieval (Statutes, Government Decrees, Administrative circulars).
- **Corpus Characteristics**: 3,298 query instances, 2,231 unique contexts. Huge document length variance: min 15 words, median 315 words, mean 674 words, max 55,368 words!
- **Typical Document Format**: Entire legal Articles or multiple combined legal sections, including amended statutes (e.g., sửa đổi bổ sung Bộ luật Hình sự) with nested subparagraphs, references, and appendices.
- **Semantic Structure**: Complex administrative and penal regulations with intricate cross-references, definitions ("Giải thích từ ngữ"), policy incentives, licensing conditions, and fine schedules.

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Definition lookup*: "Diện tích kinh doanh là gì?", "Thế nào là vùng đất ngập nước quan trọng?"
  - *Policy & Incentive inquiry*: "02 chính sách khuyến khích đầu tư cho bảo tồn vùng đất ngập nước được quy định như thế nào?"
  - *Specific Penal & Sentencing lookup*: "Mua 31,5 kg pháo thì bị phạt bao nhiêu năm tù?"
  - *Organizational Rank & Authority*: "Khung xếp hạng các tổ chức sự nghiệp thuộc Chính phủ được quy định như thế nào?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - Severe **Needle-in-a-Haystack problem**: In documents of 1,000 to 55,000 words, embedding the entire document into an 8k-token OpenAI or 512-token E5 vector completely dilutes the specific answer passage.
  - Title detachment: Contexts often mention "Khoản 1... Khoản 2..." without repeating the Article Title or the Law name, leading to lost lexical grounding.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Article-Level Decomposed Section with Hierarchical Heading Anchor + Definition/Policy Proposition + Multi-intent Synthetic Anchor Questions*.
- **Strategy**:
  - Decompose macro-documents into individual Article/Clause chunks prefixed with `[Văn bản / Điều luật: {Title}]`.
  - For definitions: extract pure `Term - Definition - Scope`.
  - For penalty/procedural clauses: extract `Condition - Threshold - Legal Effect`.
  - Synthetic queries must bridge casual user inquiries (e.g. "mua 31,5 kg pháo") with formal legal terminology ("tàng trữ, vận chuyển hàng cấm từ 06 kg đến dưới 40 kg").
