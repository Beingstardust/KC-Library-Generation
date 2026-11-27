# Tables

This folder holds the results tables of the AutoKLib paper, including the tables the paper refers
to this repository for, as CSV files (`csv/`), as one typeset PDF (`AutoKLib_tables.pdf`) and below.
`build_tables.py` rebuilds all of them from the files in this repository:

    python tables/build_tables.py
    cd tables
    pdflatex -jobname=AutoKLib_tables tables.tex   # three times, so the contents list settles

Before writing anything, the script recomputes each value that is also stored in the frozen
evaluation outputs and stops if the two differ.

## Conventions

- **Unit of analysis.** All paired comparisons are over knowledge-component (KC) units, with 95%
  percentile bootstrap intervals from 10,000 paired resamples of units. An interval that includes
  zero is read as no detected difference, not as equivalence.
- **Relevance labels** are automated (primary judge, one passage at a time, method and rank
  hidden). The pool is the union of each method's first 20 passages in the order they are passed to
  the drafter, 8,246 labels in total; passages outside the pool count as not relevant, so recall is
  relative to the judged pool.
- **Scoring order.** Retrieval measures (T01, T02) are computed on each method's evidence in the order
  in which it is passed to the drafter. For DOS RAG, as for its matched-budget condition, this is the
  source-document order into which DOS RAG restores its selected chunks. The component ablation
  (T10) is scored in AutoKLib's own relevance order.
- **Secondary grounding judge.** MiniCheck-Flan-T5-Large was run with an input limit of 512 tokens
  per evidence chunk and claim (`evaluation_suite/reference_eval/run_minicheck_second_judge.py`); a
  claim's score is its highest support probability over chunks, and a claim counts as supported at
  0.5 or above.
- **Retrieved tokens per unit** (T01, T03) are the values reported in the paper, counted with tiktoken
  `cl100k_base`. They are not recomputed here: counting only the evidence texts stored in
  `ablation_rows.jsonl` gives close but not identical values (1,092, 2,906, 1,009 and 2,203 per unit
  with evidence, for AutoKLib, DOS RAG, matched DOS RAG and Dense).
- **Redacted passages.** For anonymous review, an institution name was replaced by
  `[REDACTED-INSTITUTION]` in 86 evidence passages of `ablation_rows.jsonl`. This changes their
  hash, so their relevance labels are no longer found under the redacted text.
  `data/redacted_passage_keys.json` maps each redacted passage to the key of its stored label
  (hashes only), and with it the stored retrieval results are reproduced exactly.
  `evaluation_suite/reference_eval/analyse_retrieval_paired.py` does not apply this mapping, so on
  this repository it gives values that differ slightly from its stored output.
- **Not in this repository.** The rebuilt evidence packs and new relevance labels of the component
  ablation (T10 to T12) and the annotation sheet of the human relevance check (T15) are not included;
  their summaries are in `data/`.

## Index

