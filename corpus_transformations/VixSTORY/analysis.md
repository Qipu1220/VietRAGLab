# Audit & Retrieval Analysis: VixSTORY (Multi-hop University Regulations)

## 1. Dataset Overview
- **Domain**: Multi-university academic policy regulations (UEH, HCMUSSH, UEL, etc.) designed for multi-hop QA.
- **Corpus Characteristics**: 6,796 contexts, 4,624 QA. Context lengths: min 8 words, median 249 words, mean 236 words, max 2,171 words.
- **Typical Document Format**: Academic bylaws, semester timeline schedules, graduation matrices, syllabus learning outcomes.
- **Semantic Structure**: High cross-university entity density. Multi-hop queries require retrieving documents from both School A and School B to compare policies or resolve dependencies.

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Multi-hop comparison*: "Trường nào có số đợt học trong năm nhiều hơn giữa UEH và UEL?", "Quy chế tích lũy tín chỉ của trường A khác trường B thế nào?"
  - *Semester & Schedule inquiry*: "Học kỳ đầu của trường UEH chia làm mấy đợt học?"
  - *Program prerequisite lookup*: "Chuẩn đầu ra ngành X yêu cầu những kỹ năng gì?"
- **Retrieval Bottlenecks**:
  - Entity ambiguity: If school names (`UEH`, `HCMUSSH`, `UEL`) are mentioned in title/metadata but omitted from body text, embedding vectors cannot reliably match school-constrained multi-hop queries.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *School-Anchored Policy Proposition with Explicit University Tagging + Cross-School Comparative Anchor Questions*.
