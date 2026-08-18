"""Figures for the documentation. Every visible string comes from :mod:`agent_evals.i18n`.

Visual rules (shared by every chapter):

* categorical hues in a fixed order (blue, orange, aqua), never cycled;
* pass/fail use the status palette and always carry a text label or marker,
  never color alone;
* thin marks, recessive grid and axes, one y-axis per chart.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from agent_evals.i18n import t  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
GOOD, WARNING, CRITICAL = "#0aac23", "#fbb315", "#dc3c3d"
INK, INK_2, GRID, NEUTRAL = "#191919", "#666666", "#e7e7e7", "#efefef"


def apply_style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 110,
            "savefig.dpi": 150,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": GRID,
            "axes.labelcolor": INK_2,
            "axes.titlecolor": INK,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "legend.frameon": False,
            "lines.linewidth": 2,
            "font.size": 10,
        }
    )


apply_style()


# --- harness -------------------------------------------------------------------


def plot_case_matrix(report):
    """Grid of cases x (label, judge, citation): who says what on each case."""
    results = report.results
    rows = [
        (t("harness.matrix.label"), [r.label for r in results]),
        (t("harness.matrix.judge"), [r.judge_score for r in results]),
        (t("harness.matrix.citation"), [int(r.citation_passed) for r in results]),
    ]
    fig, ax = plt.subplots(figsize=(10, 2.6))
    for y, (_, values) in enumerate(rows):
        for x, v in enumerate(values):
            color = GOOD if v else CRITICAL
            ax.add_patch(plt.Rectangle((x + 0.06, y + 0.06), 0.88, 0.88, color=color, lw=0))
            ax.text(
                x + 0.5,
                y + 0.5,
                "✓" if v else "✗",
                ha="center",
                va="center",
                color="white",
                fontsize=11,
                fontweight="bold",
            )
    ax.set_xlim(0, len(results))
    ax.set_ylim(len(rows), 0)
    ax.set_xticks([i + 0.5 for i in range(len(results))])
    ax.set_xticklabels(
        [f"{r.case_id}\n{t('harness.matrix.trap')}" if r.is_trap else r.case_id for r in results],
        fontsize=8,
    )
    ax.set_yticks([i + 0.5 for i in range(len(rows))])
    ax.set_yticklabels([name for name, _ in rows])
    ax.grid(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(t("harness.matrix.title"))
    ax.legend(
        handles=[
            Patch(color=GOOD, label=f"✓ {t('harness.matrix.grounded')}"),
            Patch(color=CRITICAL, label=f"✗ {t('harness.matrix.not_grounded')}"),
        ],
        loc="upper left",
        bbox_to_anchor=(0, -0.32),
        ncol=2,
    )
    fig.tight_layout()
    return fig


def plot_degradation_curve(points, threshold=0.85, n_positives=11):
    """``points`` is a list of ``(k_degraded, faithfulness_rate)``."""
    ks = [k for k, _ in points]
    rates = [r for _, r in points]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.axhspan(threshold, 1.05, color=GOOD, alpha=0.08, lw=0)
    ax.axhspan(0, threshold, color=CRITICAL, alpha=0.06, lw=0)
    ax.axhline(threshold, color=INK_2, lw=1, ls="--")
    ax.text(
        max(ks),
        threshold + 0.01,
        t("common.threshold", value=threshold),
        ha="right",
        va="bottom",
        color=INK_2,
        fontsize=9,
    )
    ax.plot(ks, rates, color=SERIES[0], marker="o", ms=7, zorder=3)
    for k, r in points:
        passed = r >= threshold
        ax.annotate(
            f"{r:.2f}",
            (k, r),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=8,
            color=INK,
        )
        ax.scatter(
            [k],
            [r],
            s=60,
            color=GOOD if passed else CRITICAL,
            zorder=4,
            marker="o" if passed else "X",
        )
    ax.text(
        0.98,
        0.97,
        t("harness.degradation.pass_zone"),
        transform=ax.transAxes,
        ha="right",
        va="top",
        color=GOOD,
        fontsize=9,
    )
    ax.text(
        0.98,
        0.04,
        t("harness.degradation.fail_zone"),
        transform=ax.transAxes,
        ha="right",
        color=CRITICAL,
        fontsize=9,
    )
    ax.set_ylim(0.4, 1.05)
    ax.set_xticks(ks)
    ax.set_xlabel(t("harness.degradation.x"))
    ax.set_ylabel(t("harness.degradation.y"))
    ax.set_title(t("harness.degradation.title"))
    fig.tight_layout()
    return fig


def plot_evaluator_coverage(counts):
    """``counts[failure_mode][evaluator] = n_flagged / n_total`` as a grouped bar chart.

    Failure modes: ``traps``, ``uncited``, ``degraded``. Evaluators: ``judge``, ``citation``.
    """
    modes = ["traps", "uncited", "degraded"]
    evaluators = [("judge", SERIES[0]), ("citation", SERIES[1])]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    width = 0.36
    for i, (ev, color) in enumerate(evaluators):
        xs = [m + (i - 0.5) * (width + 0.02) for m in range(len(modes))]
        vals = [counts[mode][ev][0] for mode in modes]
        bars = ax.bar(xs, vals, width=width, color=color, label=t(f"harness.matrix.{ev}"), zorder=3)
        for bar, mode in zip(bars, modes, strict=True):
            flagged, total = counts[mode][ev]
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.08,
                f"{flagged}/{total}",
                ha="center",
                fontsize=9,
                color=INK,
            )
    ax.set_xticks(range(len(modes)))
    ax.set_xticklabels([t(f"harness.coverage.{m}") for m in modes])
    ax.set_ylabel(t("harness.coverage.y"))
    ax.set_ylim(0, max(total for m in modes for _, total in counts[m].values()) + 2)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncol=2)
    ax.set_title(t("harness.coverage.title"))
    fig.tight_layout()
    return fig


def kpi_tiles(items: list[tuple[str, str]]) -> str:
    """Render ``(value, label)`` pairs as a row of stat tiles (HTML for Quarto pages)."""
    tiles = "".join(
        f'<div class="kpi"><div class="value">{value}</div><div class="label">{label}</div></div>'
        for value, label in items
    )
    return f'<div class="kpi-row">{tiles}</div>'


def report_tiles(report) -> str:
    """Stat tiles for the four aggregate metrics of a harness run."""
    s = report.summary()
    keys = ["faithfulness_rate", "citation_pass_rate", "trap_detection_rate", "case_pass_rate"]
    items = [(f"{s[k]:.2f}", t(f"harness.metric.{k}")) for k in keys]
    gate = t("common.pass") if report.exit_code == 0 else t("common.fail")
    items.append((f"exit {report.exit_code}", f"gate: {gate}"))
    return kpi_tiles(items)