| Table | Content | In the paper | CSV |
|---|---|---|---|
| [T01](#t01-retrieval-quality-of-each-method-on-data-mining) | Retrieval quality of each method on Data Mining | Retrieval table (Results, Retrieval quality); P@5, R@5 and P@20 are repository-only | [T01_retrieval_by_method.csv](csv/T01_retrieval_by_method.csv) |
| [T02](#t02-paired-retrieval-differences-on-data-mining) | Paired retrieval differences on Data Mining | Retrieval table and text of Results, Retrieval quality; the full grid is repository-only | [T02_retrieval_paired_differences.csv](csv/T02_retrieval_paired_differences.csv) |
| [T03](#t03-draft-layer-results-of-the-retrieval-experiment) | Draft-layer results of the retrieval experiment | Draft-layer table (Results, Draft grounding and reference coverage) | [T03_draft_layer_retrieval_experiment.csv](csv/T03_draft_layer_retrieval_experiment.csv) |
| [T04](#t04-paired-coverage-differences-in-the-retrieval-experiment) | Paired coverage differences in the retrieval experiment | Text of Results, Draft grounding and reference coverage | [T04_coverage_paired_retrieval_experiment.csv](csv/T04_coverage_paired_retrieval_experiment.csv) |
| [T05](#t05-data-mining-draft-layer-results-for-the-three-drafters) | Data Mining draft-layer results for the three drafters | Results, Model and domain sensitivity ("complete Data Mining draft-layer results for the three drafters") | [T05_draft_layer_three_drafters.csv](csv/T05_draft_layer_three_drafters.csv) |
| [T05b](#t05b-paired-coverage-differences-between-the-three-drafters-on-data-mining) | Paired coverage differences between the three drafters on Data Mining | Repository only | [T05b_coverage_paired_three_drafters.csv](csv/T05b_coverage_paired_three_drafters.csv) |
| [T06](#t06-grounding-across-three-drafters-and-three-domains) | Grounding across three drafters and three domains | Cross-domain table (Results, Model and domain sensitivity) | [T06_grounding_across_domains.csv](csv/T06_grounding_across_domains.csv) |
| [T07](#t07-paired-drafter-comparisons-of-grounding-within-each-domain) | Paired drafter comparisons of grounding within each domain | Text of Results, Model and domain sensitivity ("Paired tests within each domain") | [T07_drafter_paired_tests_by_domain.csv](csv/T07_drafter_paired_tests_by_domain.csv) |
| [T08](#t08-abstention-against-the-experts-support-labels) | Abstention against the expert's support labels | Results, Abstention and expert review (precision and recall) | [T08_abstention_vs_expert_support.csv](csv/T08_abstention_vs_expert_support.csv) |
| [T09](#t09-outcome-of-the-expert-review-of-the-159-data-mining-drafts) | Outcome of the expert review of the 159 Data Mining drafts | Results, Abstention and expert review | [T09_expert_review_outcomes.csv](csv/T09_expert_review_outcomes.csv) |
| [T10](#t10-component-ablation-change-in-retrieval-quality) | Component ablation: change in retrieval quality | Results, Retrieval quality (component ablation) | [T10_component_ablation_retrieval.csv](csv/T10_component_ablation_retrieval.csv) |
| [T11](#t11-component-ablation-evidence-packs-and-support-states) | Component ablation: evidence packs and support states | Results, Retrieval quality (component ablation) | [T11_component_ablation_packs.csv](csv/T11_component_ablation_packs.csv) |
| [T12](#t12-passages-removed-by-the-relative-threshold-and-the-sibling-check) | Passages removed by the relative threshold and the sibling check | Results, Retrieval quality (component ablation) | [T12_passages_removed_by_filters.csv](csv/T12_passages_removed_by_filters.csv) |
| [T13](#t13-seed-blind-reconstruction-audit) | Seed-blind reconstruction audit | Evaluation protocol for Steps 4-5 (seed-blind audit) | [T13_seed_blind_reconstruction_audit.csv](csv/T13_seed_blind_reconstruction_audit.csv) |
| [T14](#t14-lexical-overlap-with-the-reference-and-reference-coverage) | Lexical overlap with the reference and reference coverage | Evaluation protocol for Steps 4-5 (lexical overlap) | [T14_seed_overlap_and_coverage.csv](csv/T14_seed_overlap_and_coverage.csv) |
| [T15](#t15-human-check-of-the-automated-relevance-labels) | Human check of the automated relevance labels | Evaluation protocol for Steps 1-3 (check of the relevance labels) | [T15_relevance_label_human_check.csv](csv/T15_relevance_label_human_check.csv) |
| [T16](#t16-checks-on-the-grounding-judges) | Checks on the grounding judges | Results, Draft grounding and reference coverage | [T16_grounding_judge_checks.csv](csv/T16_grounding_judge_checks.csv) |
| [T17](#t17-the-three-evaluation-quantities) | The three evaluation quantities | Submitted version only | [T17_evaluation_quantities.csv](csv/T17_evaluation_quantities.csv) |
| [T18](#t18-controlled-data-mining-experiments) | Controlled Data Mining experiments | Submitted version only | [T18_controlled_experiments.csv](csv/T18_controlled_experiments.csv) |

## T01. Retrieval quality of each method on Data Mining

*In the paper:* Retrieval table (Results, Retrieval quality); P@5, R@5 and P@20 are repository-only.

| Measure | AutoKLib | DOS RAG | DOS RAG, matched budget | Dense |
|---|---|---|---|---|
| Retrieved tokens per unit | 1,111 | 2,906 | 1,005 | 2,187 |
| Units scored | 154 | 156 | 152 | 156 |
| P@5 | 0.7260 | 0.6064 | 0.6789 | 0.4077 |
| R@5 | 0.1454 | 0.1124 | 0.1251 | 0.0797 |
| nDCG@5 | 0.5714 | 0.3619 | 0.4892 | 0.2541 |
| P@10 | 0.6279 | 0.6244 | 0.5421 | 0.3686 |
| R@10 | 0.2379 | 0.2401 | 0.1853 | 0.1374 |
| nDCG@10 | 0.5229 | 0.4074 | 0.4274 | 0.2399 |
| P@20 | 0.4692 | 0.5971 | 0.3934 | 0.3103 |
| R@20 | 0.3304 | 0.4705 | 0.2484 | 0.2333 |
| nDCG@20 | 0.4862 | 0.4728 | 0.3780 | 0.2433 |

Means over the units each method could be scored on: units with at least one relevant pooled passage and a non-empty evidence set. These are the per-method columns of the paper's retrieval table, given here for all nine measures and with the matched-budget condition added. Paired differences on common units are in T02.

The matched-budget condition keeps the highest-ranked DOS RAG chunks up to about the AutoKLib text budget. Higher is better for every measure except retrieved tokens.

*Source:* `evaluation_suite/reference_eval/output/ablation_rows.jsonl`; `evaluation_suite/reference_eval/output/v3_pooled_relevance.jsonl`; `evaluation_suite/reference_eval/output/v3_analysis.json (stored means, checked)`.

## T02. Paired retrieval differences on Data Mining

*In the paper:* Retrieval table and text of Results, Retrieval quality; the full grid is repository-only.

| Measure | AutoKLib - DOS RAG | AutoKLib - Matched | AutoKLib - Dense | DOS RAG - Matched | DOS RAG - Dense |
|---|---|---|---|---|---|
| Units | 154 | 152 | 154 | 152 | 156 |
| P@5 | +0.1117 [+0.0519, +0.1714]* | +0.0566 [-0.0026, +0.1184] | +0.3130 [+0.2532, +0.3701]* | -0.0566 [-0.1145, -0.0013]* | +0.1987 [+0.1385, +0.2564]* |
| R@5 | +0.0315 [+0.0157, +0.0482]* | +0.0222 [+0.0039, +0.0411]* | +0.0647 [+0.0452, +0.0842]* | -0.0097 [-0.0252, +0.0049] | +0.0327 [+0.0166, +0.0485]* |
| nDCG@5 | +0.2049 [+0.1470, +0.2618]* | +0.0897 [+0.0330, +0.1476]* | +0.3140 [+0.2616, +0.3661]* | -0.1178 [-0.1642, -0.0714]* | +0.1078 [+0.0570, +0.1583]* |
| P@10 | -0.0006 [-0.0500, +0.0481] | +0.0941 [+0.0454, +0.1441]* | +0.2545 [+0.2058, +0.3045]* | +0.0947 [+0.0559, +0.1355]* | +0.2558 [+0.2109, +0.3000]* |
| R@10 | +0.0019 [-0.0245, +0.0280] | +0.0558 [+0.0295, +0.0824]* | +0.0988 [+0.0709, +0.1264]* | +0.0539 [+0.0306, +0.0776]* | +0.1027 [+0.0792, +0.1267]* |
| nDCG@10 | +0.1141 [+0.0659, +0.1604]* | +0.1025 [+0.0557, +0.1492]* | +0.2799 [+0.2363, +0.3229]* | -0.0131 [-0.0480, +0.0209] | +0.1674 [+0.1257, +0.2092]* |
| P@20 | -0.1321 [-0.1789, -0.0857]* | +0.0819 [+0.0441, +0.1191]* | +0.1549 [+0.1094, +0.1997]* | +0.2155 [+0.1793, +0.2516]* | +0.2869 [+0.2503, +0.3234]* |
| R@20 | -0.1332 [-0.1848, -0.0823]* | +0.0863 [+0.0518, +0.1229]* | +0.0941 [+0.0527, +0.1364]* | +0.2147 [+0.1771, +0.2564]* | +0.2372 [+0.1948, +0.2787]* |
| nDCG@20 | +0.0139 [-0.0327, +0.0604] | +0.1147 [+0.0710, +0.1595]* | +0.2398 [+0.1974, +0.2824]* | +0.0990 [+0.0684, +0.1303]* | +0.2296 [+0.1912, +0.2680]* |

Each cell is the mean paired difference over the units both methods could be scored on, with a 95% percentile bootstrap interval (10,000 resamples of units). A star marks an interval that excludes zero; an interval that includes zero shows no detected difference, not equivalence.

AutoKLib - DOS RAG is the difference column of the paper's retrieval table. DOS RAG - Matched is the budget sensitivity analysis whose complete paired results the paper refers to this repository for, and AutoKLib - Dense is the complete nine-measure comparison with the dense baseline. These four comparisons reproduce retrieval_paired_ci.json exactly. AutoKLib - Matched was added for the camera-ready version and uses its own random stream with the same seed.

*Source:* `evaluation_suite/reference_eval/output/retrieval_paired_ci.json (stored, checked)`; `evaluation_suite/reference_eval/analyse_retrieval_paired.py (procedure)`.

## T03. Draft-layer results of the retrieval experiment

*In the paper:* Draft-layer table (Results, Draft grounding and reference coverage).

| Retrieval | Tokens/unit | Drafted /159 | Grounding, primary (drafts) | Grounding, secondary | Coverage, scorable | Coverage, length-adj. |
|---|---|---|---|---|---|---|
| AutoKLib | 1,111 | 144 | 0.9517 (144) | 0.6275 | 0.8193 | 0.8360 |
| DOS RAG | 2,906 | 154 | 0.9691 (154) | 0.9218 | 0.7369 | 0.6751 |
| DOS RAG, matched budget | 1,005 | 142 | 0.9274 (142) | 0.7133 | 0.5671 | 0.6354 |
| Dense | 2,187 | 147 | 0.9354 (147) | 0.7073 | 0.5654 | 0.6050 |

All four configurations use the same Qwen drafter. Grounding is the share of a draft's claims judged supported, averaged over drafts with a valid claim-level measurement under both judges. The primary judge is Selene-1-Llama-3.3-70B; the secondary judge is MiniCheck-Flan-T5-Large (see the instrument note in README.md).

Coverage is the share of vital reference nuggets a draft fully recovers, over the 151 units that could be scored, with an abstention counting as zero. The length-adjusted column reweights drafted units only, across five pooled draft-length groups, so the two coverage columns cover different sets of units.

The matched-budget row is repository-only; the paper's table has the other three rows.

*Source:* `evaluation_suite/reference_eval/output/v3_selene_stored_ablation.jsonl`; `evaluation_suite/reference_eval/output/v3_minicheck_ablation.jsonl`; `evaluation_suite/reference_eval/output/v2_report.json`; `evaluation_suite/paper_consolidation/PAPER_NUMBERS_SOURCE_OF_TRUTH.csv (stored, checked)`.

## T04. Paired coverage differences in the retrieval experiment

*In the paper:* Text of Results, Draft grounding and reference coverage.

| Comparison | Units | Coverage difference [95% CI] | Better A / B | Holm p | Units (drafted) | Length-adjusted difference [95% CI] |
|---|---|---|---|---|---|---|
| AutoKLib - Dense | 151 | +0.2539 [+0.1890, +0.3186] | 87 / 17 | < 1e-6 | 138 | +0.2269 [+0.1497, +0.3011] |
| AutoKLib - DOS RAG | 151 | +0.0823 [+0.0273, +0.1368] | 51 / 20 | 0.0003 | 141 | +0.1265 [+0.0335, +0.2157] |
| Dense - DOS RAG | 151 | -0.1716 [-0.2295, -0.1118] | 15 / 64 | < 1e-6 | 143 | -0.0803 [-0.1575, -0.0008] |

Retrieval experiment, Qwen drafter. The matched-budget condition was not part of this comparison family.

Paired differences over units, 95% percentile bootstrap intervals (10,000 resamples). Better A / B counts the units on which each side scores higher; the p value is an exact paired test, Holm-corrected within the comparison family. The length-adjusted difference is computed over units drafted by both sides.

*Source:* `evaluation_suite/reference_eval/output/v2_report.json`; `evaluation_suite/reference_eval/output/V2_RESULTS.md`.

## T05. Data Mining draft-layer results for the three drafters

*In the paper:* Results, Model and domain sensitivity ("complete Data Mining draft-layer results for the three drafters").

| Drafter | Drafted /159 | Grounding, primary (drafts) | Grounding, secondary | Coverage, scorable | Coverage, drafted only | Coverage, length-adj. |
|---|---|---|---|---|---|---|
| Qwen | 145 | 0.9518 (143) | 0.6406 | 0.8532 | 0.8947 | 0.8655 |
| Gemma | 149 | 0.9634 (133) | 0.6966 | 0.7472 | 0.7675 | 0.7731 |
| DeepSeek | 149 | 0.8130 (148) | 0.5865 | 0.6726 | 0.6909 | 0.7961 |

All three drafters read the same AutoKLib evidence packs. The Qwen run is the seed configuration from which the expert reference was built, so its coverage is not comparable with the other two (see T14). Measures as in T03.

The same drafts were judged a second time in the cross-domain run (T06), which gives slightly different primary-judge values for Data Mining.

*Source:* `evaluation_suite/reference_eval/output/v3_selene_stored_ablation.jsonl`; `evaluation_suite/reference_eval/output/v3_minicheck_ablation.jsonl`; `evaluation_suite/reference_eval/output/v2_report.json`.

## T05b. Paired coverage differences between the three drafters on Data Mining

*In the paper:* Repository only.

| Comparison | Units | Coverage difference [95% CI] | Better A / B | Holm p | Units (drafted) | Length-adjusted difference [95% CI] |
|---|---|---|---|---|---|---|
| Qwen - Gemma | 151 | +0.1060 [+0.0741, +0.1398] | 44 / 2 | < 1e-6 | 144 | +0.0818 [+0.0266, +0.1357] |
| Qwen - DeepSeek | 151 | +0.1806 [+0.1345, +0.2278] | 65 / 7 | < 1e-6 | 143 | +0.0598 [-0.0005, +0.1730] |
| Gemma - DeepSeek | 151 | +0.0746 [+0.0274, +0.1224] | 47 / 24 | 0.0086 | 146 | -0.0250 [-0.0675, +0.0803] |

Drafter experiment, AutoKLib evidence. Since the reference was built from the Qwen run, comparisons involving Qwen favour it by construction (T14); only Gemma - DeepSeek is free of that, and its sign flips after length adjustment.

Paired differences over units, 95% percentile bootstrap intervals (10,000 resamples). Better A / B counts the units on which each side scores higher; the p value is an exact paired test, Holm-corrected within the comparison family. The length-adjusted difference is computed over units drafted by both sides.

*Source:* `evaluation_suite/reference_eval/output/v2_report.json`; `evaluation_suite/reference_eval/output/V2_RESULTS.md`.

## T06. Grounding across three drafters and three domains

*In the paper:* Cross-domain table (Results, Model and domain sensitivity).

| Domain | Qwen | Gemma | DeepSeek |
|---|---|---|---|
| Data Mining | 0.9519 (143) | 0.9661 (133) | 0.8169 (148) |
| Mathematics | 0.9199 (65) | 0.9294 (68) | 0.6817 (69) |
| Sociology | 0.9666 (148) | 0.9943 (148) | 0.8909 (148) |

Per-claim grounding under the primary judge, averaged over drafts. Parentheses give the number of drafts with a valid claim-level measurement. Mathematics has 71 units, Data Mining 159 and Sociology 149.

*Source:* `evaluation_suite/reference_eval/output/v3_crossed_groundedness.jsonl`; `evaluation_suite/reference_eval/output/crossed_rows.jsonl`; `evaluation_suite/reference_eval/output/v3_analysis.json (stored, checked)`.

## T07. Paired drafter comparisons of grounding within each domain

*In the paper:* Text of Results, Model and domain sensitivity ("Paired tests within each domain").

| Domain | Comparison | Units | Difference [95% CI] | A higher / B higher | Sign test p | Holm p |
|---|---|---|---|---|---|---|
| Data Mining | Gemma - Qwen | 127 | +0.0245 [+0.0039, +0.0461] | 35 / 15 | 0.0066 | 0.0066 |
| Data Mining | DeepSeek - Qwen | 141 | -0.1129 [-0.1409, -0.0858] | 15 / 76 | < 1e-10 | < 1e-9 |
| Data Mining | DeepSeek - Gemma | 132 | -0.1474 [-0.1838, -0.1122] | 12 / 70 | < 1e-10 | < 1e-9 |
| Mathematics | Gemma - Qwen | 65 | +0.0063 [-0.0289, +0.0417] | 19 / 20 | 1.0000 | 1.0000 |
| Mathematics | DeepSeek - Qwen | 65 | -0.2142 [-0.2659, -0.1641] | 5 / 52 | < 1e-10 | < 1e-9 |
| Mathematics | DeepSeek - Gemma | 68 | -0.2402 [-0.3025, -0.1797] | 5 / 52 | < 1e-10 | < 1e-9 |
| Sociology | Gemma - Qwen | 148 | +0.0276 [+0.0127, +0.0450] | 27 / 5 | 0.0001 | 0.0001 |
| Sociology | DeepSeek - Qwen | 148 | -0.0758 [-0.1042, -0.0493] | 13 / 49 | < 1e-5 | < 1e-5 |
| Sociology | DeepSeek - Gemma | 148 | -0.1034 [-0.1342, -0.0747] | 2 / 51 | < 1e-12 | < 1e-12 |

Differences in per-claim grounding (primary judge) over the units both drafters drafted. 95% percentile bootstrap intervals with 10,000 resamples of units; exact two-sided paired sign test with ties dropped; Holm correction over the three comparisons within each domain. These are the paired tests the paper summarises under Model and domain sensitivity; this table computes them from the stored claim labels with the procedure of the paper's statistics section.

*Source:* `evaluation_suite/reference_eval/output/v3_crossed_groundedness.jsonl`; `evaluation_suite/reference_eval/output/crossed_rows.jsonl`.

## T08. Abstention against the expert's support labels

*In the paper:* Results, Abstention and expert review (precision and recall).

| Experiment | Configuration | Drafted | Abstained | Technical failure | Abstained, unsupported | Abstained, supported | Drafted, unsupported | Precision | Recall |
|---|---|---|---|---|---|---|---|---|---|
| Retrieval | AutoKLib | 144 | 14 | 1 | 7 | 7 | 0 | 0.50 | 1.00 |
| Retrieval | DOS RAG | 154 | 4 | 1 | 2 | 2 | 5 | 0.50 | 0.29 |
| Retrieval | DOS RAG, matched budget | 142 | 17 | 0 | 5 | 12 | 2 | 0.29 | 0.71 |
| Retrieval | Dense | 147 | 11 | 1 | 5 | 6 | 2 | 0.45 | 0.71 |
| Drafter | Qwen | 145 | 14 | 0 | 7 | 7 | 0 | 0.50 | 1.00 |
| Drafter | Gemma | 149 | 10 | 0 | 6 | 4 | 1 | 0.60 | 0.86 |
| Drafter | DeepSeek | 149 | 9 | 1 | 6 | 3 | 1 | 0.67 | 0.86 |

The expert marked 7 of the 159 Data Mining units as lacking sufficient support in the course materials and 152 as supported or partially supported. Abstention is read as a detector of the 7 unsupported units: precision is the share of abstentions that fall on them and recall the share of them that received an abstention. A technical failure produced no draft and is not counted as an abstention.

AutoKLib and the Qwen drafter-experiment run read the same evidence packs.

*Source:* `evaluation_suite/reference_eval/output/ablation_rows.jsonl`; `evaluation_suite/reference_library/04_gold/expert_adjudicated_reference_kc_library.jsonl`.

## T09. Outcome of the expert review of the 159 Data Mining drafts

*In the paper:* Results, Abstention and expert review.

| Review outcome | Units | Share |
|---|---|---|
| Unchanged | 117 | 73.6% |
| Minor edit | 10 | 6.3% |
| Major edit | 15 | 9.4% |
| Replaced | 10 | 6.3% |
| Insufficient support, no entry | 7 | 4.4% |
| Total | 159 | 100.0% |

One expert, who is also an author, reviewed every AutoKLib-Qwen draft against the course materials in the review console, with the draft and its evidence visible. Minor and major edits were assigned by the size of the change from the draft. Support states in the final reference: 150 supported, 2 partially supported, 7 unsupported.

These counts describe the editing observed in this workflow. They are not model accuracy and not a measure of time saved; since the expert saw each draft, the unchanged count is best read as an upper bound.

*Source:* `evaluation_suite/reference_library/04_gold/expert_adjudicated_reference_kc_library.jsonl`.

## T10. Component ablation: change in retrieval quality

*In the paper:* Results, Retrieval quality (component ablation).

| Measure | Pseudo-relevance feedback off | Structural search off | Relative threshold off | Sibling check off | Context recovery off |
|---|---|---|---|---|---|
| Units | 154 | 154 | 154 | 154 | 152 |
| P@5 | +0.0078 [-0.0104, +0.0286] | +0.0091 [-0.0039, +0.0234] | +0.0091 [-0.0026, +0.0221] | +0.0078 [-0.0013, +0.0195] | -0.0237 [-0.0513, +0.0026] |
| R@5 | +0.0039 [-0.0019, +0.0114] | +0.0005 [-0.0015, +0.0025] | +0.0050 [+0.0002, +0.0118]* | +0.0027 [+0.0001, +0.0063]* | -0.0052 [-0.0102, -0.0005]* |
| nDCG@5 | +0.0121 [-0.0044, +0.0294] | +0.0098 [-0.0012, +0.0224] | +0.0007 [-0.0072, +0.0094] | +0.0051 [-0.0011, +0.0133] | +0.0005 [-0.0234, +0.0236] |
| P@10 | +0.0084 [-0.0058, +0.0234] | +0.0071 [-0.0071, +0.0221] | +0.0370 [+0.0234, +0.0519]* | +0.0162 [+0.0065, +0.0279]* | -0.0513 [-0.0770, -0.0263]* |
| R@10 | +0.0061 [-0.0003, +0.0140] | -0.0000 [-0.0050, +0.0049] | +0.0174 [+0.0097, +0.0274]* | +0.0079 [+0.0030, +0.0139]* | -0.0186 [-0.0270, -0.0099]* |
| nDCG@10 | +0.0077 [-0.0057, +0.0221] | +0.0038 [-0.0060, +0.0151] | +0.0153 [+0.0068, +0.0252]* | +0.0111 [+0.0039, +0.0197]* | -0.0214 [-0.0405, -0.0016]* |
| P@20 | +0.0159 [+0.0045, +0.0282]* | +0.0006 [-0.0104, +0.0123] | +0.0627 [+0.0484, +0.0782]* | +0.0169 [+0.0084, +0.0263]* | -0.0625 [-0.0826, -0.0431]* |
| R@20 | +0.0143 [+0.0059, +0.0237]* | -0.0023 [-0.0080, +0.0036] | +0.0440 [+0.0333, +0.0561]* | +0.0133 [+0.0070, +0.0209]* | -0.0382 [-0.0483, -0.0283]* |
| nDCG@20 | +0.0103 [-0.0010, +0.0221] | -0.0018 [-0.0107, +0.0074] | +0.0295 [+0.0195, +0.0407]* | +0.0124 [+0.0054, +0.0210]* | -0.0326 [-0.0478, -0.0171]* |

The AutoKLib evidence packs for Data Mining were rebuilt five times, each time with one component switched off, and every new passage in a pack's top 20 was judged by the unchanged primary judge. Each cell is the paired difference variant minus full pipeline with a 95% percentile bootstrap interval (10,000 resamples); a star marks an interval that excludes zero. All packs are scored in AutoKLib's own relevance order. These are single runs on Data Mining, and the drafts were not regenerated.

*Source:* `tables/data/component_ablation_results.json`.

## T11. Component ablation: evidence packs and support states

*In the paper:* Results, Retrieval quality (component ablation).

| Configuration | Passages per pack | Characters per pack | Empty packs | Draftable | Weak fallback | Insufficient | Insufficient on unsupported | Insufficient on supported |
|---|---|---|---|---|---|---|---|---|
| Full pipeline | 16.52 | 4,957 | 4 | 150 | 4 | 5 | 5 / 7 | 0 |
| Pseudo-relevance feedback off | 17.07 | 5,211 | 1 | 153 | 4 | 2 | 2 / 7 | 0 |
| Structural search off | 14.74 | 4,706 | 4 | 150 | 4 | 5 | 5 / 7 | 0 |
| Relative threshold off | 20.34 | 5,954 | 3 | 152 | 3 | 4 | 4 / 7 | 0 |
| Sibling check off | 17.31 | 5,214 | 4 | 149 | 4 | 6 | 5 / 7 | 1 |
| Context recovery off | 11.91 | 3,760 | 6 | 134 | 18 | 7 | 5 / 7 | 2 |

Means and counts over the 159 Data Mining units. The last two columns compare the evidence stage's insufficient-support state with the expert's labels (7 unsupported, 152 supported or partially supported).

*Source:* `tables/data/component_ablation_results.json`.

## T12. Passages removed by the relative threshold and the sibling check

*In the paper:* Results, Retrieval quality (component ablation).

| Filter | Passages removed | Judged | Not relevant | Related | Definitional | Unjudged |
|---|---|---|---|---|---|---|
| Relative threshold | 776 | 600 | 306 (51.0%) | 219 (36.5%) | 75 (12.5%) | 176 |
| Sibling check | 125 | 108 | 33 (30.6%) | 42 (38.9%) | 33 (30.6%) | 17 |

Passages that enter the packs when the filter is switched off but are absent from the full pipeline's packs, by relevance grade. Percentages are of the judged passages. Unjudged passages fall outside every pooled top 20 and carry no grade.

*Source:* `tables/data/component_ablation_removed_passages.json`.

## T13. Seed-blind reconstruction audit

*In the paper:* Evaluation protocol for Steps 4-5 (seed-blind audit).

| Relationship between reconstruction and reference | Units |
|---|---|
| Substantively equivalent | 12 |
| Different but valid formulation | 13 |
| Reconstruction has relevant content the reference lacks | 1 |
| Reference has relevant content the reconstruction lacks | 0 |
| Reference asserts content the sources do not support | 0 |
| Reconstruction asserts content the sources do not support | 0 |
| Disagree about what the concept is | 0 |
| Not compared: support-boundary case | 4 |
| Total sampled | 30 |

An independent reviewer who is not an author rebuilt 30 sampled entries directly from the course materials without seeing the machine draft or the reference. The primary judge then compared each reconstruction with the reference entry without being told which was which; the categories were assigned by the judge, not by a person. In the four support-boundary cases one side had no entry, so no content comparison was made (see Abstention and expert review in the paper).

*Source:* `evaluation_suite/reference_library/05_seed_bias_audit/comparison/seed_audit_round2.jsonl`; `evaluation_suite/reference_library/05_seed_bias_audit/run_seed_audit_comparison.py (categories)`.

## T14. Lexical overlap with the reference and reference coverage

*In the paper:* Evaluation protocol for Steps 4-5 (lexical overlap).

| Configuration | 8-gram overlap with reference | Coverage, drafted only | Coverage, scorable |
|---|---|---|---|
| Qwen, drafter experiment (seed configuration) | 0.8074 | 0.8947 | 0.8532 |
| AutoKLib, retrieval experiment (Qwen) | 0.3151 | 0.8651 | 0.8193 |
| Gemma | 0.0889 | 0.7675 | 0.7472 |
| DOS RAG, matched budget (Qwen) | 0.0540 | 0.6161 | 0.5671 |
| DOS RAG (Qwen) | 0.0514 | 0.7519 | 0.7369 |
| Dense (Qwen) | 0.0428 | 0.5928 | 0.5654 |
| DeepSeek | 0.0147 | 0.6909 | 0.6726 |

The expert reference was built from the Qwen drafter-experiment run, and 117 of its 159 entries are that run's drafts unchanged. Overlap is the share of a draft's word 8-grams that also occur in the reference entry, averaged over drafted units. High coverage at near-zero overlap (DeepSeek) shows that coverage does not require reproducing the reference's wording; it cannot rule out a preference for the seed's choice of content.

*Source:* `evaluation_suite/EVALUATION_FINDINGS.md (8-gram overlap table)`; `evaluation_suite/reference_eval/output/v2_report.json`.

## T15. Human check of the automated relevance labels

*In the paper:* Evaluation protocol for Steps 1-3 (check of the relevance labels).

| View | Passages | Agreement | Agreement, pool-weighted | Cohen's kappa | Gwet's AC1 |
|---|---|---|---|---|---|
| Binary (relevant or not), used by P@k and R@k | 270 | 0.9926 | 0.9935 | 0.9852 | 0.9852 |
| Three grades, used by nDCG@k | 270 | 0.9889 | 0.9904 | 0.9818 | 0.9840 |

Confusion matrix, human grade (rows) against automated grade (columns):

| Human \ Judge | Definitional | Related | Not relevant |
|---|---|---|---|
| Definitional | 45 | 0 | 0 |
| Related | 1 | 87 | 0 |
| Not relevant | 0 | 2 | 135 |

One of the authors re-graded a blind stratified sample of 270 pooled passages (15 per cell of 3 retrieval methods x 2 automated-label groups x 3 rank bands) under the judge's instructions, without seeing the method, the rank or the automated grade. In all three disagreements the judge gave the higher grade. This is a single-annotator reliability check, not independent adjudication.

*Source:* `tables/data/relevance_label_human_check.json`; `evaluation_suite/reference_eval/locks/POOLED_QREL_HUMAN_VALIDATION_PLAN.md (procedure)`.

## T16. Checks on the grounding judges

*In the paper:* Results, Draft grounding and reference coverage.

| Check | Size | Result | Detail |
|---|---|---|---|
| Primary and secondary judge on the same claims | 7,747 claims | agreement 0.7176, Gwet's AC1 0.6076 | both supported 5,347, both not 212, only primary 1,957, only secondary 231 |
| Primary judge, repeated evaluation | 7,610 claims, 996 drafts | 0.9983 of decisions reproduced | 15 drafts excluded: claim decomposition gave a different number of claims |
| Padding test, secondary judge | 1,333 claims | 0.6519 -> 0.9152 | 414 claims became supported, 63 unsupported; exact sign test p < 1e-63 |
| Padding test, primary judge | 143 drafts | 0.9537 -> 0.9712 | mean over drafts |

Agreement compares claim-level decisions of the two judges on the identical claims of the Data Mining drafts (a claim counts as supported by the secondary judge at a support probability of at least 0.5). In the padding test, the real supporting evidence of each claim was kept and unrelated passages were added around it until the input held 123 passages.

*Source:* `evaluation_suite/reference_eval/output/v3_selene_stored_ablation.jsonl`; `evaluation_suite/reference_eval/output/v3_minicheck_ablation.jsonl`; `evaluation_suite/reference_eval/output/v2_faith.jsonl`; `evaluation_suite/paper_consolidation/PAPER_NUMBERS_SOURCE_OF_TRUTH.csv (padding test)`.

## T17. The three evaluation quantities

*In the paper:* Submitted version only.

| Quantity | Unit | Labels |
|---|---|---|
| Retrieval quality | Passage | DEFINITIONAL (2), RELATED (1), NOT_RELEVANT (0) |
| Grounding | Claim | SUPPORTED, UNSUPPORTED, CONTRADICTED; secondary judge: support probability of at least 0.5 |
| Coverage | Vital nugget | SUPPORTED, PARTIAL, NOT_SUPPORTED; only SUPPORTED counts |

Labels of the primary judge, Selene-1-Llama-3.3-70B. MiniCheck-Flan-T5-Large is a secondary judge for grounding. This table appeared in the submitted version and was folded into the text of the camera-ready version.

*Source:* paper, submitted version.

## T18. Controlled Data Mining experiments

*In the paper:* Submitted version only.

| Experiment | Fixed | Varied |
|---|---|---|
| Drafter sensitivity | AutoKLib evidence | Qwen, Gemma, DeepSeek |
| Retrieval comparison | Qwen drafter | AutoKLib, DOS RAG, Dense (plus DOS RAG with a matched budget) |

Each experiment changes one component while holding the other fixed. Every configuration produces one output record for each of the 159 units, including abstentions. This table appeared in the submitted version and was folded into the text of the camera-ready version.

*Source:* paper, submitted version.
