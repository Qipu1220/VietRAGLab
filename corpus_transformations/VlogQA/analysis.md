# Audit & Retrieval Analysis: VlogQA (Lifestyle & Travel Video Transcripts)

## 1. Dataset Overview
- **Domain**: Lifestyle, Travel, Food & Cultural Video Vlog Audio Transcripts.
- **Corpus Characteristics**: 1,230 QA pairs, 1,230 unique contexts. **Enormous text lengths**: min 279 words, median 2,341 words, mean 3,050 words, max 43,650 words!
- **Typical Document Format**: Raw automatic speech recognition (ASR) transcripts of 20-60 minute YouTube videos, without punctuation, broken into rambling spoken sentences.
- **Semantic Structure**: Vast expanses of conversational filler, personal feelings, scenery admiration ("đây chính là niềm tự hào của dân tộc Việt Nam...", "ở Hà Giang mảnh đất..."), with rare, highly specific factual pearls scattered across the text (e.g. historical battles, monument names, local specialties).

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Factoid & Monument lookup*: "Nghĩa trang Vị Xuyên được xây dựng để tưởng nhớ liệt sĩ trong trận chiến nào?"
  - *Location & Travel detail*: "Cột cờ Lũng Cú nằm trên đỉnh núi nào?", "Món ăn đặc sản ở chợ phiên Đồng Văn là gì?"
  - *Experience / How-to queries*: "Đi Hà Giang mùa nào đẹp nhất?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - **Catastrophic Needle-in-a-Haystack & Semantic Dilution**: A 43,000-word transcript embedded into a single vector compresses thousands of distinct topics into a generic "traveling around northern Vietnam" vector. When a query asks about "Nghĩa trang Vị Xuyên và cuộc chiến biên giới phía Bắc", the tiny 30-word mention is completely lost in the 43,000-word noise.
  - Standard chunking (e.g. 512 tokens with 50 overlap) fragments spoken thoughts mid-sentence because spoken speech lacks clear paragraph boundaries.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Thematic Factual Capsule (Location + Historic/Cultural Fact + Travel Practicalities) + Target-Specific Anchor Questions*.
- **Strategy**:
  - Filter out conversational noise, filler words, emotional ramblings, and camera banter.
  - Extract discrete information capsules centered on:
    1. Historical events & cultural monuments (Tên địa danh, Di tích, Ý nghĩa lịch sử).
    2. Local gastronomy & dining spots (Món ăn, Nguyên liệu, Cách chế biến).
    3. Practical travel logistics (Phương tiện, Chi phí, Tuyến đường).
  - Generate precise user-targeted anchor questions for every capsule.
