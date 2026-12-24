# Audit & Retrieval Analysis: ALQAC (Automated Legal QA Competition)

## 1. Dataset Overview
- **Domain**: Legal (Statutory provisions, Criminal Code, Civil Code, Commercial Law, Decrees).
- **Corpus Characteristics**: 530 pairs, 304 unique contexts. Context lengths: min 26 words, median 149 words, mean 208 words, max 1,065 words.
- **Typical Document Format**: Formal legal provisions divided into Article title (Điều...), Clauses (Khoản 1, 2, ...), and Points (Điểm a, b, c...).
- **Semantic Structure**: Highly structured normative rules defining:
  - Subject / Actor (Cá nhân, pháp nhân, người có thẩm quyền)
  - Preconditions & Offense thresholds (Thu lợi bất chính từ... đồng, gây thương tích... %, tái phạm nguy hiểm)
  - Legal consequences / Sanctions (Phạt tiền từ... đến..., phạt tù từ... năm đến... năm, cấm đảm nhiệm chức vụ)
  - Exceptions & Exclusions (Trừ trường hợp luật có quy định khác, không áp dụng đối với...)

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Threshold & Penalty lookup*: "Làm giả tài liệu trong hồ sơ chào bán chứng khoán thu lợi từ 2 tỷ đồng trở lên bị phạt tù bao lâu?"
  - *Authority & Jurisdiction query*: "Ai có thẩm quyền công bố di chúc nếu di chúc lưu tại tổ chức công chứng?"
  - *Condition & Procedure lookup*: "Tòa án có được từ chối giải quyết vụ việc dân sự vì chưa có điều luật áp dụng không?"
  - *Cross-referencing query*: "Quy định tại điều mấy của Bộ luật dân sự 2015 được áp dụng khi chưa có điều luật?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - Dense encoders (E5, OpenAI) tend to blur exact numeric boundaries (e.g., confusing "từ 1 tỷ đến 2 tỷ" with "từ 2 tỷ đến 5 tỷ").
  - Semantic dilution occurs when an Article contains 4-5 different clauses with conflicting penalty levels.
  - Negation and conditional scope ("trừ trường hợp", "không được") are easily lost in dense vector averages.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Clause-Level Legal Proposition with Normative Context + Condition-Action Triplets + Anchor Questions*.
- **Strategy**:
  - Retain the overarching Article Name/Topic as context.
  - Decompose each Clause/Point into an atomic normative rule binding Subject + Condition + Consequence.
  - Generate anchor questions that reflect practical legal consulting queries, especially condition-to-consequence queries and threshold queries.
