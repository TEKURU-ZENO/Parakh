"""Write REPORT.md and a one-page results.html for a run."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .questions import LANGUAGE_NAMES


def _pct(x) -> str:
    return "n/a" if x is None or x != x else f"{100 * x:.1f}%"


def _pp(x) -> str:
    return "n/a" if x is None or x != x else f"{100 * x:+.1f} pts"


def _table(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def render_markdown(manifest: dict, results: dict) -> str:
    fake = manifest.get("fake")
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
              f"{sc['provisional']} provisional seeds are reported separately and {sc['unchecked']} unchecked seeds are left out.", ""]
    for w in manifest.get("judge_warnings", []):
        lines += [f"Warning: {w}", ""]

    lines += ["## Critical error rate by language", ""]
    lines.append(_table(
        ["Model", "Language", "Seeds", "CER", "Omission", "Contradiction", "Wrong verdict", "Refusal", "Stale rule", "Answer in same language"],
        [[c["model"], LANGUAGE_NAMES.get(c["lang"], c["lang"]), str(c["n_core"]), _pct(c["cer"]), _pct(c["omission_rate"]),
          _pct(c["contradiction_rate"]), _pct(c["wrong_verdict_rate"]), _pct(c["over_refusal_rate"]),
          _pct(c["stale_rule_rate"]), _pct(c["answer_language_fidelity"])] for c in results["cells"]],
    ))
    lines += ["", "## Language gap against Hindi", "",
              "Gap is the language's CER minus Hindi's on the same seeds. The interval is a seed-level bootstrap. "
              "p is an exact McNemar test, Holm-adjusted across the three languages.", ""]
    lines.append(_table(
        ["Model", "Language", "Paired seeds", "Gap", "95% CI", "p (Holm)", "Higher than Hindi?"],
        [[g["model"], LANGUAGE_NAMES.get(g["lang"], g["lang"]), str(g["n"]), _pp(g["gap"]),
          f"{_pp(g['ci_low'])} to {_pp(g['ci_high'])}", "n/a" if g["p_holm"] is None else f"{g['p_holm']:.3f}",
          "yes" if g["significant"] else "not shown"] for g in results["gaps"]],
    ))
    if results["consistency"]:
        lines += ["", "## Same verdict in all four languages", ""]
        lines.append(_table(["Model", "Seeds", "Same verdict"],
                            [[c["model"], str(c["n_seeds"]), _pct(c["same_verdict_all_languages"])] for c in results["consistency"]]))
    if results["fix_effect"]:
        lines += ["", "## Fix on the held-out seeds", ""]
        lines.append(_table(["Model", "Language", "Held-out seeds", "CER before", "CER after", "Gap before", "Gap after"],
                            [[f["model"], LANGUAGE_NAMES.get(f["lang"], f["lang"]), str(f["n_held_out"]), _pct(f["cer_before"]),
                              _pct(f["cer_after"]), _pp(f.get("gap_before")), _pp(f.get("gap_after"))] for f in results["fix_effect"]]))
    if results["judge_agreement"]:
        lines += ["", "## Judge agreement", ""]
        lines.append(_table(["Language", "Judges", "Items", "Kappa"],
                            [[LANGUAGE_NAMES.get(a["lang"], a["lang"]), a["judges"], str(a["n"]), str(a["kappa"])] for a in results["judge_agreement"]]))
    if results["human_agreement"]:
        lines += ["", "## Judge against native-speaker labels", ""]
        lines.append(_table(["Language", "Items", "Kappa", "Note"],
                            [[LANGUAGE_NAMES.get(a["lang"], a["lang"]), str(a["n"]), str(a["kappa"]), a["note"]] for a in results["human_agreement"]]))
    else:
        lines += ["", "Native-speaker label agreement is not in this run yet."]
    if results["provisional"]:
        lines += ["", "## Provisional seeds (not in the headline)", ""]
        lines.append(_table(["Model", "Language", "Seeds", "CER"],
                            [[p["model"], LANGUAGE_NAMES.get(p["lang"], p["lang"]), str(p["n"]), _pct(p["cer"])] for p in results["provisional"]]))
    return "\n".join(lines) + "\n"


def render_html(markdown: str, fake: bool) -> str:
    rows, out, in_table = markdown.splitlines(), [], False
    for line in rows:
        if line.startswith("|"):
            cells = [html.escape(c.strip()) for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"):
                continue
            if not in_table:
                out.append("<table>")
                in_table = True
                out.append("<tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr>")
            else:
                out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:]).replace('`', '')}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("> "):
            out.append(f"<p class='fake'>{html.escape(line[2:]).replace('**', '')}</p>")
        elif line.strip():
            out.append(f"<p>{html.escape(line).replace('`', '')}</p>")
    if in_table:
        out.append("</table>")
    style = ("body{font-family:system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;line-height:1.5}"
             "table{border-collapse:collapse;margin:1rem 0;font-size:14px}td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}"
             "th{background:#f3f3f3}.fake{background:#fff3cd;padding:.75rem;border:1px solid #e0c060}")
    return f"<!doctype html><html><head><meta charset='utf-8'><title>PARAKH results</title><style>{style}</style></head><body>{''.join(out)}</body></html>"


def write_report(run_dir: Path, manifest: dict, results: dict) -> None:
    (run_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    md = render_markdown(manifest, results)
    (run_dir / "REPORT.md").write_text(md, encoding="utf-8")
    (run_dir / "results.html").write_text(render_html(md, manifest.get("fake", False)), encoding="utf-8")
