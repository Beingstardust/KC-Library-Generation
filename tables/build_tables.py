"""Build the results tables of the AutoKLib paper from the files in this repository.

Run from anywhere:

    python tables/build_tables.py

The script writes tables/csv/*.csv, tables/README.md and tables/tables.tex. Compiling tables.tex
with pdflatex -jobname=AutoKLib_tables (three passes) gives tables/AutoKLib_tables.pdf. Before writing anything it checks that every
recomputed value equals the value stored in the frozen evaluation outputs, and it stops if one
does not.

Inputs are the frozen evaluation outputs under evaluation_suite/ and three small summary files in
tables/data/ whose underlying data are not part of this repository (see README.md).
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "evaluation_suite" / "reference_eval" / "output"
LIB = ROOT / "evaluation_suite" / "reference_library"
CONS = ROOT / "evaluation_suite" / "paper_consolidation"
DATA = HERE / "data"

BOOT = 10000
SEED_RETRIEVAL = 20260902      # same seed as evaluation_suite/reference_eval/analyse_retrieval_paired.py
SEED_GROUNDING = 20260901      # same seed as evaluation_suite/reference_eval/analyse_v3.py
GAIN = {"DEFINITIONAL": 2, "RELATED": 1, "NOT_RELEVANT": 0}
KS = (5, 10, 20)
METRICS = [f"{m}@{k}" for k in KS for m in ("P", "R", "nDCG")]

# retrieval configurations of the retrieval experiment (Qwen drafter throughout)
ARMS = {
    "AutoKLib": "intrinsic_P-Q",          # evidence identical to extrinsic_P-Q
    "DOS RAG": "extrinsic_DOS-Q",
    "DOS RAG, matched budget": "sensitivity_DOS-Q_matched",
    "Dense": "extrinsic_B-Q",
}
DRAFT_ARMS = {                             # drafts of the retrieval experiment
    "AutoKLib": "extrinsic_P-Q",
    "DOS RAG": "extrinsic_DOS-Q",
    "DOS RAG, matched budget": "sensitivity_DOS-Q_matched",
    "Dense": "extrinsic_B-Q",
}
DRAFTER_ARMS = {                           # drafter experiment, AutoKLib evidence
    "Qwen": "intrinsic_P-Q",
    "Gemma": "intrinsic_P-G",
    "DeepSeek": "intrinsic_P-D",
}
# Retrieved text per unit, tiktoken cl100k_base, as reported in the paper (see README.md).
TOKENS = {"AutoKLib": 1111, "DOS RAG": 2906, "DOS RAG, matched budget": 1005, "Dense": 2187}


def jl(p: Path) -> list[dict]:
    return [json.loads(line) for line in open(p, encoding="utf-8") if line.strip()]


def pid(text: str) -> str:
    return sha256(text.strip().encode("utf-8")).hexdigest()[:16]


def check(name: str, got, want, tol: float = 0.0) -> None:
    ok = (abs(got - want) <= tol + 1e-12) if isinstance(want, (int, float)) else got == want
    if not ok:
        raise SystemExit(f"CHECK FAILED: {name}: recomputed {got!r}, stored {want!r}")


# ------------------------------------------------------------------ formatting
def f4(x: float) -> str:
    return f"{x:.4f}"


def s4(x: float) -> str:
    return f"{x:+.4f}"


def ci(lo: float, hi: float) -> str:
    return f"[{lo:+.4f}, {hi:+.4f}]"


def n0(x: int) -> str:
    return f"{x:,}"


def pfmt(p: float) -> str:
    if p == 0:                 # stored p values are rounded to six decimals
        return "< 1e-6"
    if p < 1e-4:
        e = math.floor(math.log10(p))
        return f"< 1e{e + 1}"
    return f"{p:.4f}"


# ------------------------------------------------------------------ statistics
def boot_ci(d: list[float], rng: random.Random) -> tuple[float, float]:
    b = sorted(st.mean([d[rng.randrange(len(d))] for _ in range(len(d))]) for _ in range(BOOT))
    return b[int(.025 * BOOT)], b[int(.975 * BOOT) - 1]


def sign_test(n_pos: int, n_neg: int) -> float:
    """Exact two-sided paired sign test; ties are dropped."""
    n = n_pos + n_neg
    if n == 0:
        return 1.0
    k = min(n_pos, n_neg)
    tail = sum(math.comb(n, i) for i in range(k + 1))
    return min(1.0, 2 * tail / 2 ** n)


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


# ------------------------------------------------------------------ table container
@dataclass
class Table:
    tid: str
    slug: str
    title: str
    header: list[str]
    rows: list[list[str]]
    notes: list[str]
    sources: list[str]
    paper: str
    csv_header: list[str] | None = None
    csv_rows: list[list] | None = None
    align: str | None = None
    wide: bool = False
    extra: list[str] = field(default_factory=list)


TABLES: list[Table] = []


# ================================================================== retrieval
def retrieval() -> dict:
    qrel = {r["key"]: GAIN[r["grade"]] for r in jl(OUT / "v3_pooled_relevance.jsonl") if r.get("grade")}
    kc_gains = defaultdict(list)
    for k, g in qrel.items():
        kc_gains[k.split("|")[0]].append(g)
    n_rel = {k: sum(1 for g in v if g > 0) for k, v in kc_gains.items()}
    by_arm = defaultdict(dict)
    for r in jl(OUT / "ablation_rows.jsonl"):
        by_arm[r["arm"]][r["unit_id"]] = r
    # Some passage texts were redacted for anonymous review, which changes their hash; map them back
    # to the key under which their label is stored.
    alias = json.loads((DATA / "redacted_passage_keys.json").read_text(encoding="utf-8"))["aliases"]

    def key(kc, text):
        k = f"{kc}|{pid(text)}"
        return alias.get(k, k)

    per = {name: defaultdict(dict) for name in ARMS}
    for name, arm in ARMS.items():
        for kc, r in by_arm[arm].items():
            if n_rel.get(kc, 0) == 0:
                continue
            gains = [qrel.get(key(kc, e["text"])) for e in r.get("candidate_system_evidence") or []]
            gains = [g for g in gains if g is not None]
            if not gains:
                continue
            ideal = sorted(kc_gains[kc], reverse=True)
            for k in KS:
                top = gains[:k]
                nrel = sum(1 for g in top if g > 0)
                per[name][f"P@{k}"][kc] = nrel / k
                per[name][f"R@{k}"][kc] = nrel / n_rel[kc]
                dcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(top))
                idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal[:k]))
                per[name][f"nDCG@{k}"][kc] = dcg / idcg if idcg else 0.0

    def paired(a, b, m, rng):
        ka, kb = per[a][m], per[b][m]
        ks = sorted(set(ka) & set(kb))
        d = [ka[k] - kb[k] for k in ks]
        lo, hi = boot_ci(d, rng)
        return {"n": len(ks), "a": st.mean(ka[k] for k in ks), "b": st.mean(kb[k] for k in ks),
                "d": st.mean(d), "lo": lo, "hi": hi}

    # the four stored comparisons, in their stored order on one random stream
    stored = json.loads((OUT / "retrieval_paired_ci.json").read_text(encoding="utf-8"))["comparisons"]
    stored_names = {"AutoKLib": "Proposed", "DOS RAG": "DOS-RAG",
                    "DOS RAG, matched budget": "DOS-RAG budget-matched", "Dense": "BaseDense"}
    res = {}
    rng = random.Random(SEED_RETRIEVAL)
    for a, b in (("AutoKLib", "DOS RAG"), ("AutoKLib", "Dense"), ("DOS RAG", "Dense"),
                 ("DOS RAG", "DOS RAG, matched budget")):
        for m in METRICS:
            r = res.setdefault((a, b), {})[m] = paired(a, b, m, rng)
            s = stored[f"{stored_names[a]} vs {stored_names[b]}"][m]
            check(f"{a} vs {b} {m} n", r["n"], s["n_kcs"])
            check(f"{a} vs {b} {m} diff", round(r["d"], 4), s["paired_diff"])
            check(f"{a} vs {b} {m} ci", [round(r["lo"], 4), round(r["hi"], 4)], s["ci95"])
    # comparison added for the camera-ready: its own stream with the same seed
    rng = random.Random(SEED_RETRIEVAL)
    for m in METRICS:
        res.setdefault(("AutoKLib", "DOS RAG, matched budget"), {})[m] = \
            paired("AutoKLib", "DOS RAG, matched budget", m, rng)

    # per-method means over each method's own scored units (the convention of the paper's table)
    own = {name: {m: (len(per[name][m]), st.mean(per[name][m].values())) for m in METRICS} for name in ARMS}
    ir = json.loads((OUT / "v3_analysis.json").read_text(encoding="utf-8"))["ir_metrics"]
    for name, arm in ARMS.items():
        for m in METRICS:
            check(f"{name} {m} mean", round(own[name][m][1], 4), ir[arm][m])
    return {"pairs": res, "own": own}


def t_retrieval(R: dict) -> None:
    own = R["own"]
    names = list(ARMS)
    rows = [["Retrieved tokens per unit"] + [n0(TOKENS[n]) for n in names],
            ["Units scored"] + [str(own[n]["nDCG@10"][0]) for n in names]]
    csv_rows = [["tokens_per_unit"] + [TOKENS[n] for n in names],
                ["units_scored"] + [own[n]["nDCG@10"][0] for n in names]]
    for m in METRICS:
        rows.append([m] + [f4(own[n][m][1]) for n in names])
        csv_rows.append([m] + [round(own[n][m][1], 4) for n in names])
    TABLES.append(Table(
        "T01", "T01_retrieval_by_method", "Retrieval quality of each method on Data Mining",
        ["Measure"] + names, rows,
        notes=[
            "Means over the units each method could be scored on: units with at least one relevant "
            "pooled passage and a non-empty evidence set. These are the per-method columns of the "
            "paper's retrieval table, given here for all nine measures and with the matched-budget "
            "condition added. Paired differences on common units are in T02.",
            "The matched-budget condition keeps the highest-ranked DOS RAG chunks up to about the "
            "AutoKLib text budget. Higher is better for every measure except retrieved tokens.",
        ],
        sources=["evaluation_suite/reference_eval/output/ablation_rows.jsonl",
                 "evaluation_suite/reference_eval/output/v3_pooled_relevance.jsonl",
                 "evaluation_suite/reference_eval/output/v3_analysis.json (stored means, checked)"],
        paper="Retrieval table (Results, Retrieval quality); P@5, R@5 and P@20 are repository-only",
        csv_header=["measure", "autoklib", "dos_rag", "dos_rag_matched_budget", "dense"],
        csv_rows=csv_rows))


def t_retrieval_pairs(R: dict) -> None:
    order = [("AutoKLib", "DOS RAG"), ("AutoKLib", "DOS RAG, matched budget"), ("AutoKLib", "Dense"),
             ("DOS RAG", "DOS RAG, matched budget"), ("DOS RAG", "Dense")]
    short = {"AutoKLib": "AutoKLib", "DOS RAG": "DOS RAG", "DOS RAG, matched budget": "Matched",
             "Dense": "Dense"}
    header = ["Measure"] + [f"{short[a]} - {short[b]}" for a, b in order]
    rows = [["Units"] + [str(R["pairs"][p]["nDCG@10"]["n"]) for p in order]]
    for m in METRICS:
        cells = []
        for p in order:
            r = R["pairs"][p][m]
            star = "*" if (r["lo"] > 0) == (r["hi"] > 0) and r["lo"] != 0 and r["hi"] != 0 else ""
            cells.append(f"{s4(r['d'])} {ci(r['lo'], r['hi'])}{star}")
        rows.append([m] + cells)
    csv_rows = []
    for p in order:
        for m in METRICS:
            r = R["pairs"][p][m]
            csv_rows.append([p[0], p[1], m, r["n"], round(r["a"], 4), round(r["b"], 4), round(r["d"], 4),
                             round(r["lo"], 4), round(r["hi"], 4),
                             (r["lo"] > 0 and r["hi"] > 0) or (r["lo"] < 0 and r["hi"] < 0)])
    TABLES.append(Table(
        "T02", "T02_retrieval_paired_differences", "Paired retrieval differences on Data Mining",
        header, rows,
        notes=[
            "Each cell is the mean paired difference over the units both methods could be scored on, "
            "with a 95% percentile bootstrap interval (10,000 resamples of units). A star marks an "
            "interval that excludes zero; an interval that includes zero shows no detected "
            "difference, not equivalence.",
            "AutoKLib - DOS RAG is the difference column of the paper's retrieval table. "
            "DOS RAG - Matched is the budget sensitivity analysis whose complete paired results the "
            "paper refers to this repository for, and AutoKLib - Dense is the complete nine-measure "
            "comparison with the dense baseline. These four comparisons reproduce "
            "retrieval_paired_ci.json exactly. AutoKLib - Matched was added for the camera-ready "
            "version and uses its own random stream with the same seed.",
        ],
        sources=["evaluation_suite/reference_eval/output/retrieval_paired_ci.json (stored, checked)",
                 "evaluation_suite/reference_eval/analyse_retrieval_paired.py (procedure)"],
        paper="Retrieval table and text of Results, Retrieval quality; the full grid is repository-only",
        csv_header=["method_a", "method_b", "measure", "units", "mean_a", "mean_b", "paired_diff",
                    "ci95_low", "ci95_high", "ci_excludes_zero"],
        csv_rows=csv_rows, wide=True))


# ================================================================== drafts
def draft_status() -> dict:
    out = defaultdict(Counter)
    for r in jl(OUT / "ablation_rows.jsonl"):
        s = r["draft_status_INTERNAL_DO_NOT_SHOW"]
        if s == "abstained":
            out[r["arm"]]["abstained"] += 1
        elif s == "TECHNICAL_FAILURE_NO_DRAFT":
            out[r["arm"]]["technical_failure"] += 1
        elif (r.get("candidate_draft") or "").strip():
            out[r["arm"]]["drafted"] += 1
        else:
            raise SystemExit(f"unexpected empty draft for {r['eval_row_id']}")
    return out


def grounding() -> tuple[dict, dict]:
    """Per-arm grounding under both judges, computed as build_paper_numbers.py computes it."""
    ss = {r["key"]: r for r in jl(OUT / "v3_selene_stored_ablation.jsonl") if r.get("labels")}
    mc = {r["key"]: r for r in jl(OUT / "v3_minicheck_ablation.jsonl") if r.get("probs")}
    per = defaultdict(lambda: {"s": [], "m": []})
    pairs = []
    for k, s in ss.items():
        m = mc.get(k)
        if not m or len(s["labels"]) != len(m["probs"]):
            continue
        per[s["arm"]]["s"].append(sum(1 for x in s["labels"] if x == "SUPPORTED") / len(s["labels"]))
        per[s["arm"]]["m"].append(sum(1 for p in m["probs"] if p is not None and p >= .5) / len(m["probs"]))
        for lab, p in zip(s["labels"], m["probs"]):
            if p is not None:
                pairs.append((lab == "SUPPORTED", p >= .5))
    g = {a: {"primary": st.mean(d["s"]), "secondary": st.mean(d["m"]), "drafts": len(d["s"])}
         for a, d in per.items()}
    stored = {}
    with open(CONS / "PAPER_NUMBERS_SOURCE_OF_TRUTH.csv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["metric"].startswith("groundedness"):
                key = "primary" if "Selene" in row["metric"] else "secondary"
                stored[(row["arm"], key)] = (float(row["value"]), int(row["denominator"].split()[0]))
    for (arm, key), (val, n) in stored.items():
        check(f"grounding {arm} {key}", round(g[arm][key], 4), val)
        check(f"grounding {arm} drafts", g[arm]["drafts"], n)

    n = len(pairs)
    bs = sum(1 for a, b in pairs if a and b)
    bn = sum(1 for a, b in pairs if not a and not b)
    so = sum(1 for a, b in pairs if a and not b)
    mo = sum(1 for a, b in pairs if not a and b)
    raw = (bs + bn) / n
    pi = ((bs + so) / n + (bs + mo) / n) / 2
    pe = 2 * pi * (1 - pi)
    agree = {"claims": n, "raw": raw, "ac1": (raw - pe) / (1 - pe), "both_supported": bs,
             "both_not": bn, "primary_only": so, "secondary_only": mo}
    check("matched claims", n, 7747)
    return g, agree


def coverage() -> dict:
    v2 = json.loads((OUT / "v2_report.json").read_text(encoding="utf-8"))
    return v2


def t_draft_layer(G: dict, S: dict, V2: dict) -> None:
    rows, csv_rows = [], []
    for name, arm in DRAFT_ARMS.items():
        cov = V2["summary_by_arm"][arm]["nugget_recall"]
        adj = V2["length_adjusted"]["nugget_recall"]["by_arm"][arm]["length_adjusted"]
        g = G[arm]
        rows.append([name, n0(TOKENS[name]), str(S[arm]["drafted"]), f"{f4(g['primary'])} ({g['drafts']})",
                     f4(g["secondary"]), f4(cov), f4(adj)])
        csv_rows.append([name, TOKENS[name], S[arm]["drafted"], g["drafts"], round(g["primary"], 4),
                         round(g["secondary"], 4), cov, adj])
    TABLES.append(Table(
        "T03", "T03_draft_layer_retrieval_experiment", "Draft-layer results of the retrieval experiment",
        ["Retrieval", "Tokens/unit", "Drafted /159", "Grounding, primary (drafts)", "Grounding, secondary",
         "Coverage, scorable", "Coverage, length-adj."], rows,
        notes=[
            "All four configurations use the same Qwen drafter. Grounding is the share of a draft's "
            "claims judged supported, averaged over drafts with a valid claim-level measurement under "
            "both judges. The primary judge is Selene-1-Llama-3.3-70B; the secondary judge is "
            "MiniCheck-Flan-T5-Large (see the instrument note in README.md).",
            "Coverage is the share of vital reference nuggets a draft fully recovers, over the 151 "
            "units that could be scored, with an abstention counting as zero. The length-adjusted "
            "column reweights drafted units only, across five pooled draft-length groups, so the two "
            "coverage columns cover different sets of units.",
            "The matched-budget row is repository-only; the paper's table has the other three rows.",
        ],
        sources=["evaluation_suite/reference_eval/output/v3_selene_stored_ablation.jsonl",
                 "evaluation_suite/reference_eval/output/v3_minicheck_ablation.jsonl",
                 "evaluation_suite/reference_eval/output/v2_report.json",
                 "evaluation_suite/paper_consolidation/PAPER_NUMBERS_SOURCE_OF_TRUTH.csv (stored, checked)"],
        paper="Draft-layer table (Results, Draft grounding and reference coverage)",
        csv_header=["retrieval", "tokens_per_unit", "drafted_of_159", "grounding_drafts",
                    "grounding_primary", "grounding_secondary", "coverage_scorable",
                    "coverage_length_adjusted"],
        csv_rows=csv_rows, wide=True))


def t_coverage_pairs(V2: dict, family: str, names: dict, tid: str, slug: str, title: str,
                     paper: str, note: str) -> None:
    pc = V2["paired_comparisons"][family]["nugget_recall"]
    lr = V2["length_robustness_nugget_recall"]
    inv = {v: k for k, v in names.items()}
    rows, csv_rows = [], []
    for key, r in pc.items():
        a, b = key.split(" vs ")
        l = lr[key]
        rows.append([f"{inv[a]} - {inv[b]}", str(r["n_kcs"]), f"{s4(r['mean_diff'])} {ci(*r['ci95'])}",
                     f"{r['better_a1']} / {r['better_a2']}", pfmt(r["holm_p"]), str(l["n_kcs"]),
                     f"{s4(l['adjusted_diff'])} {ci(*l['ci95'])}"])
        csv_rows.append([inv[a], inv[b], r["n_kcs"], r["mean_diff"], r["ci95"][0], r["ci95"][1],
                         r["better_a1"], r["better_a2"], r["holm_p"], l["n_kcs"], l["raw_diff"],
                         l["adjusted_diff"], l["ci95"][0], l["ci95"][1]])
    TABLES.append(Table(
        tid, slug, title,
        ["Comparison", "Units", "Coverage difference [95% CI]", "Better A / B", "Holm p",
         "Units (drafted)", "Length-adjusted difference [95% CI]"], rows,
        notes=[note,
               "Paired differences over units, 95% percentile bootstrap intervals (10,000 resamples). "
               "Better A / B counts the units on which each side scores higher; the p value is an "
               "exact paired test, Holm-corrected within the comparison family. The length-adjusted "
               "difference is computed over units drafted by both sides."],
        sources=["evaluation_suite/reference_eval/output/v2_report.json",
                 "evaluation_suite/reference_eval/output/V2_RESULTS.md"],
        paper=paper,
        csv_header=["a", "b", "units", "diff", "ci95_low", "ci95_high", "units_a_better",
                    "units_b_better", "holm_p", "units_drafted_both", "raw_diff_drafted",
                    "length_adjusted_diff", "adj_ci95_low", "adj_ci95_high"],
        csv_rows=csv_rows, wide=True))


def t_drafters(G: dict, S: dict, V2: dict) -> None:
    rows, csv_rows = [], []
    for name, arm in DRAFTER_ARMS.items():
        cov = V2["summary_by_arm"][arm]["nugget_recall"]
        la = V2["length_adjusted"]["nugget_recall"]["by_arm"][arm]
        g = G[arm]
        rows.append([name, str(S[arm]["drafted"]), f"{f4(g['primary'])} ({g['drafts']})", f4(g["secondary"]),
                     f4(cov), f4(la["raw_drafted_only"]), f4(la["length_adjusted"])])
        csv_rows.append([name, S[arm]["drafted"], g["drafts"], round(g["primary"], 4), round(g["secondary"], 4),
                         cov, la["raw_drafted_only"], la["length_adjusted"]])
    TABLES.append(Table(
        "T05", "T05_draft_layer_three_drafters", "Data Mining draft-layer results for the three drafters",
        ["Drafter", "Drafted /159", "Grounding, primary (drafts)", "Grounding, secondary",
         "Coverage, scorable", "Coverage, drafted only", "Coverage, length-adj."], rows,
        notes=[
            "All three drafters read the same AutoKLib evidence packs. The Qwen run is the seed "
            "configuration from which the expert reference was built, so its coverage is not "
            "comparable with the other two (see T14). Measures as in T03.",
            "The same drafts were judged a second time in the cross-domain run (T06), which gives "
            "slightly different primary-judge values for Data Mining.",
        ],
        sources=["evaluation_suite/reference_eval/output/v3_selene_stored_ablation.jsonl",
                 "evaluation_suite/reference_eval/output/v3_minicheck_ablation.jsonl",
                 "evaluation_suite/reference_eval/output/v2_report.json"],
        paper="Results, Model and domain sensitivity (\"complete Data Mining draft-layer results for the three drafters\")",
        csv_header=["drafter", "drafted_of_159", "grounding_drafts", "grounding_primary",
                    "grounding_secondary", "coverage_scorable", "coverage_drafted_only",
                    "coverage_length_adjusted"],
        csv_rows=csv_rows, wide=True))


# ================================================================== cross-domain
def crossed() -> dict:
    rows = {r["eval_row_id"]: r for r in jl(OUT / "crossed_rows.jsonl")}
    per = {}
    for r in jl(OUT / "v3_crossed_groundedness.jsonl"):
        if "error" in r or r.get("abstained"):
            continue
        vs = r.get("verdicts") or []
        src = rows.get(r["key"])
        if not vs or not src:
            continue
        per[(src["unit_id"], src["domain"], src["drafter"])] = \
            sum(1 for v in vs if v["label"] == "SUPPORTED") / len(vs)
    cells = defaultdict(list)
    for (kc, dom, drf), v in per.items():
        cells[(dom, drf)].append(v)
    stored = json.loads((OUT / "v3_analysis.json").read_text(encoding="utf-8"))["groundedness_by_cell"]
    for (dom, drf), v in cells.items():
        check(f"crossed {dom} {drf} n", len(v), stored[f"{dom}|{drf}"]["n"])
        check(f"crossed {dom} {drf} mean", round(st.mean(v), 4), stored[f"{dom}|{drf}"]["mean"])
    return {"per": per, "cells": cells}


DOMAINS = [("datamining", "Data Mining"), ("mathematics", "Mathematics"), ("sociology", "Sociology")]
DRAFTERS = [("Q", "Qwen"), ("G", "Gemma"), ("D", "DeepSeek")]


def t_crossed(C: dict) -> None:
    rows, csv_rows = [], []
    for dom, dname in DOMAINS:
        cells = [C["cells"][(dom, d)] for d, _ in DRAFTERS]
        rows.append([dname] + [f"{f4(st.mean(v))} ({len(v)})" for v in cells])
        for (d, nm), v in zip(DRAFTERS, cells):
            csv_rows.append([dname, nm, len(v), round(st.mean(v), 4)])
    TABLES.append(Table(
        "T06", "T06_grounding_across_domains", "Grounding across three drafters and three domains",
        ["Domain"] + [nm for _, nm in DRAFTERS], rows,
        notes=["Per-claim grounding under the primary judge, averaged over drafts. Parentheses give "
               "the number of drafts with a valid claim-level measurement. Mathematics has 71 units, "
               "Data Mining 159 and Sociology 149."],
        sources=["evaluation_suite/reference_eval/output/v3_crossed_groundedness.jsonl",
                 "evaluation_suite/reference_eval/output/crossed_rows.jsonl",
                 "evaluation_suite/reference_eval/output/v3_analysis.json (stored, checked)"],
        paper="Cross-domain table (Results, Model and domain sensitivity)",
        csv_header=["domain", "drafter", "drafts", "grounding_primary"], csv_rows=csv_rows))


def t_crossed_tests(C: dict) -> None:
    per = C["per"]
    comps = [("G", "Q"), ("D", "Q"), ("D", "G")]
    nm = dict(DRAFTERS)
    rows, csv_rows = [], []
    for dom, dname in DOMAINS:
        res = []
        for a, b in comps:
            ks = sorted(k for (k, d, m) in per if d == dom and m == a and (k, dom, b) in per)
            diffs = [per[(k, dom, a)] - per[(k, dom, b)] for k in ks]
            lo, hi = boot_ci(diffs, random.Random(SEED_GROUNDING))
            pos, neg = sum(1 for x in diffs if x > 0), sum(1 for x in diffs if x < 0)
            res.append((a, b, len(ks), st.mean(diffs), lo, hi, pos, neg, sign_test(pos, neg)))
        adj = holm([r[-1] for r in res])
        for r, h in zip(res, adj):
            a, b, n, d, lo, hi, pos, neg, p = r
            rows.append([dname, f"{nm[a]} - {nm[b]}", str(n), f"{s4(d)} {ci(lo, hi)}", f"{pos} / {neg}",
                         pfmt(p), pfmt(h)])
            csv_rows.append([dname, nm[a], nm[b], n, round(d, 4), round(lo, 4), round(hi, 4), pos, neg,
                             f"{p:.3e}", f"{h:.3e}"])
    TABLES.append(Table(
        "T07", "T07_drafter_paired_tests_by_domain", "Paired drafter comparisons of grounding within each domain",
        ["Domain", "Comparison", "Units", "Difference [95% CI]", "A higher / B higher", "Sign test p",
         "Holm p"], rows,
        notes=["Differences in per-claim grounding (primary judge) over the units both drafters drafted. "
               "95% percentile bootstrap intervals with 10,000 resamples of units; exact two-sided paired "
               "sign test with ties dropped; Holm correction over the three comparisons within each "
               "domain. These are the paired tests the paper summarises under Model and domain "
               "sensitivity; this table "
               "computes them from the stored claim labels with the procedure of the paper's "
               "statistics section."],
        sources=["evaluation_suite/reference_eval/output/v3_crossed_groundedness.jsonl",
                 "evaluation_suite/reference_eval/output/crossed_rows.jsonl"],
        paper="Text of Results, Model and domain sensitivity (\"Paired tests within each domain\")",
        align="llrrrrr",
        csv_header=["domain", "drafter_a", "drafter_b", "units", "diff", "ci95_low", "ci95_high",
                    "units_a_higher", "units_b_higher", "sign_test_p", "holm_p"],
        csv_rows=csv_rows, wide=True))


# ================================================================== abstention and review
def t_abstention(S: dict) -> None:
    lib = {r["knowledge_unit_id"]: r for r in jl(LIB / "04_gold" / "expert_adjudicated_reference_kc_library.jsonl")}
    unsup = {k for k, r in lib.items() if r["support_state"] == "UNSUPPORTED"}
    check("expert-unsupported units", len(unsup), 7)
    rows_by_arm = defaultdict(dict)
    for r in jl(OUT / "ablation_rows.jsonl"):
        rows_by_arm[r["arm"]][r["unit_id"]] = r["draft_status_INTERNAL_DO_NOT_SHOW"]
    arms = [("AutoKLib", "extrinsic_P-Q", "Retrieval"), ("DOS RAG", "extrinsic_DOS-Q", "Retrieval"),
            ("DOS RAG, matched budget", "sensitivity_DOS-Q_matched", "Retrieval"),
            ("Dense", "extrinsic_B-Q", "Retrieval"), ("Qwen", "intrinsic_P-Q", "Drafter"),
            ("Gemma", "intrinsic_P-G", "Drafter"), ("DeepSeek", "intrinsic_P-D", "Drafter")]
    rows, csv_rows = [], []
    for name, arm, exp in arms:
        st_ = rows_by_arm[arm]
        abst = {k for k, s in st_.items() if s == "abstained"}
        fail = {k for k, s in st_.items() if s == "TECHNICAL_FAILURE_NO_DRAFT"}
        a_u, a_s = len(abst & unsup), len(abst - unsup)
        d_u = len(unsup - abst - fail)
        prec = a_u / len(abst) if abst else float("nan")
        rec = a_u / len(unsup)
        rows.append([exp, name, str(S[arm]["drafted"]), str(len(abst)), str(len(fail)), str(a_u), str(a_s),
                     str(d_u), f"{prec:.2f}", f"{rec:.2f}"])
        csv_rows.append([exp, name, S[arm]["drafted"], len(abst), len(fail), a_u, a_s, d_u,
                         round(prec, 4), round(rec, 4)])
    TABLES.append(Table(
        "T08", "T08_abstention_vs_expert_support", "Abstention against the expert's support labels",
        ["Experiment", "Configuration", "Drafted", "Abstained", "Technical failure",
         "Abstained, unsupported", "Abstained, supported", "Drafted, unsupported", "Precision", "Recall"],
        rows,
        notes=["The expert marked 7 of the 159 Data Mining units as lacking sufficient support in the "
               "course materials and 152 as supported or partially supported. Abstention is read as a "
               "detector of the 7 unsupported units: precision is the share of abstentions that fall "
               "on them and recall the share of them that received an abstention. A technical failure "
               "produced no draft and is not counted as an abstention.",
               "AutoKLib and the Qwen drafter-experiment run read the same evidence packs."],
        sources=["evaluation_suite/reference_eval/output/ablation_rows.jsonl",
                 "evaluation_suite/reference_library/04_gold/expert_adjudicated_reference_kc_library.jsonl"],
        paper="Results, Abstention and expert review (precision and recall)",
        align="llrrrrrrrr",
        csv_header=["experiment", "configuration", "drafted", "abstained", "technical_failure",
                    "abstained_on_unsupported", "abstained_on_supported", "drafted_on_unsupported",
                    "precision", "recall"],
        csv_rows=csv_rows, wide=True))


def t_review() -> None:
    lib = jl(LIB / "04_gold" / "expert_adjudicated_reference_kc_library.jsonl")
    act = Counter(r["review_action"] for r in lib)
    sup = Counter(r["support_state"] for r in lib)
    labels = [("ACCEPT", "Unchanged"), ("MINOR_EDIT", "Minor edit"), ("MAJOR_EDIT", "Major edit"),
              ("REPLACE", "Replaced"), ("NO_REFERENCE_CORPUS_UNSUPPORTED", "Insufficient support, no entry")]
    for k, want in zip([k for k, _ in labels], (117, 10, 15, 10, 7)):
        check(f"review {k}", act[k], want)
    rows = [[lab, str(act[k]), f"{100 * act[k] / len(lib):.1f}%"] for k, lab in labels]
    rows.append(["Total", str(len(lib)), "100.0%"])
    TABLES.append(Table(
        "T09", "T09_expert_review_outcomes", "Outcome of the expert review of the 159 Data Mining drafts",
        ["Review outcome", "Units", "Share"], rows,
        notes=["One expert, who is also an author, reviewed every AutoKLib-Qwen draft against the "
               "course materials in the review console, with the draft and its evidence visible. Minor "
               "and major edits were assigned by the size of the change from the draft. Support states "
               f"in the final reference: {sup['SUPPORTED']} supported, {sup['PARTIALLY_SUPPORTED']} "
               f"partially supported, {sup['UNSUPPORTED']} unsupported.",
               "These counts describe the editing observed in this workflow. They are not model "
               "accuracy and not a measure of time saved; since the expert saw each draft, the "
               "unchanged count is best read as an upper bound."],
        sources=["evaluation_suite/reference_library/04_gold/expert_adjudicated_reference_kc_library.jsonl"],
        paper="Results, Abstention and expert review",
        csv_header=["review_outcome", "units", "share"],
        csv_rows=[[lab, act[k], round(act[k] / len(lib), 4)] for k, lab in labels]))


# ================================================================== component ablation
VARIANTS = [("prf", "Pseudo-relevance feedback"), ("structural", "Structural search"),
            ("relative_floor", "Relative threshold"), ("sibling", "Sibling check"),
            ("context", "Context recovery")]


def t_ablation() -> None:
    d = json.loads((DATA / "component_ablation_results.json").read_text(encoding="utf-8"))
    header = ["Measure"] + [f"{lab} off" for _, lab in VARIANTS]
    rows = [["Units"] + [str(d[v]["diff_vs_full"]["nDCG@10"][0]) for v, _ in VARIANTS]]
    csv_rows = []
    for m in METRICS:
        cells = []
        for v, lab in VARIANTS:
            n, dd, lo, hi = d[v]["diff_vs_full"][m]
            star = "*" if (lo > 0 and hi > 0) or (lo < 0 and hi < 0) else ""
            cells.append(f"{s4(dd)} {ci(lo, hi)}{star}")
            csv_rows.append([lab, m, n, dd, lo, hi, (lo > 0 and hi > 0) or (lo < 0 and hi < 0)])
        rows.append([m] + cells)
    TABLES.append(Table(
        "T10", "T10_component_ablation_retrieval", "Component ablation: change in retrieval quality",
        header, rows,
        notes=["The AutoKLib evidence packs for Data Mining were rebuilt five times, each time with one "
               "component switched off, and every new passage in a pack's top 20 was judged by the "
               "unchanged primary judge. Each cell is the paired difference variant minus full pipeline "
               "with a 95% percentile bootstrap interval (10,000 resamples); a star marks an interval "
               "that excludes zero. All packs are scored in AutoKLib's own relevance order. These are "
               "single runs on Data Mining, and the drafts were not regenerated."],
        sources=["tables/data/component_ablation_results.json"],
        paper="Results, Retrieval quality (component ablation)",
        csv_header=["component_switched_off", "measure", "units", "diff_vs_full", "ci95_low",
                    "ci95_high", "ci_excludes_zero"],
        csv_rows=csv_rows, wide=True))

    rows, csv_rows = [], []
    for v, lab in [("none", "Full pipeline")] + [(v, f"{lab} off") for v, lab in VARIANTS]:
        r = d[v]
        s = r["support_states"]
        rows.append([lab, f"{r['mean_passages']:.2f}", n0(round(r["mean_chars"])), str(r["empty_packets"]),
                     str(s.get("draftable", 0)), str(s.get("weak_fallback", 0)),
                     str(s.get("insufficient_support", 0)), f"{r['insufficient_on_expert_unsupported']} / 7",
                     str(r["insufficient_on_expert_supported"])])
        csv_rows.append([lab, r["mean_passages"], r["mean_chars"], r["empty_packets"], s.get("draftable", 0),
                         s.get("weak_fallback", 0), s.get("insufficient_support", 0),
                         r["insufficient_on_expert_unsupported"], r["insufficient_on_expert_supported"]])
    TABLES.append(Table(
        "T11", "T11_component_ablation_packs", "Component ablation: evidence packs and support states",
        ["Configuration", "Passages per pack", "Characters per pack", "Empty packs", "Draftable",
         "Weak fallback", "Insufficient", "Insufficient on unsupported", "Insufficient on supported"],
        rows,
        notes=["Means and counts over the 159 Data Mining units. The last two columns compare the "
               "evidence stage's insufficient-support state with the expert's labels (7 unsupported, "
               "152 supported or partially supported)."],
        sources=["tables/data/component_ablation_results.json"],
        paper="Results, Retrieval quality (component ablation)",
        csv_header=["configuration", "mean_passages", "mean_chars", "empty_packs", "draftable",
                    "weak_fallback", "insufficient_support", "insufficient_on_expert_unsupported",
                    "insufficient_on_expert_supported"],
        csv_rows=csv_rows, wide=True))

    rp = json.loads((DATA / "component_ablation_removed_passages.json").read_text(encoding="utf-8"))
    rows, csv_rows = [], []
    for lab, r in rp["filters"].items():
        judged = r["DEFINITIONAL"] + r["RELATED"] + r["NOT_RELEVANT"]
        rows.append([lab[0].upper() + lab[1:], str(r["removed_passages"]), str(judged),
                     f"{r['NOT_RELEVANT']} ({100 * r['NOT_RELEVANT'] / judged:.1f}%)",
                     f"{r['RELATED']} ({100 * r['RELATED'] / judged:.1f}%)",
                     f"{r['DEFINITIONAL']} ({100 * r['DEFINITIONAL'] / judged:.1f}%)", str(r["UNJUDGED"])])
        csv_rows.append([lab, r["removed_passages"], judged, r["NOT_RELEVANT"], r["RELATED"],
                         r["DEFINITIONAL"], r["UNJUDGED"]])
    TABLES.append(Table(
        "T12", "T12_passages_removed_by_filters", "Passages removed by the relative threshold and the sibling check",
        ["Filter", "Passages removed", "Judged", "Not relevant", "Related", "Definitional", "Unjudged"], rows,
        notes=["Passages that enter the packs when the filter is switched off but are absent from the "
               "full pipeline's packs, by relevance grade. Percentages are of the judged passages. "
               "Unjudged passages fall outside every pooled top 20 and carry no grade."],
        sources=["tables/data/component_ablation_removed_passages.json"],
        paper="Results, Retrieval quality (component ablation)",
        csv_header=["filter", "passages_removed", "judged", "not_relevant", "related", "definitional",
                    "unjudged"],
        csv_rows=csv_rows))


# ================================================================== reference checks
def t_seed_checks(V2: dict) -> None:
    audit = jl(LIB / "05_seed_bias_audit" / "comparison" / "seed_audit_round2.jsonl")
    c = Counter(r.get("relationship") if r["status"] == "OK" else "SUPPORT_BOUNDARY" for r in audit)
    cats = [("SUBSTANTIVELY_EQUIVALENT", "Substantively equivalent"),
            ("BOTH_VALID_DIFFERENT_FORMULATION", "Different but valid formulation"),
            ("SEEDED_MISSING_CONTENT", "Reconstruction has relevant content the reference lacks"),
            ("BLIND_MISSING_CONTENT", "Reference has relevant content the reconstruction lacks"),
            ("SEEDED_EXTRA_UNSUPPORTED", "Reference asserts content the sources do not support"),
            ("BLIND_EXTRA_UNSUPPORTED", "Reconstruction asserts content the sources do not support"),
            ("MATERIAL_SEMANTIC_DIFFERENCE", "Disagree about what the concept is"),
            ("SUPPORT_BOUNDARY", "Not compared: support-boundary case")]
    check("seed audit units", len(audit), 30)
    check("seed audit equivalent", c["SUBSTANTIVELY_EQUIVALENT"], 12)
    check("seed audit different", c["BOTH_VALID_DIFFERENT_FORMULATION"], 13)
    rows = [[lab, str(c[k])] for k, lab in cats] + [["Total sampled", str(len(audit))]]
    TABLES.append(Table(
        "T13", "T13_seed_blind_reconstruction_audit", "Seed-blind reconstruction audit",
        ["Relationship between reconstruction and reference", "Units"], rows,
        notes=["An independent reviewer who is not an author rebuilt 30 sampled entries directly from "
               "the course materials without seeing the machine draft or the reference. The primary "
               "judge then compared each reconstruction with the reference entry without being told "
               "which was which; the categories were assigned by the judge, not by a person. In the "
               "four support-boundary cases one side had no entry, so no content comparison was made "
               "(see Abstention and expert review in the paper)."],
        sources=["evaluation_suite/reference_library/05_seed_bias_audit/comparison/seed_audit_round2.jsonl",
                 "evaluation_suite/reference_library/05_seed_bias_audit/run_seed_audit_comparison.py (categories)"],
        paper="Evaluation protocol for Steps 4-5 (seed-blind audit)",
        csv_header=["relationship", "units"], csv_rows=[[k, c[k]] for k, _ in cats]))

    overlap = [("Qwen, drafter experiment (seed configuration)", "intrinsic_P-Q", 0.8074),
               ("AutoKLib, retrieval experiment (Qwen)", "extrinsic_P-Q", 0.3151),
               ("Gemma", "intrinsic_P-G", 0.0889),
               ("DOS RAG, matched budget (Qwen)", "sensitivity_DOS-Q_matched", 0.0540),
               ("DOS RAG (Qwen)", "extrinsic_DOS-Q", 0.0514),
               ("Dense (Qwen)", "extrinsic_B-Q", 0.0428),
               ("DeepSeek", "intrinsic_P-D", 0.0147)]
    la = V2["length_adjusted"]["nugget_recall"]["by_arm"]
    rows = [[lab, f4(o), f4(la[arm]["raw_drafted_only"]), f4(V2["summary_by_arm"][arm]["nugget_recall"])]
            for lab, arm, o in overlap]
    TABLES.append(Table(
        "T14", "T14_seed_overlap_and_coverage", "Lexical overlap with the reference and reference coverage",
        ["Configuration", "8-gram overlap with reference", "Coverage, drafted only", "Coverage, scorable"],
        rows,
        notes=["The expert reference was built from the Qwen drafter-experiment run, and 117 of its 159 "
               "entries are that run's drafts unchanged. Overlap is the share of a draft's word "
               "8-grams that also occur in the reference entry, averaged over drafted units. High "
               "coverage at near-zero overlap (DeepSeek) shows that coverage does not require "
               "reproducing the reference's wording; it cannot rule out a preference for the seed's "
               "choice of content."],
        sources=["evaluation_suite/EVALUATION_FINDINGS.md (8-gram overlap table)",
                 "evaluation_suite/reference_eval/output/v2_report.json"],
        paper="Evaluation protocol for Steps 4-5 (lexical overlap)",
        csv_header=["configuration", "eight_gram_overlap", "coverage_drafted_only", "coverage_scorable"],
        csv_rows=[[lab, o, la[arm]["raw_drafted_only"], V2["summary_by_arm"][arm]["nugget_recall"]]
                  for lab, arm, o in overlap]))


# ================================================================== instrument checks
def t_instruments(agree: dict) -> None:
    h = json.loads((DATA / "relevance_label_human_check.json").read_text(encoding="utf-8"))
    b, t = h["binary_relevant_vs_not"], h["three_way_graded"]
    rows = [["Binary (relevant or not), used by P@k and R@k", str(b["n_pairs"]), f4(b["unweighted_raw_agreement"]),
             f4(b["pool_reweighted_raw_agreement"]), f4(b["cohen_kappa_unweighted"]), f4(b["gwet_ac1_unweighted"])],
            ["Three grades, used by nDCG@k", str(t["n_pairs"]), f4(t["unweighted_raw_agreement"]),
             f4(t["pool_reweighted_raw_agreement"]), f4(t["cohen_kappa_unweighted"]), f4(t["gwet_ac1_unweighted"])]]
    cm = t["confusion_human_rows_selene_cols"]
    g = ["DEFINITIONAL", "RELATED", "NOT_RELEVANT"]
    extra = ["Confusion matrix, human grade (rows) against automated grade (columns):", "",
             "| Human \\ Judge | Definitional | Related | Not relevant |", "|---|---|---|---|"]
    extra += [f"| {x.replace('_', ' ').capitalize()} | " + " | ".join(str(cm[x][y]) for y in g) + " |" for x in g]
    TABLES.append(Table(
        "T15", "T15_relevance_label_human_check", "Human check of the automated relevance labels",
        ["View", "Passages", "Agreement", "Agreement, pool-weighted", "Cohen's kappa", "Gwet's AC1"], rows,
        notes=["One of the authors re-graded a blind stratified sample of 270 pooled passages (15 per "
               "cell of 3 retrieval methods x 2 automated-label groups x 3 rank bands) under the "
               "judge's instructions, without seeing the method, the rank or the automated grade. In "
               "all three disagreements the judge gave the higher grade. This is a single-annotator "
               "reliability check, not independent adjudication."],
        sources=["tables/data/relevance_label_human_check.json",
                 "evaluation_suite/reference_eval/locks/POOLED_QREL_HUMAN_VALIDATION_PLAN.md (procedure)"],
        paper="Evaluation protocol for Steps 1-3 (check of the relevance labels)",
        csv_header=["view", "passages", "agreement", "agreement_pool_weighted", "cohen_kappa", "gwet_ac1"],
        csv_rows=[[r[0], int(r[1])] + [float(x) for x in r[2:]] for r in rows], extra=extra))

    # rerun stability of the primary judge
    ss = {r["key"]: r for r in jl(OUT / "v3_selene_stored_ablation.jsonl") if r.get("labels")}
    v2 = {r["key"]: r for r in jl(OUT / "v2_faith.jsonl") if "error" not in r and r.get("verdicts")}
    same = tot = drafts = 0
    for k, r in ss.items():
        a = v2.get(k)
        if not a or len(a["verdicts"]) != len(r["labels"]):
            continue
        drafts += 1
        for x, y in zip([v["label"] for v in a["verdicts"]], r["labels"]):
            tot += 1
            same += (x == y)
    check("rerun claims", tot, 7610)
    check("rerun agreement", round(same / tot, 4), 0.9983)
    pad = {}
    with open(CONS / "PAPER_NUMBERS_SOURCE_OF_TRUTH.csv", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if "padding test" in row["metric"]:
                pad[row["metric"]] = float(row["value"])
    up = int(pad["minicheck padding test, claims flipping to supported"])
    down = int(pad["minicheck padding test, claims flipping to not-supported"])
    rows = [
        ["Primary and secondary judge on the same claims", f"{n0(agree['claims'])} claims",
         f"agreement {f4(agree['raw'])}, Gwet's AC1 {f4(agree['ac1'])}",
         f"both supported {n0(agree['both_supported'])}, both not {agree['both_not']}, only primary "
         f"{n0(agree['primary_only'])}, only secondary {agree['secondary_only']}"],
        ["Primary judge, repeated evaluation", f"{n0(tot)} claims, {drafts} drafts",
         f"{f4(same / tot)} of decisions reproduced",
         f"{len(ss) - drafts} drafts excluded: claim decomposition gave a different number of claims"],
        ["Padding test, secondary judge", f"{n0(int(pad['minicheck padding test, n paired claims']))} claims",
         f"{f4(pad['minicheck padding test, native support rate'])} -> "
         f"{f4(pad['minicheck padding test, padded support rate'])}",
         f"{up} claims became supported, {down} unsupported; exact sign test p {pfmt(sign_test(up, down))}"],
        ["Padding test, primary judge", f"{int(143)} drafts",
         f"{f4(pad['selene padding test, native support rate (row-mean)'])} -> "
         f"{f4(pad['selene padding test, padded support rate (row-mean)'])}", "mean over drafts"],
    ]
    TABLES.append(Table(
        "T16", "T16_grounding_judge_checks", "Checks on the grounding judges",
        ["Check", "Size", "Result", "Detail"], rows,
        notes=["Agreement compares claim-level decisions of the two judges on the identical claims of "
               "the Data Mining drafts (a claim counts as supported by the secondary judge at a support "
               "probability of at least 0.5). In the padding test, the real supporting evidence of each "
               "claim was kept and unrelated passages were added around it until the input held 123 "
               "passages."],
        sources=["evaluation_suite/reference_eval/output/v3_selene_stored_ablation.jsonl",
                 "evaluation_suite/reference_eval/output/v3_minicheck_ablation.jsonl",
                 "evaluation_suite/reference_eval/output/v2_faith.jsonl",
                 "evaluation_suite/paper_consolidation/PAPER_NUMBERS_SOURCE_OF_TRUTH.csv (padding test)"],
        paper="Results, Draft grounding and reference coverage",
        align=r"P{0.22\textwidth}P{0.14\textwidth}P{0.22\textwidth}P{0.34\textwidth}",
        csv_header=["check", "size", "result", "detail"], csv_rows=rows, wide=True))


# ================================================================== design (submitted version)
def t_design() -> None:
    TABLES.append(Table(
        "T17", "T17_evaluation_quantities", "The three evaluation quantities",
        ["Quantity", "Unit", "Labels"],
        [["Retrieval quality", "Passage", "DEFINITIONAL (2), RELATED (1), NOT_RELEVANT (0)"],
         ["Grounding", "Claim", "SUPPORTED, UNSUPPORTED, CONTRADICTED; secondary judge: support probability of at least 0.5"],
         ["Coverage", "Vital nugget", "SUPPORTED, PARTIAL, NOT_SUPPORTED; only SUPPORTED counts"]],
        notes=["Labels of the primary judge, Selene-1-Llama-3.3-70B. MiniCheck-Flan-T5-Large is a "
               "secondary judge for grounding. This table appeared in the submitted version and was "
               "folded into the text of the camera-ready version."],
        sources=["paper, submitted version"], paper="Submitted version only",
        align=r"P{0.16\textwidth}P{0.12\textwidth}P{0.62\textwidth}",
        csv_header=["quantity", "unit", "labels"]))
    TABLES.append(Table(
        "T18", "T18_controlled_experiments", "Controlled Data Mining experiments",
        ["Experiment", "Fixed", "Varied"],
        [["Drafter sensitivity", "AutoKLib evidence", "Qwen, Gemma, DeepSeek"],
         ["Retrieval comparison", "Qwen drafter", "AutoKLib, DOS RAG, Dense (plus DOS RAG with a matched budget)"]],
        notes=["Each experiment changes one component while holding the other fixed. Every configuration "
               "produces one output record for each of the 159 units, including abstentions. This table "
               "appeared in the submitted version and was folded into the text of the camera-ready "
               "version."],
        sources=["paper, submitted version"], paper="Submitted version only",
        align=r"P{0.22\textwidth}P{0.22\textwidth}P{0.46\textwidth}",
        csv_header=["experiment", "fixed", "varied"]))


# ================================================================== writers
def write_csv(t: Table) -> None:
    p = HERE / "csv" / f"{t.slug}.csv"
    p.parent.mkdir(exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(t.csv_header or t.header)
        w.writerows(t.csv_rows if t.csv_rows is not None else t.rows)


def md_table(header, rows) -> list[str]:
    esc = lambda s: str(s).replace("|", "\\|")
    out = ["| " + " | ".join(esc(h) for h in header) + " |",
           "|" + "|".join(["---"] + ["---:" if i else "---" for i in range(1, len(header))][1:]) + "|"]
    out[1] = "|---|" + "|".join("---" for _ in header[1:]) + "|"
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return out


INTRO = """# Tables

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
"""


def write_readme() -> None:
    lines = [INTRO, "## Index", "",
             "| Table | Content | In the paper | CSV |", "|---|---|---|---|"]
    for t in TABLES:
        lines.append(f"| [{t.tid}](#{t.tid.lower()}-{re.sub(r'[^a-z0-9 -]', '', t.title.lower()).replace(' ', '-')}) "
                     f"| {t.title} | {t.paper} | [{t.slug}.csv](csv/{t.slug}.csv) |")
    for t in TABLES:
        lines += ["", f"## {t.tid}. {t.title}", "", f"*In the paper:* {t.paper}.", ""]
        lines += md_table(t.header, t.rows)
        if t.extra:
            lines += [""] + t.extra
        lines.append("")
        for n in t.notes:
            lines += [n, ""]
        lines.append("*Source:* " + "; ".join(f"`{s}`" if not s.startswith("paper") else s for s in t.sources) + ".")
    (HERE / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def tex(s: str) -> str:
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
           "<": r"\textless{}", ">": r"\textgreater{}"}
    s = "".join(rep.get(c, c) for c in str(s).replace("->", "\x00"))
    s = re.sub(r"(?<![\w.])-(?=\d)", "$-$", s)
    s = s.replace(" - ", " $-$ ").replace("\\textless{} 1e", "\\textless{} $10^{").replace("\x00", "$\\rightarrow$")
    s = re.sub(r"\$10\^\{(-?\d+)", lambda m: f"$10^{{{m.group(1)}}}$", s)
    return s


def tex_source(s: str) -> str:
    """A repository path as a breakable URL, followed by any comment in parentheses."""
    if s.startswith("paper"):
        return tex(s)
    path, _, rest = s.partition(" ")
    return r"\url{" + path + "}" + (" " + tex(rest) if rest else "")


def write_tex() -> None:
    out = [r"\pdfinfoomitdate=1", r"\pdftrailerid{}", r"\documentclass[10pt]{article}",
           r"\usepackage[letterpaper,margin=0.75in]{geometry}",
           r"\usepackage[T1]{fontenc}", r"\usepackage{lmodern}", r"\usepackage{booktabs}",
           r"\usepackage{graphicx}", r"\usepackage{array}", r"\usepackage{adjustbox}",
           r"\usepackage{xurl}", r"\usepackage[hidelinks]{hyperref}", r"\urlstyle{same}",
           r"\usepackage{bookmark}", r"\usepackage{needspace}",
           r"\newcolumntype{P}[1]{>{\raggedright\arraybackslash}p{#1}}",
           r"\setlength{\parindent}{0pt}", r"\setlength{\parskip}{4pt}",
           r"\renewcommand{\arraystretch}{1.12}",
           r"\title{AutoKLib: results tables}", r"\date{}", r"\begin{document}", r"\maketitle",
           r"\vspace{-2em}",
           tex("All tables are generated by tables/build_tables.py from the files in this repository; "
               "README.md in the same folder states the conventions (unit of analysis, relevance "
               "labels, scoring order, secondary-judge configuration and token counts). Positive "
               "differences favour the first-named configuration."),
           r"\tableofcontents"]
    for t in TABLES:
        cols = t.align or ("l" + "r" * (len(t.header) - 1))
        body = [" & ".join(r"\textbf{" + tex(h) + "}" for h in t.header) + r" \\", r"\midrule"]
        body += [" & ".join(tex(c) for c in r) + r" \\" for r in t.rows]
        tabular = [rf"\begin{{tabular}}{{{cols}}}", r"\toprule"] + body + [r"\bottomrule", r"\end{tabular}"]
        tabular = [r"\begin{adjustbox}{max width=\textwidth}"] + tabular + [r"\end{adjustbox}"]
        out += ["", r"\needspace{12\baselineskip}",
                rf"\section*{{{t.tid}. {tex(t.title)}}}",
                rf"\addcontentsline{{toc}}{{section}}{{{t.tid}. {tex(t.title)}}}",
                r"{\small\textit{In the paper:} " + tex(t.paper) + ".}", "", r"\begin{center}", r"\footnotesize"]
        out += tabular + [r"\end{center}"]
        if t.extra:
            cm = [l for l in t.extra if l.startswith("| ") and "Human" not in l]
            out += [r"\begin{center}\footnotesize", r"\begin{tabular}{lrrr}", r"\toprule",
                    r"\textbf{Human $\backslash$ judge} & \textbf{Definitional} & \textbf{Related} & \textbf{Not relevant} \\",
                    r"\midrule"]
            out += [" & ".join(tex(c.strip()) for c in l.strip("| ").split(" | ")) + r" \\" for l in cm]
            out += [r"\bottomrule", r"\end{tabular}", r"\end{center}"]
        out += [r"{\footnotesize"] + [tex(n) + r"\par" for n in t.notes]
        out += [r"\textit{Source:} " + "; ".join(tex_source(s) for s in t.sources) + r".\par}"]
    out.append(r"\end{document}")
    (HERE / "tables.tex").write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> int:
    R = retrieval()
    S = draft_status()
    G, agree = grounding()
    V2 = coverage()
    C = crossed()
    t_retrieval(R)
    t_retrieval_pairs(R)
    t_draft_layer(G, S, V2)
    t_coverage_pairs(V2, "extrinsic", {"AutoKLib": "extrinsic_P-Q", "Dense": "extrinsic_B-Q",
                                       "DOS RAG": "extrinsic_DOS-Q"},
                     "T04", "T04_coverage_paired_retrieval_experiment",
                     "Paired coverage differences in the retrieval experiment",
                     "Text of Results, Draft grounding and reference coverage",
                     "Retrieval experiment, Qwen drafter. The matched-budget condition was not part of "
                     "this comparison family.")
    t_drafters(G, S, V2)
    t_coverage_pairs(V2, "intrinsic", DRAFTER_ARMS, "T05b", "T05b_coverage_paired_three_drafters",
                     "Paired coverage differences between the three drafters on Data Mining",
                     "Repository only",
                     "Drafter experiment, AutoKLib evidence. Since the reference was built from the Qwen "
                     "run, comparisons involving Qwen favour it by construction (T14); only Gemma - "
                     "DeepSeek is free of that, and its sign flips after length adjustment.")
    # keep T05b directly after T05
    t05b = TABLES.pop()
    TABLES.insert([t.tid for t in TABLES].index("T05") + 1, t05b)
    t_crossed(C)
    t_crossed_tests(C)
    t_abstention(S)
    t_review()
    t_ablation()
    t_seed_checks(V2)
    t_instruments(agree)
    t_design()
    for t in TABLES:
        write_csv(t)
    write_readme()
    write_tex()
    print(f"wrote {len(TABLES)} tables: csv/, README.md, tables.tex")
    m = R["pairs"][("AutoKLib", "DOS RAG, matched budget")]
    print("AutoKLib vs matched budget (camera-ready addition):")
    for k in METRICS:
        r = m[k]
        print(f"  {k:<8} n={r['n']}  {r['a']:.4f} vs {r['b']:.4f}  {r['d']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
