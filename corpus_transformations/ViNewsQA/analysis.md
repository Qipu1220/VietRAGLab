# Audit & Retrieval Analysis: ViNewsQA (Healthcare News Articles QA)

## 1. Dataset Overview
- **Domain**: Healthcare Journalism, Public Health Advisories, Medical Breakthroughs, Drug Recall Notices.
- **Corpus Characteristics**: 22,046 QA pairs, 4,414 unique contexts. Long journalistic narratives: min 102 words, median 361 words, mean 386 words, max 801 words.
- **Typical Document Format**: Online newspaper articles (VnExpress, Sức khỏe & Đời sống) featuring headlines, lead paragraphs, human interest stories, doctor quotes, and patient case studies.
- **Semantic Structure**:
  - News Headline & Lead
  - Narrative Case Study (e.g. "Bệnh nhân N.V.A 45 tuổi nhập viện trong tình trạng...")
  - Medical Facts & Scientific Explanations (Triệu chứng, Tỷ lệ phần trăm biến chứng, Cơ chế tác động của độc chất/thuốc)
  - Administrative Actions (Thu hồi thuốc, Cảnh báo của Bộ Y tế/ANSM, Tên công ty sản xuất/nhập khẩu)

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Direct factual & organizational lookup*: "Pneumorel do công ty nào làm?", "Thuốc nào bị thu hồi do gây loạn nhịp tim?"
  - *Clinical data & frequency lookup*: "Triệu chứng của U nhầy nhĩ là gì?", "Tỷ lệ bệnh nhân ngất do khối u van hai lá là bao nhiêu?"
  - *Biochemical mechanism queries*: "Vì sao mà người nghiện có thể nhịn ăn trong thời gian dài?", "Methamphetamine tấn công hệ thần kinh như thế nào?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - **Severe Semantic Dilution**: A 400-800 word article containing patient emotional stories, hospital descriptions, and doctor background severely dilutes the 15-word answer needed for the query.
  - Dense embeddings suffer low precision because the overall article vector is dominated by emotional/narrative journalistic vocabulary rather than the specific biomedical fact.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Decoupled Medical-News Fact Unit (Biomedical Proposition + Administrative/Recall Entity Card) + Fact-Targeted Anchor Questions*.
- **Strategy**:
  - Strip emotional and narrative padding (patient history, interview pleasantries).
  - Extract isolated, high-density factual propositions:
    1. Regulatory/Drug actions (Tên thuốc, Hoạt chất, Công ty sản xuất, Lý do thu hồi).
    2. Pathological & Clinical statistics (Tên bệnh, Triệu chứng đặc trưng, Tỷ lệ biến chứng %).
    3. Biochemical mechanisms (Chất kích thích, Tác động thần kinh, Giải phóng hormone).
