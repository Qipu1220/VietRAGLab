# Audit & Retrieval Analysis: ViHERMES (Education & Healthcare Institutional Decrees)

## 1. Dataset Overview
- **Domain**: Official ministerial decisions, healthcare insurance medicine catalogs, educational regulations, administrative notices.
- **Corpus Characteristics**: 998 contexts, 1,561 QA. Context lengths: min 12 words, median 182 words, mean 234 words, max 1,890 words.
- **Typical Document Format**: Official government gazette style (Bộ Y tế, Bộ GD&ĐT, Bảo hiểm xã hội), formal decision structures, product approval certificates.
- **Semantic Structure**: Administrative codes, registration certificate numbers (e.g. "7533/2024/ĐKSP"), itemized lists of subsidized drugs, administrative amendments.

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Administrative procedure & compliance*: "Thủ tục hành chính mới ban hành lĩnh vực Dược gồm những gì?"
  - *Certificate & Registration validation*: "Mã hồ sơ và số giấy tiếp nhận sản phẩm X là bao nhiêu?"
  - *Coverage & Eligibility*: "Thuốc đông y nào nằm trong danh mục thanh toán BHYT?"
- **Retrieval Bottlenecks**:
  - Document metadata (Title, Issuing body, Decision number) is often detached from the operational clauses.
  - Boilerplate administrative language dilutes core operational facts.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Ministerial Decision Node with Metadata Binding + Procedural Itemization + Administrative Anchor Questions*.
