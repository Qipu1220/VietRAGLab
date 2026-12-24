# Audit & Retrieval Analysis: UIT-ViQuAD2 (Open-Domain Vietnamese Wikipedia QA)

## 1. Dataset Overview
- **Domain**: General Encyclopedic Knowledge (Wikipedia: History, Geography, Biography, Science, Culture).
- **Corpus Characteristics**: 29,080 QA pairs, 5,317 unique contexts. Context lengths: min 88 words, median 160 words, mean 178 words, max 1,537 words.
- **Typical Document Format**: Formal Wikipedia expository paragraphs with titles, dates, foreign names, and geographic classifications.
- **Semantic Structure**: High entity-relationship density (Names, Dates, Accolades, Geographic landmarks, Biological phylogenies). Multiple independent facts per paragraph.

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Superlative & Extreme lookup*: "Cây cầu nào của Pháp cao nhất thế giới?"
  - *Taxonomy & Enumeration*: "Hãy kể tên các ngành thực vật chính?"
  - *Achievement & Accolade lookup*: "HIStory đã mang lại những thành công gì cho Jackson?"
  - *Etymology & Historical origin*: "Ý nghĩa cái tên của cộng đồng người Rang Đê là gì?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - A single Wikipedia paragraph often touches upon multiple milestones (e.g., merging music publishing rights, 95 million dollar payout, and releasing the HIStory album). Queries looking for album certifications can be overwhelmed by corporate merger details.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Wikipedia Title-Anchored Atomic Fact + Factoid / Superlative Anchor Questions*.
- **Strategy**:
  - Explicitly prepend Wikipedia Title to every extracted proposition.
  - Isolate distinct factual claims (Achievements, Geographical records, Taxonomic classifications).
  - Generate natural factoid queries matching open-domain search intent.
