# Audit & Retrieval Analysis: ViRe4MRC (Consumer Reviews for Food & Tech)

## 1. Dataset Overview
- **Domain**: Aspect-Based Customer Reviews for Dining / Restaurants and Consumer Tech Gadgets (Smartphones, Accessories).
- **Corpus Characteristics**: 1,000 QA pairs, 1,000 unique contexts. Short texts: min 19 words, median 86 words, mean 91.6 words, max 205 words.
- **Typical Document Format**: User-generated reviews on Foody / Shopee / TheGioiDiDong. Informal syntax with short bullet evaluations.
- **Semantic Structure**: Multi-aspect evaluations with mixed polarities:
  - Entity (Quán Pizza Hut, Điện thoại Samsung Galaxy A01, Quán cà phê)
  - Evaluated Aspects (Thời lượng pin, Camera, Nhiệt độ máy, Giá cả, Vị bánh, Cà phê sữa, Phục vụ, Không gian)
  - Subjective Sentiment & Experience (Hài lòng, không nóng máy, đắng kinh khủng, cam trước hơi nhòe, giao tận nhà)

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Aspect-targeted sentiment inquiry*: "Cảm nhận của khách hàng về pin điện thoại là gì?", "Cà phê sữa của quán ra sao?", "Dịch vụ giao hàng của quán ra sao?"
  - *Price-to-value assessment*: "Điện thoại như thế nào so với giá được bán?", "Món ăn có tương xứng với giá tiền không?"
  - *Specific product flaw / drawback inquiry*: "Điểm trừ của điện thoại này là gì?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - In short mixed-sentiment reviews (e.g. "pin rất trâu nhưng camera trước rất nhòe"), dense embeddings average positive and negative sentiments across multiple hardware features. When querying specifically about "camera", the strong positive signals from "pin" contaminate the similarity score.

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Aspect-Sentiment-Entity Triplet (Product/Venue + Target Aspect + Explicit Evaluative Assessment) + Aspect-Specific Anchor Questions*.
- **Strategy**:
  - Decouple each evaluated aspect (Pin, Camera, Món ăn, Giao hàng, Phục vụ) into an independent proposition.
  - Preserve exact evaluative adjectives and nuance (ổn áp, đắng kinh khủng, hơi nhòe, không nóng máy).
