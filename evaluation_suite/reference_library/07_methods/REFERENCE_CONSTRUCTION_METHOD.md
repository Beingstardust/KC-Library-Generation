# Reference Construction Method

This document describes how the expert-curated reference KC library for the 159 Data Mining KCs was built, and the research basis for that design. It is a methods document, not a status report — see `04_gold/` for the completed result.

## 1. What this artifact is, and is not

The reference is **not** simply "Qwen draft → light proofreading → gold." Each frozen Qwen draft (`extrinsic P-Q`, see `00_freeze/CANDIDATE_FREEZE_MANIFEST.json`) was reviewed by the expert as a strict judge, because the reviewed library also serves as the evaluation reference. The protocol is:

```
freeze all candidate systems
        ↓
expert reviews each frozen Qwen draft in the review console,
together with the evidence it was drafted from
        ↓
expert checks the draft against the ORIGINAL COURSE CORPUS directly
        ↓
expert approves, edits and approves, or rejects the draft
        ↓
source provenance recorded for the final text
        ↓
frozen expert-curated reference library
        ↓
independent seed-blind reconstruction of a 30-unit sample
        ↓
later claim-level RAG evaluation
```

The review ran in the same interactive review console that serves as the pipeline's expert-review step. The recorded actions are `ACCEPT`, `MINOR_EDIT`, `MAJOR_EDIT`, `REPLACE` and `NO_REFERENCE_CORPUS_UNSUPPORTED`. `MINOR_EDIT` and `MAJOR_EDIT` were distinguished by the size of the change between the machine draft and the approved text; `REPLACE` marks drafts that were rewritten, including abstentions for which the expert wrote the entry; `NO_REFERENCE_CORPUS_UNSUPPORTED` marks units the expert found unsupported by the course corpus.

An earlier version of this document described a separate curation console that hid the draft until the expert had committed a source judgment. The review was not run that way, and that console is not part of this repository.

The original course corpus (`corpus_support/sentence_corpus.jsonl`, extracted from the 4 PDFs in `corpus_support/source_pdfs/`) is the sole authority. The evidence shown with a draft supports the review but is not authoritative, and neither is the Qwen seed text itself: every retained statement must be supported by the course corpus, so that a retrieval failure in the seeding system cannot get baked into the reference and bias the evaluation toward or against that system.

No automatic KES and no second automatic KC-generation pipeline was built for reference creation. Automated code in this directory does file navigation, corpus search, citation bookkeeping, hashing, schema enforcement, version control, and blind-review preparation — it never tells the expert what a KC definition should be.

## 2. The hard scientific rule

We do **not** claim: *"the reference is unbiased because a human edited it."* That claim is not supportable.

The correct claim is: *the reference was seeded from a frozen machine draft, so a potential anchoring effect was treated as an explicit validity threat. The reference-construction protocol therefore required source provenance in the course corpus for every retained statement, including accepted drafts, and a separate seed-blind reconstruction audit.* This distinction is preserved in every methods document in this directory and must be preserved in the thesis text.

## 3. Research basis

### 3a. Expert editing of machine-generated output is a legitimate methodology

Artemova et al. (2025), *Beemo: Benchmark of Expert-edited Machine-generated Outputs*, NAACL 2025 (`10.18653/v1/2025.naacl-long.357`). Beemo contains thousands of machine-generated texts subsequently edited by experts, establishing precedent for expert-edited machine output as a research artifact / benchmark resource. We use this as precedent for the general shape of our pipeline — machine scaffold → expert correction → curated reference artifact — **not** as evidence that seeded references are unbiased; Beemo establishes only that expert editing of machine output is a legitimate data-construction methodology.

### 3b. Explicit anchoring-risk evidence

Schroeder, Roy, and Kabbara (2025), *Just Put a Human in the Loop? Investigating LLM-Assisted Annotation for Subjective Tasks*, Findings of ACL 2025 (`10.18653/v1/2025.findings-acl.1323`). Their preregistered study found annotators exposed to LLM suggestions strongly adopted those suggestions, shifting label distributions, and that using such LLM-assisted labels for evaluation could inflate reported model performance. This is the primary justification for the anti-anchoring controls applied here (see `ANTI_ANCHORING_PROTOCOL.md`): frozen candidates before reference construction, no lexical similarity evaluation, and a seed-blind reconstruction audit.

### 3c. Post-edited reference contamination

Kloudová, Bojar, and Popel (2021), *Detecting Post-Edited References and Their Effect on Human Evaluation*, HumEval 2021. The study demonstrates that post-edited machine-generated references can retain characteristics and errors from the system used to seed them. We use this as justification for: never assuming an accepted Qwen sentence is correct merely because the expert did not immediately notice an error; requiring corpus verification even for `ACCEPT`; running the seed-blind reconstruction audit (`05_seed_bias_audit/`); and not using BLEU/ROUGE/edit-distance-to-reference as the primary comparison among Qwen/Gemma/DeepSeek.

### 3d. Human gold/reference evaluation

