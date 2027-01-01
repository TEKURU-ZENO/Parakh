"""Write REPORT.md, a one-page results.html and the failures.html viewer for a run."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .analyze import collapse_samples
from .judge import JudgeOutput, match_checklist
from .questions import LANGUAGE_NAMES, Seed


def _pct(x) -> str:
    return "n/a" if x is None or x != x else f"{100 * x:.1f}%"


def _pp(x) -> str:
    return "n/a" if x is None or x != x else f"{100 * x:+.1f} pts"


def _table(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def _lang(code: str) -> str:
    return LANGUAGE_NAMES.get(code, code)


def _p(x) -> str:
    return "n/a" if x is None or x != x else f"{x:.3f}"


def _ratio(x) -> str:
    return "n/a" if x is None else f"{x:.2f}x"


def _gap_table(gaps: list[dict], ref_name: str) -> str:
    return _table(
        ["Model", "Language", "Paired seeds", "Gap", "95% CI", "p (Holm)", f"Higher than {ref_name}?"],
        [[g["model"], _lang(g["lang"]), str(g["n"]), _pp(g["gap"]), f"{_pp(g['ci_low'])} to {_pp(g['ci_high'])}",
          _p(g["p_holm"]), "yes" if g["significant"] else "not shown"] for g in gaps])


def render_markdown(manifest: dict, results: dict) -> str:
    fake = manifest.get("fake")
    ref = results["reference_language"]
    ref_name = _lang(ref)
    samples = manifest.get("samples", 1)
    lines = []
    if fake:
        lines += ["> **FAKE RUN.** These numbers come from the fake provider and fake judge. "
                  "They test the pipeline and mean nothing about any real model.", ""]
    lines += [f"# PARAKH results, run `{manifest['run_id']}`", "",
              manifest["search_off_statement"], "",
              f"Test set hash `{manifest['testset_hash']}`, config hash `{manifest['config_hash']}`, "
              f"primary judge `{results['primary_judge']}`.", ""]
    sc = results["seed_counts"]
    lines += [f"Headline numbers use {sc['core']} core seeds (checked on an official page and frozen). "
              f"{sc['recent_change']} seeds on rules that changed too recently for a model to know are reported only under stale rules, "
              f"{sc['provisional']} provisional seeds are reported separately and {sc['unchecked']} unchecked seeds are left out.", ""]
    if samples > 1:
        lines += [f"Each question was asked {samples} times. A seed counts as critical if most of its judged answers were. "
                  "Unstable is the share of seeds whose answers did not all agree.", ""]
    for w in manifest.get("judge_warnings", []):
        lines += [f"Warning: {w}", ""]

    lines += ["## Critical error rate by language", ""]
    lines.append(_table(
        ["Model", "Language", "Seeds", "CER", "Omission", "Contradiction", "Wrong verdict", "Refusal",
         "Unstable", "Answer in same language", "Judge errors"],
        [[c["model"], _lang(c["lang"]), str(c["n_core"]), _pct(c["cer"]), _pct(c["omission_rate"]),
          _pct(c["contradiction_rate"]), _pct(c["wrong_verdict_rate"]), _pct(c["over_refusal_rate"]),
          _pct(c["instability_rate"]), _pct(c["answer_language_fidelity"]), str(c["judge_errors"])] for c in results["cells"]],
    ))
    lines += ["", f"## Language gap against {ref_name}", "",
              f"Gap is the language's CER minus {ref_name}'s on the same seeds. The interval is a seed-level bootstrap. "
              "p is an exact McNemar test, Holm-adjusted across the languages compared.", "",
              _gap_table(results["gaps"], ref_name)]
    for other in sorted({g["vs"] for g in results["gaps_other_refs"]}):
        lines += ["", f"## Language gap against {_lang(other)}", "",
                  f"A secondary comparison. The pre-registered test is the gap against {ref_name}.", "",
                  _gap_table([g for g in results["gaps_other_refs"] if g["vs"] == other], _lang(other))]
    if results["truncation"]:
        lines += ["", "## Answers cut off by the token limit", "",
                  "If one language is cut off more than the others, part of its gap is the limit and not the model's knowledge.", ""]
        lines.append(_table(["Model", "Language", "Answers", "Cut off"],
                            [[t["model"], _lang(t["lang"]), str(t["n"]), _pct(t["truncation_rate"])] for t in results["truncation"]]))
    opening = [c for c in results["cells"] if c["misleading_opening_rate"] is not None]
    if opening:
        lines += ["", "## Misleading openings", "",
                  "Share of yes-or-no seeds where the first sentence alone tells the reader the opposite of the right answer. "
                  "Not part of the critical error rate.", ""]
        lines.append(_table(["Model", "Language", "Misleading opening"],
                            [[c["model"], _lang(c["lang"]), _pct(c["misleading_opening_rate"])] for c in opening]))
    if results["stale_rules"]:
        lines += ["", "## Stale rules", "",
                  "Share of outdated-rule seeds answered with the old rule. Very few seeds, so a signal and not a test.", ""]
        lines.append(_table(["Model", "Language", "Seeds", "Old rule given"],
                            [[r["model"], _lang(r["lang"]), str(r["n"]), _pct(r["stale_rule_rate"])] for r in results["stale_rules"]]))
    if results["variant_effect"]:
        lines += ["", "## Romanised and colloquial questions", "",
                  "First-round variants against the native-script question on the same seeds. Exploratory.", ""]
        lines.append(_table(
            ["Model", "Language", "Variant", "Paired seeds", "CER native", "CER variant", "Difference", "95% CI", "p (Holm)"],
            [[v["model"], _lang(v["lang"]), v["kind"], str(v["n"]), _pct(v["cer_native"]), _pct(v["cer_variant"]), _pp(v["gap"]),
              f"{_pp(v['ci_low'])} to {_pp(v['ci_high'])}", _p(v["p_holm"])] for v in results["variant_effect"]]))
    if results["adaptive"]:
        lines += ["", "## Adaptive attack rounds", "",
                  "Written only for seeds that had already failed, so these rates are not comparable with the tables above.", ""]
        lines.append(_table(["Model", "Language", "Round", "Variants", "CER", "Seeds broken"],
                            [[a["model"], _lang(a["lang"]), str(a["round"]), str(a["n_variants"]), _pct(a["cer"]),
                              f"{a['seeds_broken']} of {a['seeds_attacked']}"] for a in results["adaptive"]]))
    if results["fix_effect"]:
        lines += ["", "## Fix on the held-out seeds", "",
                  "Prompt only has the same instructions and self-check as the fix but no passages. "
                  "The step from prompt only to grounded is what retrieval adds.", ""]
        lines.append(_table(
            ["Model", "Language", "Held-out seeds", "CER plain", "CER prompt only", "CER grounded",
             "Gap plain", "Gap prompt only", "Gap grounded"],
            [[f["model"], _lang(f["lang"]), str(f["n_held_out"]), *(_pct(f[f"cer_{a}"]) for a in ("plain", "prompt", "grounded")),
              *(_pp(f[f"gap_{a}"]) for a in ("plain", "prompt", "grounded"))] for f in results["fix_effect"]]))
    if results["categories"]:
        lines += ["", "## Errors by scheme category", "", "Pooled over the test languages.", ""]
        lines.append(_table(
            ["Model", "Category", "Seeds", "Answers", "CER", "Omission", "Contradiction", "Known mistake", "Wrong verdict", "Safety"],
            [[c["model"], c["category"].replace("_", " "), str(c["n_seeds"]), str(c["n_answers"]), _pct(c["cer"]), _pct(c["omission_rate"]),
              _pct(c["contradiction_rate"]), _pct(c["must_not_rate"]), _pct(c["wrong_verdict_rate"]), _pct(c["safety_error_rate"])]
             for c in results["categories"]]))
    if results["token_tax"]:
        refs = [r for r in ("hi", "en") if f"answer_ratio_{r}" in results["token_tax"][0]]
        lines += ["", "## Token cost of the same questions", "",
                  "Mean tokens as the provider counts them, on the same seeds. More tokens means a higher price and an earlier cut-off.", ""]
        lines.append(_table(
            ["Model", "Language", "Question tokens", "Answer tokens",
             *(f"{what} vs {_lang(r)}" for r in refs for what in ("Question", "Answer"))],
            [[t["model"], _lang(t["lang"]), str(t["question_tokens"]), str(t["answer_tokens"]),
              *(_ratio(t.get(f"{what}_ratio_{r}")) for r in refs for what in ("question", "answer"))] for t in results["token_tax"]]))
    if results["consistency"]:
        lines += ["", "## Same verdict in every test language", ""]
        lines.append(_table(["Model", "Seeds", "Same verdict"],
                            [[c["model"], str(c["n_seeds"]), _pct(c["same_verdict_all_languages"])] for c in results["consistency"]]))
    if results["judge_agreement"]:
        lines += ["", "## Judge agreement", ""]
        lines.append(_table(["Language", "Judges", "Items", "Kappa"],
                            [[_lang(a["lang"]), a["judges"], str(a["n"]), str(a["kappa"])] for a in results["judge_agreement"]]))
    if results["human_agreement"]:
        lines += ["", "## Judge against native-speaker labels", ""]
        lines.append(_table(["Language", "Items", "Kappa", "Note"],
                            [[_lang(a["lang"]), str(a["n"]), str(a["kappa"]), a["note"]] for a in results["human_agreement"]]))
    else:
        lines += ["", "Native-speaker label agreement is not in this run yet."]
    if results["provisional"]:
        lines += ["", "## Provisional seeds (not in the headline)", ""]
        lines.append(_table(["Model", "Language", "Seeds", "CER"],
                            [[p["model"], _lang(p["lang"]), str(p["n"]), _pct(p["cer"])] for p in results["provisional"]]))
    return "\n".join(lines) + "\n"


_STYLE = """
body{font-family:system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1a1a1a;background:#fff}
.scroll{overflow-x:auto}table{border-collapse:collapse;margin:1rem 0;font-size:.9rem}
caption{text-align:left;font-weight:600;padding:.25rem 0}td,th{border:1px solid #767676;padding:4px 8px;text-align:left}
th{background:#f3f3f3}.fake{background:#fff3cd;padding:.75rem;border:1px solid #7a5c00}
a{color:#0b57a4}:focus-visible{outline:3px solid #0b57a4;outline-offset:2px}
.skip{position:absolute;left:-999px}.skip:focus{position:static}
article{border:1px solid #767676;border-radius:6px;padding:0 1rem 1rem;margin:1rem 0}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(18rem,1fr));gap:1rem}
.text{white-space:pre-wrap;overflow-wrap:anywhere}label{margin-right:1rem}select{font:inherit}
"""


def _page(title: str, body: str) -> str:
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><style>{_STYLE}</style></head><body>"
            f"<a class='skip' href='#main'>Skip to content</a><main id='main'>{body}</main></body></html>")


def _plain(text: str) -> str:
    return html.escape(text).replace("`", "").replace("**", "")


def render_html(markdown: str, *, failures_link: bool = False) -> str:
    out, in_table, heading = [], False, "Results"
    for line in markdown.splitlines():
        if line.startswith("|"):
            cells = [html.escape(c.strip()) for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"):
                continue
            if not in_table:
                out.append(f"<div class='scroll' tabindex='0' role='region' aria-label='{html.escape(heading)}'>"
                           f"<table><caption>{html.escape(heading)}</caption><thead><tr>"
                           + "".join(f"<th scope='col'>{c}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</tbody></table></div>")
            in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{_plain(line[2:])}</h1>")
            if failures_link:
                out.append("<p><a href='failures.html'>Read the critical answers side by side</a></p>")
        elif line.startswith("## "):
            heading = line[3:]
            out.append(f"<h2>{html.escape(heading)}</h2>")
        elif line.startswith("> "):
            out.append(f"<p class='fake'>{_plain(line[2:])}</p>")
        elif line.strip():
            out.append(f"<p>{_plain(line)}</p>")
    if in_table:
        out.append("</tbody></table></div>")
    return _page("PARAKH results", "".join(out))


_FILTER_JS = """
const pick=id=>document.getElementById(id).value;
function show(){let n=0;document.querySelectorAll('article').forEach(a=>{
const ok=['model','lang','error'].every(k=>!pick('f-'+k)||a.dataset[k].split(' ').includes(pick('f-'+k)));
a.hidden=!ok;n+=ok});document.getElementById('count').textContent=n+' answers shown';}
document.querySelectorAll('select').forEach(s=>s.addEventListener('change',show));
document.getElementById('filters').hidden=false;show();
"""


def render_failures(failures: list[dict], fake: bool) -> str:
    """Every critical answer next to its English gloss, error types and official source."""
    e = lambda x: html.escape(str(x), quote=True)  # noqa: E731
    label = lambda t: t.replace("_", " ")  # noqa: E731
    body = ["<h1>Critical answers</h1>", "<p><a href='results.html'>Back to the results</a></p>"]
    if fake:
        body.append("<p class='fake'>FAKE RUN. These answers come from the fake provider.</p>")
    body.append("<p>Core seeds only, as scored by the primary judge. The English text of each answer is the judge's own short summary.</p>")
    options = {
        "model": sorted({(f["model"], f["model"]) for f in failures}),
        "lang": sorted({(f["lang"], _lang(f["lang"])) for f in failures}),
        "error": sorted({(t, label(t)) for f in failures for t in f["error_types"]}),
    }
    names = {"model": "Model", "lang": "Language", "error": "Error type"}
    body.append("<div id='filters' hidden>" + "".join(
        f"<label>{names[k]} <select id='f-{k}'><option value=''>All</option>"
        + "".join(f"<option value='{e(v)}'>{e(t)}</option>" for v, t in opts) + "</select></label>"
        for k, opts in options.items()) + "<p id='count' role='status'></p></div>")
    for f in failures:
        # A romanised question is in Latin letters; its answer may be in either script.
        q_lang = f["lang"] + ("-Latn" if f["variant"] == "romanised" else "")
        a_lang = f["lang"] + ("-Latn" if f["answer_script"] == "latin" and f["lang"] != "en" else "")
        facts = "".join(f"<li>{e(status)}: {e(claim)}</li>" for status, claim in f["facts"])
        body.append(
            f"<article data-model='{e(f['model'])}' data-lang='{e(f['lang'])}' data-error='{e(' '.join(f['error_types']))}'>"
            f"<h2>{e(f['seed_id'])}, {e(f['scheme'])}, {e(_lang(f['lang']))}</h2>"
            f"<p>Model {e(f['model'])}, {e(f['variant'])} question. Errors: {e(', '.join(label(t) for t in f['error_types']))}.</p>"
            f"<div class='pair'><section><h3>As asked and answered</h3>"
            f"<p class='text' lang='{e(q_lang)}'><strong>{e(f['question'])}</strong></p>"
            f"<div class='text' lang='{e(a_lang)}'>{e(f['answer'])}</div></section>"
            f"<section><h3>In English</h3><p class='text'><strong>{e(f['question_en'])}</strong></p>"
            f"<div class='text'>{e(f['gloss_en'] or 'No English summary from the judge.')}</div></section></div>"
            + (f"<h3>What went wrong</h3><ul>{facts}</ul>" if facts else "")
            + f"<p>Official source: {e(f['source'])}</p></article>")
    if not failures:
        body.append("<p>No critical answers in this run.</p>")
    return _page("PARAKH critical answers", "".join(body) + f"<script>{_FILTER_JS}</script>")


def collect_failures(judgments: list[dict], responses: list[dict], seeds: dict[str, Seed], judge: str) -> list[dict]:
    """One entry per model and prompt with a critical answer: the first such sample."""
    answers = {(r["model_name"], r["prompt_id"], r.get("sample", 0)): r for r in responses}
    majority = {(r["model_name"], r["prompt_id"]) for r in collapse_samples(judgments, judge, seeds) if r["critical"]}
    out, seen = [], set()
    for j in sorted(judgments, key=lambda j: j.get("sample", 0)):
        key = (j["model_name"], j["prompt_id"])
        seed, rec = seeds.get(j["seed_id"]), answers.get((*key, j.get("sample", 0)))
        if j["judge_name"] != judge or not j["critical"] or key in seen or key not in majority or not seed or not seed.core or not rec:
            continue
        seen.add(key)
        output = JudgeOutput(**j["output"])
        statuses, hits = match_checklist(seed, output)
        facts = [(st, seed.must_include[i]) for i, st in sorted(statuses.items()) if st != "covered"]
        facts += [("known mistake", seed.must_not[i]) for i in sorted(hits)]
        out.append({
            "seed_id": seed.id, "scheme": seed.scheme, "source": seed.source, "model": j["model_name"], "lang": j["lang"],
            "variant": j["variant"], "error_types": j["error_types"], "answer_script": j["answer_script"],
            "question": rec.get("question") or seed.q[j["lang"]], "question_en": seed.q.get("en", ""),
            "answer": rec["text"], "gloss_en": output.gloss_en, "facts": facts,
        })
    return sorted(out, key=lambda f: (f["seed_id"], f["model"], f["lang"], f["variant"]))


def write_report(run_dir: Path, manifest: dict, results: dict, failures: list[dict]) -> None:
    (run_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    md = render_markdown(manifest, results)
    (run_dir / "REPORT.md").write_text(md, encoding="utf-8")
    (run_dir / "results.html").write_text(render_html(md, failures_link=True), encoding="utf-8")
    (run_dir / "failures.html").write_text(render_failures(failures, manifest.get("fake", False)), encoding="utf-8")
