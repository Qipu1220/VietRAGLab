# Audit & Retrieval Analysis: ViRHE4QA (Higher Education Regulations QA)

## 1. Dataset Overview
- **Domain**: University Governance, Academic Regulations, Degree Certification, Examination Rules.
- **Corpus Characteristics**: 1,000 QA pairs, 297 unique contexts. Context lengths: min 17 words, median 242 words, mean 325 words, max 1,249 words.
- **Typical Document Format**: Formal university decrees (Quy chế đào tạo đại học, quy định thi, quản lý cấp phát văn bằng).
- **Semantic Structure**: Rigid regulatory articles with nested conditionals, categorical classifications (Loại I, II, III), credit calculation formulas (Tín chỉ học tập - Tín chỉ học phí: HT1, HT2), and administrative sanctions.

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Comparative & Formulaic queries*: "1 TCTH của HT1 có nhiều TCHP hơn HT2 không?", "So sánh tín chỉ học phí giữa các hình thức đào tạo?"
  - *Threshold & Scope queries*: "Thay đổi số lượng tín chỉ của môn học không có nằm trong cập nhật CTĐT loại II không?", "Tỷ lệ phần trăm tối đa để phân loại cập nhật CTĐT là bao nhiêu?"
  - *Procedural verification*: "Sổ cấp bản sao văn bằng có được đóng dấu giáp lai không?", "Thư viện có trách nhiệm gì trong việc tổ chức thi?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - Dense bi-encoders struggle with negative queries ("không nằm trong", "chưa được cấp") and categorical distinctions (Loại I vs Loại II).
  - Formulas and equivalence rules (e.g. "1 TCTH = 2 TCHP") require exact symbol preservation.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Regulatory Clause / Classification Proposition with Condition Table + Contrastive Anchor Questions*.
- **Strategy**:
  - Extract each Article/Clause and clearly demarcate conditions, formulas, numerical boundaries (e.g. "không vượt quá 10%").
  - Formulate contrastive anchor questions to distinguish adjacent regulatory tiers (Loại I vs Loại II).
