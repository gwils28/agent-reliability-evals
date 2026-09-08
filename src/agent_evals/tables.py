"""Markdown tables for the documentation, with headers and values from :mod:`i18n`."""

from __future__ import annotations

from agent_evals.i18n import t


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(_cell(str(c)) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def golden_overview(cases) -> str:
    headers = [
        t(f"golden.col.{k}")
        for k in ("id", "question", "category", "label", "passages", "degraded")
    ]
    rows = [
        [
            f"`{c.id}`",
            c.question,
            t(f"golden.cat.{c.category}"),
            str(c.label_grounded),
            str(len(c.context)),
            t("common.yes") if c.degraded_answer else t("common.no"),
        ]
        for c in cases
    ]
    return markdown_table(headers, rows)


def degraded_pairs(cases) -> str:
    headers = [t("golden.col.id"), t("golden.col.answer"), t("golden.col.degraded_answer")]
    rows = [[f"`{c.id}`", c.answer, c.degraded_answer] for c in cases if c.degraded_answer]
    return markdown_table(headers, rows)


def case_card(case) -> str:
    """One case as a Markdown block: question, context passages, answer."""
    passages = "\n".join(f"> **[{p.id}]** {p.text}" for p in case.context)
    return (
        f"**{t('golden.col.question')}.** {case.question}\n\n{passages}\n\n"
        f"**{t('golden.col.answer')}.** {case.answer}\n"
    )


def glossary(path, lang: str) -> str:
    """Render ``GLOSSARY.md`` (columns EN | FR | def EN | def FR) for one language."""
    from pathlib import Path

    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or cells[0] in ("EN", "") or set(cells[0]) <= {"-"}:
            continue
        en, fr, def_en, def_fr = cells
        rows.append(
            [f"**{fr}**", f"*{en}*", def_fr] if lang == "fr" else [f"**{en}**", f"*{fr}*", def_en]
        )
    rows.sort(key=lambda r: r[0].lower())
    headers = (
        ["Terme", "English", "Définition"] if lang == "fr" else ["Term", "Français", "Definition"]
    )
    return markdown_table(headers, rows)