Thomson and Reiter (2020), *A Gold Standard Methodology for Evaluating Accuracy in Data-To-Text Systems*, INLG 2020 (`10.18653/v1/2020.inlg-1.22`). Precedent for a carefully designed human reference/accuracy evaluation serving as the benchmark against which automated metrics/judges are subsequently validated — the role this reference library plays for the later Selene/RootSignals judge calibration.

### 3e. RAG component separation

Es et al. (2024), *RAGAs: Automated Evaluation of Retrieval Augmented Generation*, EACL 2024 (`10.18653/v1/2024.eacl-demo.16`). RAGAS explicitly distinguishes retrieval/context quality, generation faithfulness, and generation quality — used here to justify evaluating retrieval and drafting separately in the later evaluation scaffold (`EVALUATION_METHOD_PLAN.md`).

### 3f. Fine-grained reference-based RAG diagnosis

Ru et al. (2024), *RAGChecker: A Fine-Grained Framework for Diagnosing Retrieval-Augmented Generation*, NeurIPS 2024 (arXiv:2408.08067). RAGChecker evaluates retrieval and generation using fine-grained claim-level diagnostics and reports stronger correlation with human judgment than several alternatives. This is the main precedent for the later evaluation architecture (claim-level faithfulness/correctness/completeness/retrieval-coverage) — see `EVALUATION_METHOD_PLAN.md`. That evaluation is **not** run yet; only compatible infrastructure is being prepared.

### 3g. Human-calibrated automatic RAG evaluation

Saad-Falcon et al. (2024), *ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems*, NAACL 2024 (`10.18653/v1/2024.naacl-long.20`). ARES evaluates context relevance, answer faithfulness, and answer relevance, using a bounded human-annotated set with prediction-powered inference to mitigate automated-judge errors. Precedent for validating any LLM judge against human annotations rather than treating the LLM as gold — the same principle that governs how Selene/RootSignals will be recalibrated on the new reference-based task (section 17-18 of the original task spec; see `EVALUATION_METHOD_PLAN.md`).

### 3h. KC-specific human expertise

Duan et al. (2026), *Automated Knowledge Component Generation and Interpretable Knowledge Tracing in Coding Problems*, Findings of ACL 2026 (`10.18653/v1/2026.findings-acl.1670`). The paper emphasizes that traditional KC construction/tagging relies on human domain expertise and is labor-intensive, and uses course instructors for human evaluation of KC quality/tagging. We use this to motivate expert validation as a legitimate reference authority, while also explaining (section 5 below) why the cost of manually building this one benchmark does not undermine the motivation for the scalable automated KC-construction pipeline that this reference will evaluate.

Full BibTeX entries are in `REFERENCES.bib`.

## 4. Freeze discipline

Before any expert edit, all 7 candidate arms (3 intrinsic, 3 extrinsic, 1 sensitivity), the corpus, the 4 source PDFs, and the hierarchy overlay were located via current audit records (not inferred from filenames), freshly re-hashed, and locked in `00_freeze/`. See `00_freeze/CANDIDATE_FREEZE_REPORT.md` for the full verification record, including the explicit reasoning for which Proposed/Qwen build was designated the seed source (`extrinsic P-Q`, not the older `intrinsic P-Q`). Once frozen, none of these artifacts may be regenerated, repaired, or modified using anything learned during reference construction (`21. ANTI-LEAKAGE RULE` in the original task spec; also stated in `ANTI_ANCHORING_PROTOCOL.md`).

## 5. Why this does not become a rival KC pipeline

Reference construction here is expensive, manual, expert-supervised, performed once for evaluation, inspected KC-by-KC against source, and explicitly not intended as a scalable production system. Duan et al. (2026) describe traditional human KC construction/tagging as labor-intensive — that is precisely the cost the automated pipeline under evaluation exists to avoid at scale. An expensive 159-KC expert reference benchmark does not undermine the motivation for automation; it supplies the measurement instrument required to evaluate the scalable method. Reference construction answers "what does the course corpus support for this KC?"; evaluation later answers "how well did each frozen automated system recover and express it?" These two questions are kept operationally separated throughout this directory.

## 6. Wording to preserve in the thesis

> "The reference KC library was created by expert post-editing of the frozen Qwen-generated library. The expert reviewed each draft together with the evidence it was drafted from and checked it against the original course corpus directly. The expert could accept, modify, replace, or reject the draft, and all final reference content retained source provenance."
>
> "Because machine-assisted annotation can anchor human judgments, we treated the use of a machine seed as an explicit validity threat rather than assuming human post-editing removed the bias." (cite Schroeder et al. 2025; Kloudová et al. 2021)
>
> "To reduce the possibility that machine-specific phrasing influenced later system comparisons, evaluation was based on semantic, source-aware, claim-level judgments rather than lexical overlap with the reference." (cite RAGChecker 2024; RAGAS 2024)

Blind reconstruction was completed (`05_seed_bias_audit/`):

> "A stratified subset was additionally reconstructed from the source corpus by a seed-blind reviewer to quantify whether the post-editing procedure changed the substantive reference content."

No secondary blind validation of the reference took place (see `../../paper_methods/EXPERT_REFERENCE_ADJUDICATION_REPORT.md`), so no claim of independent validation may be made.
