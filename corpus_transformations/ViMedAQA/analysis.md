# Audit & Retrieval Analysis: ViMedAQA (Medical Q&A - Body Parts, Diseases, Drugs, Treatments)

## 1. Dataset Overview
- **Domain**: Clinical Medicine, Physiology, Pharmacology, Pathology, Therapeutics.
- **Corpus Characteristics**: 1,000 QA pairs, 1,000 unique contexts. Short dense texts: min 9 words, median 92 words, mean 110 words, max 576 words.
- **Typical Document Format**: Medical encyclopedia entries and clinical FAQ summaries describing pathology, progression stages, and therapeutic indications.
- **Semantic Structure**: High density of specialized medical terminology (e.g., Parkinson, thoái hóa khớp, thụ thể dopamine, rối loạn vận động, tiên lượng). High structural precision:
  - Disease / Condition / Anatomical Structure
  - Symptoms & Clinical Manifestations across Stages (giai đoạn sớm vs giai đoạn trễ)
  - Etiology & Risk Factors
  - Pharmacological Mechanisms & Treatments

## 2. Retrieval Behavior & Query Patterns
- **User Query Styles**:
  - *Symptom & Progression lookup*: "Cùng cứng khớp điển hình, người bệnh có thể gặp những khó khăn thế nào về đi lại trong giai đoạn trễ của bệnh?", "Dấu hiệu nhận biết sớm bệnh Parkinson là gì?"
  - *Treatment & Drug indication*: "Thuốc X được chỉ định điều trị bệnh gì và có tác dụng phụ nào?"
  - *Anatomical function*: "Chức năng sinh lý của cơ quan Y trong hệ hô hấp?"
- **Retrieval Bottlenecks of Raw Embedding**:
  - While short, raw medical texts often intermingle multiple disease stages. A query about "giai đoạn trễ" might match "giai đoạn đầu" because standard dense models focus on the shared keyword "triệu chứng bệnh Parkinson" rather than the crucial temporal stage modifier.
  - Medical terminology mismatches between patient layperson descriptions (run tay, run chân, té ngã) and medical terms (rối loạn ngoại tháp, mất ổn định tư thế).

## 3. Optimal Retrieval Unit & Representation
- **Retrieval Unit**: *Clinical Entity-State-Mechanism Proposition + Layperson/Clinician Dual-Perspective Anchor Questions*.
- **Strategy**:
  - Decouple distinct disease stages or clinical aspects into separate proposition units.
  - Explicitly retain clinical qualifiers (giai đoạn đầu, giai đoạn muộn, biến chứng, chống chỉ định).
  - Generate dual anchor questions: one in formal medical language, one in common patient wording.
