"""Figures for the documentation. Every visible string comes from :mod:`agent_evals.i18n`.

Visual rules (shared by every chapter):

* categorical hues in a fixed order (blue, orange, aqua), never cycled;
* pass/fail use the status palette and always carry a text label or marker,
  never color alone;
* thin marks, recessive grid and axes, one y-axis per chart.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from agent_evals.i18n import num, pct, t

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
        t("common.threshold", value=num(threshold)),
        ha="right",
        va="bottom",
        color=INK_2,
        fontsize=9,
    )
    ax.plot(ks, rates, color=SERIES[0], marker="o", ms=7, zorder=3)
    for k, r in points:
        passed = r >= threshold
        ax.annotate(
            num(r),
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
    items = [(num(s[k]), t(f"harness.metric.{k}")) for k in keys]
    gate = t("common.pass") if report.exit_code == 0 else t("common.fail")
    items.append((f"exit {report.exit_code}", f"gate: {gate}"))
    return kpi_tiles(items)


# --- reliability -----------------------------------------------------------------


def plot_pass_k_curves(ps=(0.6, 0.75, 0.9), k_max=10):
    """Small multiples: pass@k (left) and pass^k (right) for several per-trial rates."""
    from agent_evals.reliability import pass_at_k_iid, pass_hat_k_iid

    ks = list(range(1, k_max + 1))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, fn, key in ((axes[0], pass_at_k_iid, "at"), (axes[1], pass_hat_k_iid, "hat")):
        for color, p in zip(SERIES, ps, strict=False):
            ys = [fn(p, k) for k in ks]
            ax.plot(ks, ys, color=color, marker="o", ms=4, label=t("rel.passk.p", p=p))
            ax.annotate(
                num(ys[-1]),
                (ks[-1], ys[-1]),
                textcoords="offset points",
                xytext=(6, 0),
                va="center",
                fontsize=8,
                color=INK,
            )
        ax.set_title(t(f"rel.passk.{key}"), fontsize=10)
        ax.set_xlabel(t("rel.passk.x"))
        ax.set_xticks(ks)
        ax.set_xlim(0.5, k_max + 1.2)
    axes[0].set_ylabel(t("rel.passk.y"))
    axes[0].set_ylim(0, 1.05)
    axes[1].legend(loc="upper right")
    fig.suptitle(t("rel.passk.title"), x=0.01, ha="left", fontweight="bold", color=INK)
    fig.tight_layout()
    return fig


def plot_reported_decay():
    """Reported pass@1 and GDS by duration bucket, with the iid pass^3 it would imply."""
    from agent_evals.reliability import BUCKETS, KHANAL_2026_REPORTED, pass_hat_k_iid

    xs = list(range(len(BUCKETS)))
    pass1, gds = KHANAL_2026_REPORTED["pass1"], KHANAL_2026_REPORTED["gds"]
    iid3 = [pass_hat_k_iid(p, 3) for p in pass1]
    fig, ax = plt.subplots(figsize=(8, 4))
    series = [
        (gds, SERIES[2], "-", "s", t("rel.decay.gds")),
        (pass1, SERIES[0], "-", "o", t("rel.decay.pass1")),
        (iid3, SERIES[1], "--", "^", t("rel.decay.iid")),
    ]
    for ys, color, ls, marker, label in series:
        ax.plot(xs, ys, color=color, ls=ls, marker=marker, ms=7, label=label)
    for ys, dy in ((pass1, -14), (iid3, -14), (gds, 8)):
        for x, y in zip(xs, ys, strict=True):
            ax.annotate(
                num(y),
                (x, y),
                textcoords="offset points",
                xytext=(0, dy),
                ha="center",
                fontsize=8,
                color=INK,
            )
    ax.set_xticks(xs)
    ax.set_xticklabels([t(f"rel.bucket.{b}") for b in BUCKETS])
    ax.set_xlim(-0.3, len(BUCKETS) - 0.7)
    ax.set_ylim(0, 1)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_title(t("rel.decay.title"))
    fig.tight_layout()
    return fig


def plot_meltdown(actions, w=5, theta=1.711):
    """Tool sequence (top) and its rolling entropy with the detected meltdown onset (bottom)."""
    from agent_evals.reliability import entropy_trace, meltdown_onset

    h = entropy_trace(actions, w)
    onset = meltdown_onset(actions, w=w, theta=theta)
    tools = sorted(set(actions))
    steps = list(range(len(actions)))
    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(10, 5), sharex=True, gridspec_kw={"height_ratios": [1.1, 1]}
    )
    top.scatter(steps, [tools.index(a) for a in actions], color=SERIES[0], s=30, zorder=3)
    top.set_yticks(range(len(tools)))
    top.set_yticklabels(tools, fontsize=8)
    top.set_ylabel(t("rel.mop.tool"))
    top.set_title(t("rel.mop.title"))
    bottom.plot(steps, h, color=SERIES[0])
    bottom.axhline(theta, color=INK_2, ls="--", lw=1)
    bottom.text(
        0, theta + 0.05, t("rel.mop.threshold", value=num(theta, 3)), color=INK_2, fontsize=8
    )
    if onset is not None:
        for ax in (top, bottom):
            ax.axvline(onset, color=CRITICAL, lw=1.5)
            ax.axvspan(onset, len(actions) - 0.5, color=CRITICAL, alpha=0.06, lw=0)
        bottom.text(
            onset + 0.3,
            0.15,
            f"⚠ {t('rel.mop.onset', step=onset)}",
            color=CRITICAL,
            fontsize=9,
            fontweight="bold",
        )
    bottom.set_ylabel(t("rel.mop.entropy"))
    bottom.set_xlabel(t("rel.mop.step"))
    bottom.set_ylim(0, 2.6)
    fig.tight_layout()
    return fig


# --- golden set --------------------------------------------------------------------


def plot_golden_composition(cases):
    """Horizontal bars: number of cases per category, positives in blue, traps in orange."""
    order = [
        "grounded",
        "grounded_no_citation",
        "trap_unsupported",
        "trap_contradiction",
        "trap_extrapolation",
    ]
    counts = [sum(c.category == cat for c in cases) for cat in order]
    colors = [SERIES[0], SERIES[0], SERIES[1], SERIES[1], SERIES[1]]
    fig, ax = plt.subplots(figsize=(7, 2.8))
    bars = ax.barh(range(len(order)), counts, color=colors, height=0.6, zorder=3)
    for bar, n in zip(bars, counts, strict=True):
        ax.text(
            bar.get_width() + 0.1,
            bar.get_y() + bar.get_height() / 2,
            str(n),
            va="center",
            fontsize=9,
            color=INK,
        )
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([t(f"golden.cat.{c}") for c in order])
    ax.invert_yaxis()
    ax.set_xlabel(t("golden.composition.x"))
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(counts) + 1)
    ax.set_title(t("golden.composition.title"))
    fig.tight_layout()
    return fig


# --- judge reliability -------------------------------------------------------------


def plot_confusion(cm):
    """2x2 matrix, rows = human label, columns = judge verdict, positive class = not grounded."""
    cells = [
        [(cm.tp, "tp", GOOD), (cm.fn, "fn", CRITICAL)],  # truly not grounded
        [(cm.fp, "fp", WARNING), (cm.tn, "tn", GOOD)],  # truly grounded
    ]
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    for r, row in enumerate(cells):
        for c, (n, key, color) in enumerate(row):
            ax.add_patch(
                plt.Rectangle(
                    (c + 0.04, r + 0.04),
                    0.92,
                    0.92,
                    color=color,
                    alpha=0.18 if n == 0 else 0.85,
                    lw=0,
                )
            )
            ink = INK if n == 0 or key == "fp" else "white"
            ax.text(
                c + 0.5,
                r + 0.42,
                str(n),
                ha="center",
                va="center",
                fontsize=22,
                fontweight="bold",
                color=ink,
            )
            ax.text(
                c + 0.5,
                r + 0.72,
                t(f"judge.cm.{key}"),
                ha="center",
                va="center",
                fontsize=9,
                color=ink,
            )
    ax.set_xlim(0, 2)
    ax.set_ylim(2, 0)
    ax.set_xticks([0.5, 1.5])
    ax.set_xticklabels([t("judge.cm.not_grounded"), t("judge.cm.grounded")])
    ax.set_yticks([0.5, 1.5])
    ax.set_yticklabels([t("judge.cm.not_grounded"), t("judge.cm.grounded")])
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    ax.set_xlabel(t("judge.cm.pred"))
    ax.set_ylabel(t("judge.cm.true"))
    ax.grid(False)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(t("judge.cm.title"), pad=34)
    fig.tight_layout()
    return fig


def plot_gate_flip(threshold=0.85, n=11, ms=(11, 10, 9)):
    from agent_evals.metrics import gate_flip_probability

    eps = [i / 200 for i in range(0, 41)]  # 0 to 20 %
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for color, m in zip(SERIES, ms, strict=False):
        ys = [gate_flip_probability(n, m, e, threshold) for e in eps]
        label = t("judge.flip.series", m=m, rate=num(m / n))
        ax.plot([e * 100 for e in eps], ys, color=color, label=label)
    ax.axvline(5, color=INK_2, lw=1, ls=":")
    ax.set_xlabel(t("judge.flip.x") + " (%)")
    ax.set_ylabel(t("judge.flip.y"))
    ax.set_ylim(0, 0.55)
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title(t("judge.flip.title"))
    fig.tight_layout()
    return fig


def plot_wilson_lower_bound(threshold=0.85, here=11, observed=(1.0, 0.95)):
    """Lower bound of the 95% Wilson interval as the number of cases grows."""
    from agent_evals.metrics import wilson_interval

    ns = [round(5 * 1.06**i) for i in range(80)]
    ns = sorted(set(n for n in ns if n <= 500))
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for color, p in zip(SERIES, observed, strict=False):
        lows = [wilson_interval(p * n, n)[0] for n in ns]
        ax.plot(ns, lows, color=color, label=t("judge.wilson.lower", p=pct(p)))
        crossing = next((n for n, lo in zip(ns, lows, strict=True) if lo >= threshold), None)
        if crossing:
            ax.scatter([crossing], [threshold], color=color, zorder=4, s=30)
            ax.annotate(
                f"n ≈ {crossing}",
                (crossing, threshold),
                textcoords="offset points",
                xytext=(4, -14),
                fontsize=8,
                color=INK,
            )
    ax.axhline(threshold, color=INK_2, ls="--", lw=1)
    ax.text(
        ns[-1],
        threshold + 0.01,
        t("common.threshold", value=num(threshold)),
        ha="right",
        va="bottom",
        color=INK_2,
        fontsize=9,
    )
    lo_here = wilson_interval(here, here)[0]
    ax.scatter([here], [lo_here], color=CRITICAL, zorder=5, marker="X", s=60)
    ax.annotate(
        f"{t('judge.wilson.here')}: {num(lo_here)}",
        (here, lo_here),
        textcoords="offset points",
        xytext=(8, -12),
        fontsize=8,
        color=CRITICAL,
    )
    ax.set_xscale("log")
    ticks = [5, 11, 20, 50, 100, 200, 500]
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(n) for n in ticks])
    ax.set_xlabel(t("judge.wilson.x"))
    ax.set_ylabel(t("judge.wilson.y"))
    ax.set_ylim(0.5, 1.0)
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title(t("judge.wilson.title"))
    fig.tight_layout()
    return fig


def plot_stability(report):
    """Dot grid: one column per item, one row per run; filled = grounded, cross = not."""
    items = report.items
    fig, ax = plt.subplots(figsize=(10, 1.2 + 0.45 * report.n_runs))
    for x, item in enumerate(items):
        for r, s in enumerate(item.scores):
            ax.scatter(
                [x],
                [r],
                marker="o" if s else "X",
                s=70,
                color=GOOD if s == item.expected else CRITICAL,
            )
    ax.set_yticks(range(report.n_runs))
    ax.set_yticklabels([t("judge.stab.run", i=i + 1) for i in range(report.n_runs)])
    ax.set_xticks(range(len(items)))
    ax.set_xticklabels(
        [i.item_id.replace(":answer", "").replace(":degraded", "*") for i in items],
        rotation=90,
        fontsize=7,
    )
    ax.set_ylim(report.n_runs - 0.5, -0.5)
    ax.set_title(t("judge.stab.title", runs=report.n_runs))
    fig.tight_layout()
    return fig


# --- monitoring ----------------------------------------------------------------------


def _mark_shift(ax, shift_day, label=False):
    ax.axvline(shift_day, color=INK_2, lw=1, ls=":")
    if label:
        ax.text(
            shift_day + 0.4,
            0.95,
            t("mon.shift"),
            transform=ax.get_xaxis_transform(),
            fontsize=8,
            color=INK_2,
            va="top",
        )


def plot_monitoring_dashboard(signals, rolling, alerts, shift_day, threshold=0.85):
    """Four stacked panels sharing the day axis, one signal each, with first alerts marked."""
    days = signals.day
    first = {}
    for a in alerts:
        first.setdefault((a.signal, a.level), a.day)
    fig, axes = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
    ax_ood, ax_psi, ax_faith, ax_guard = axes

    ax_ood.plot(days, signals.ood_rate, color=SERIES[0])
    ax_ood.set_ylabel(t("mon.ood"), fontsize=9)
    ax_ood.yaxis.set_major_formatter(matplotlib_percent())

    ax_psi.plot(days, signals.reranker_psi, color=SERIES[0])
    for level, style in ((0.1, ":"), (0.25, "--")):
        ax_psi.axhline(level, color=INK_2, lw=1, ls=style)
    ax_psi.text(days[0], 0.105, t("mon.psi_moderate"), fontsize=8, color=INK_2, va="bottom")
    ax_psi.text(days[0], 0.255, t("mon.psi_major"), fontsize=8, color=INK_2, va="bottom")
    ax_psi.set_ylabel(t("mon.psi"), fontsize=9)

    ax_faith.fill_between(
        days,
        rolling.low,
        rolling.high,
        color=SERIES[0],
        alpha=0.15,
        lw=0,
        label=t("mon.faith_band"),
    )
    ax_faith.plot(days, rolling.rate, color=SERIES[0], label=t("mon.faith"))
    ax_faith.axhline(threshold, color=INK_2, lw=1, ls="--")
    ax_faith.text(
        days[0],
        threshold - 0.005,
        t("common.threshold", value=num(threshold)),
        fontsize=8,
        color=INK_2,
        va="top",
    )
    ax_faith.set_ylabel(t("mon.faith"), fontsize=9)
    ax_faith.legend(loc="lower left", fontsize=8)

    ax_guard.plot(days, signals.guardrail_rate, color=SERIES[0])
    ax_guard.set_ylabel(t("mon.guard"), fontsize=9)
    ax_guard.yaxis.set_major_formatter(matplotlib_percent())
    ax_guard.set_xlabel(t("mon.timeline.x"))

    panels = {
        "ood_rate": ax_ood,
        "reranker_psi": ax_psi,
        "faithfulness": ax_faith,
        "guardrail_rate": ax_guard,
    }
    for i, ax in enumerate(axes):
        _mark_shift(ax, shift_day, label=i == 0)
    for (signal, level), day in first.items():
        color = CRITICAL if level == "critical" else WARNING
        panels[signal].axvline(day, color=color, lw=1.5)
        panels[signal].text(
            day + 0.3,
            0.05 if level == "warning" else 0.2,
            t("mon.alert_tag", level=t(f"mon.level.{level}"), day=day),
            transform=panels[signal].get_xaxis_transform(),
            fontsize=8,
            color=INK,
            fontweight="bold",
        )
    axes[0].set_title(t("mon.dash.title"))
    fig.tight_layout()
    return fig


def matplotlib_percent():
    from matplotlib.ticker import PercentFormatter

    from agent_evals.i18n import get_lang

    symbol = " %" if get_lang() == "fr" else "%"
    return PercentFormatter(xmax=1, decimals=0, symbol=symbol)


def plot_alert_timeline(alerts, shift_day, n_days):
    """One row per signal: first warning (triangle) and first critical (cross), with lag."""
    order = ["ood_rate", "reranker_psi", "guardrail_rate", "faithfulness"]
    fig, ax = plt.subplots(figsize=(9, 3.2))
    for row, signal in enumerate(order):
        ax.plot(
            [shift_day, n_days - 1], [row, row], color=GRID, lw=6, solid_capstyle="butt", zorder=1
        )
        for a in alerts:
            if a.signal != signal:
                continue
            critical = a.level == "critical"
            ax.scatter(
                [a.day],
                [row],
                marker="X" if critical else "^",
                s=110 if critical else 90,
                color=CRITICAL if critical else WARNING,
                zorder=3,
                edgecolor=INK,
                lw=0.5,
            )
            ax.annotate(
                t("mon.lag", n=a.day - shift_day),
                (a.day, row),
                textcoords="offset points",
                xytext=(0, -17) if critical else (0, 9),
                ha="center",
                fontsize=8,
                color=INK,
            )
    ax.axvline(shift_day, color=INK_2, ls=":", lw=1)
    ax.text(shift_day - 0.3, len(order) - 0.45, t("mon.shift"), ha="right", fontsize=8, color=INK_2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([t(f"mon.signal.{s}") for s in order])
    ax.set_ylim(-0.6, len(order) - 0.2)
    ax.set_xlim(shift_day - 12, n_days)
    ax.set_xlabel(t("mon.timeline.x"))
    ax.grid(axis="y", visible=False)
    ax.legend(
        handles=[
            plt.Line2D(
                [],
                [],
                marker="^",
                ls="",
                color=WARNING,
                markeredgecolor=INK,
                ms=9,
                label=t("mon.level.warning"),
            ),
            plt.Line2D(
                [],
                [],
                marker="X",
                ls="",
                color=CRITICAL,
                markeredgecolor=INK,
                ms=9,
                label=t("mon.level.critical"),
            ),
        ],
        loc="lower left",
        fontsize=8,
    )
    ax.set_title(t("mon.timeline.title"))
    fig.tight_layout()
    return fig


def plot_annotation_queue(queue, n_days, shift_day):
    """Stacked daily queue size by priority."""
    import numpy as np

    counts = np.zeros((3, n_days))
    for q in queue:
        counts[q.priority, q.day] += 1
    fig, ax = plt.subplots(figsize=(9, 3.2))
    bottom = np.zeros(n_days)
    for p in range(3):
        ax.bar(
            range(n_days),
            counts[p],
            bottom=bottom,
            color=SERIES[p],
            width=0.85,
            label=t(f"mon.queue.p{p}"),
            zorder=3,
            edgecolor="white",
            linewidth=0.5,
        )
        bottom += counts[p]
    _mark_shift(ax, shift_day)
    ax.set_ylim(0, bottom.max() * 1.15)
    ax.set_xlabel(t("mon.timeline.x"))
    ax.set_ylabel(t("mon.queue.y"))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", fontsize=8)
    ax.set_title(t("mon.queue.title"))
    fig.tight_layout()
    return fig


def plot_detection_lag(results):
    """``results`` maps sample rate -> output of :func:`monitoring.detection_lag`."""
    rates = sorted(results)
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for key, color, marker in (("warning", WARNING, "^"), ("critical", CRITICAL, "X")):
        ys = [results[r][key] for r in rates]
        ax.plot(
            [r * 100 for r in rates],
            ys,
            color=color,
            marker=marker,
            ms=8,
            markeredgecolor=INK,
            markeredgewidth=0.5,
            label=t(f"mon.level.{key}"),
        )
        for r, y in zip(rates, ys, strict=True):
            ax.annotate(
                num(y, 1),
                (r * 100, y),
                textcoords="offset points",
                xytext=(0, 8),
                ha="center",
                fontsize=8,
                color=INK,
            )
    ax.set_xscale("log")
    ax.set_xticks([r * 100 for r in rates])
    ax.set_xticklabels([pct(r) for r in rates])
    ax.set_xlabel(t("mon.sampling.x"))
    ax.set_ylabel(t("mon.sampling.y"))
    ax.set_ylim(0, max(results[r]["critical"] for r in rates) * 1.2)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_title(t("mon.sampling.title"))
    fig.tight_layout()
    return fig
