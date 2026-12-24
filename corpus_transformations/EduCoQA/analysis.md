# Audit & Retrieval Analysis: EduCoQA (Educational Counseling QA)

## 1. Dataset Overview
- **Domain**: University Academic Counseling, Admissions, Campus Facilities & Departmental Directories (HCMUT).
- **Corpus Characteristics**: 511 QA pairs, 262 unique contexts. Context lengths: min 10 words, median 156 words, mean 186 words, max 662 words.
- **Typical Document Format**: Departmental directories, office room listings (e.g., "Phòng 301 B9", "Nhà A4 – 268 Lý Thường Kiệt"), faculty email contacts, CDIO curriculum intros.
- **Semantic Structure**: Highly fragmented semi-structured records:
  - Unit / Facility Name (Văn phòng Khoa, PTN Vật lý Đại cương, Xưởng cơ khí)
  - Physical Location (Phòng, Tòa nhà, Địa chỉ cơ sở)
  - Key Personnel & Contacts (Trưởng bộ môn, Email, Số điện thoại)
  - Curriculum features (Định hướng đào tạo, kỹ năng CDIO)

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Location lookup*: "Tui có thể tìm thấy văn phòng đối ngoại tại đâu?", "Thư viện có phải nằm ở tòa A1 không?"
  - *Facility identification*: "Phòng thí nghiệm Mô phỏng là gì?", "Địa Kỹ thuật nằm ở phòng nào?"
  - *Contact / Advisor lookup*: "Ai là trưởng bộ môn Kỹ thuật hệ thống công nghiệp?"
  - *Program & Curriculum inquiries*: "Điều kiện cơ sở vật chất của ngành kĩ thuật hàng không?"
  - *Linguistic Tone*: Informal student queries using colloquial pronouns ("Tui", "mình", "bạn ơi").
- **Retrieval Bottlenecks of Raw Embedding**:
  - Unstructured room listings ("Khoa học Dữ liệu: phòng 601 C6") produce low vector density in standard prose-trained models (E5/OpenAI) because there is no narrative context.
  - Colloquial student phrasing ("Tui tìm phòng này ở đâu") fails lexical overlap with terse room lists ("Khoa học Dữ liệu: phòng 601 C6").

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Facility/Office Semantic Entity Card + Normalized Location & Contact Triplet + Conversational Anchor Questions*.
- **Strategy**:
  - Transform terse directory lines into complete, natural sentences: "Phòng thí nghiệm Khoa học Dữ liệu tọa lạc tại phòng 601, tòa nhà C6, cơ sở Đại học Bách Khoa."
  - Explicitly bridge colloquial inquiry patterns with the formal administrative names.
