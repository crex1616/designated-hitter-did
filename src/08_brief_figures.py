"""Figures and small tables for the four-page research brief (lay audience).

Outputs:
  output/tables/brief_glance.csv          before/after league averages + headline DiD estimate per outcome
  output/tables/brief_effects_pct.csv     TWFE estimates rescaled to % of the AL 1969-72 level, with 95% CIs
  output/tables/brief_rebaseline.csv      event-study post average minus 1969-71 average (drops 1972 from baseline)
  output/figures/brief_fig1_offense.{png,pdf}  AL vs NL batting average / runs / HR per game, 1969-1976
  output/figures/brief_fig2_gaps.{png,pdf}     AL-NL gap by year with before/after averages (how DiD works)
  output/figures/brief_fig3_effects.{png,pdf}  estimated DH effect in % terms with 95% intervals
  output/figures/brief_fig4_baseline.{png,pdf} DH effect measured against three different 'before' baselines

Reads data/processed/team_panel.csv and the saved estimates from 03 and 04, so run after them.
Every title claim is asserted against the numbers, so a stale title fails the script.

Run from the repo root: python src/08_brief_figures.py
"""
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, MultipleLocator

import plot_style as ps

TAB = "output/tables/"
TREAT_YEAR, START, END, STRIKE_YEAR = 1973, 1969, 1976, 1972

df = pd.read_csv("data/processed/team_panel.csv")
df = df[df["main_sample"] == 1]
did = pd.read_csv(TAB + "did_main.csv")
es = pd.read_csv(TAB + "event_study.csv")

OUTCOMES = ["BA", "R_per_G", "HR_per_G", "att_per_home_game"]
LABELS = {"BA": "Batting average", "R_per_G": "Runs per game", "HR_per_G": "Home runs per game",
          "att_per_home_game": "Attendance per home game"}

# --- Table: at a glance ------------------------------------------------------
df["period"] = np.where(df["post"] == 1, "after", "before")
means = df.groupby(["lgID", "period"])[OUTCOMES].mean()
twfe = did[did["spec"] == "TWFE"].set_index("outcome")
rows = []
for v in OUTCOMES:
    reg = "log_att_per_home_game" if v == "att_per_home_game" else v
    rows.append(dict(outcome=v, label=LABELS[v],
                     AL_before=means.loc[("AL", "before"), v], AL_after=means.loc[("AL", "after"), v],
                     NL_before=means.loc[("NL", "before"), v], NL_after=means.loc[("NL", "after"), v],
                     did_coef=twfe.loc[reg, "coef"], did_p=twfe.loc[reg, "p"]))
glance = pd.DataFrame(rows)
glance.to_csv(TAB + "brief_glance.csv", index=False, float_format="%.5f")

# --- Table: effects as % of the AL pre-1973 level ----------------------------
eff = []
for v in ["BA", "R_per_G", "HR_per_G", "log_att_per_home_game"]:
    r = twfe.loc[v]
    if v.startswith("log_"):
        pct = lambda b: 100 * (np.exp(b) - 1)
    else:
        pct = lambda b, m=r["pre_mean_AL"]: 100 * b / m
    eff.append(dict(outcome=v, coef=r["coef"], p=r["p"], pct=pct(r["coef"]),
                    pct_low=pct(r["ci_low"]), pct_high=pct(r["ci_high"]),
                    per_162=r["coef"] * 162 if v in ("R_per_G", "HR_per_G") else np.nan,
                    per_162_low=r["ci_low"] * 162 if v in ("R_per_G", "HR_per_G") else np.nan,
                    per_162_high=r["ci_high"] * 162 if v in ("R_per_G", "HR_per_G") else np.nan))
eff = pd.DataFrame(eff).set_index("outcome")
eff.to_csv(TAB + "brief_effects_pct.csv", float_format="%.4f")

# --- Table: re-baseline that leaves out 1972 ---------------------------------
reb = []
for v, g in es.groupby("outcome", sort=False):
    post = g[g["year"] >= TREAT_YEAR]["coef"].mean()
    pre = g[g["year"] < STRIKE_YEAR]["coef"].mean()
    reb.append(dict(outcome=v, post_avg_vs_1972=post, pre_1969_71_avg_vs_1972=pre,
                    effect_vs_1969_71=post - pre))
reb = pd.DataFrame(reb).set_index("outcome")
reb.to_csv(TAB + "brief_rebaseline.csv", float_format="%.5f")

# --- Data for figures --------------------------------------------------------
yearly = df.groupby(["yearID", "lgID"])[["BA", "R_per_G", "HR_per_G"]].mean().reset_index()
wide = yearly.pivot(index="yearID", columns="lgID")
gap = {v: wide[(v, "AL")] - wide[(v, "NL")] for v in ["BA", "R_per_G", "HR_per_G"]}
pre_mask = gap["BA"].index < TREAT_YEAR

# Title checks
assert (gap["BA"][pre_mask] < 0).all() and (gap["BA"][~pre_mask] > 0).all()
for v in ["BA", "R_per_G", "HR_per_G"]:
    assert wide[(v, "AL")].idxmin() == STRIKE_YEAR or v == "HR_per_G"
    assert wide[(v, "AL")][1973] > wide[(v, "AL")][STRIKE_YEAR]
assert wide[("HR_per_G", "AL")].drop(END).idxmin() == STRIKE_YEAR
assert eff.loc["BA", "pct_low"] > 0
assert all(eff.loc[v, "pct_low"] < 0 for v in ["R_per_G", "HR_per_G", "log_att_per_home_game"])

ps.apply()
LINE = {"AL": dict(color=ps.AL_BLUE, lw=2.4, zorder=3), "NL": dict(color=ps.NL_GRAY, lw=1.7, zorder=2)}
YEARS = range(START, END + 1)


def year_axis(ax, short=True):
    ax.set_xlim(START - 0.6, END + 0.9)
    ax.set_xticks(list(YEARS))
    ax.set_xticklabels([f"'{y % 100}" if short else str(y) for y in YEARS])


# --- Figure 1: the raw story -------------------------------------------------
PANELS = [("BA", "Batting average", "Hits per at-bat", ps.ba_level),
          ("R_per_G", "Runs per game", "Per team, per game", lambda v, _: f"{v:.1f}"),
          ("HR_per_G", "Home runs per game", "Per team, per game", lambda v, _: f"{v:.2f}")]
fig, axes = ps.plt.subplots(1, 3, figsize=(10, 4.1))
for i, (ax, (v, title, sub, fmt)) in enumerate(zip(axes, PANELS)):
    ax.axvspan(STRIKE_YEAR - 0.5, STRIKE_YEAR + 0.5, color=ps.SHADE, lw=0, zorder=0)
    ax.axvline(TREAT_YEAR - 0.5, color=ps.ZERO, ls="--", lw=1, zorder=1)
    end = wide.loc[END, v]
    for lg in ["AL", "NL"]:
        ax.plot(wide.index, wide[(v, lg)], marker="o", ms=4.5 if lg == "AL" else 3.5, **LINE[lg])
        dy = 7 if end[lg] >= end.drop(lg).iloc[0] else -7
        ax.annotate(lg, (END, end[lg]), xytext=(7, dy), textcoords="offset points", va="center",
                    fontsize=10, fontweight="bold", color=LINE[lg]["color"])
    ax.set_title(title, pad=20, fontsize=11.5)
    ax.text(0, 1.03, sub, transform=ax.transAxes, fontsize=9, color=ps.INK2, va="bottom")
    ax.yaxis.set_major_formatter(FuncFormatter(fmt))
    if v == "BA":
        ax.yaxis.set_major_locator(MultipleLocator(0.005))
    year_axis(ax)
    ax.margins(y=0.08)
    ps.style_axes(ax)
    if i == 0:
        ax.text(TREAT_YEAR - 0.35, 0.03, "DH\nstarts", transform=ax.get_xaxis_transform(),
                fontsize=8.5, color=ps.INK2, va="bottom", ha="left")
        ax.text(STRIKE_YEAR, 0.99, "Strike\nyear", transform=ax.get_xaxis_transform(),
                fontsize=8, color=ps.MUTED, va="top", ha="center")
ps.frame(fig,
         title="AL hitters slumped in 1972, then bounced back the year the DH arrived",
         subtitle="League averages per season, American League (blue) vs. National League (gray), 1969–1976.",
         notes="Averages across the 12 teams in each league. 1972 (shaded) was shortened by a player strike; "
               "all measures are per game or per at-bat, so seasons remain comparable.",
         top_in=1.25, bottom_in=0.7, left=0.07, right=0.965, wspace=0.32)
ps.save(fig, "brief_fig1_offense")

# --- Figure 2: the gap, before vs. after -------------------------------------
GAPS = [("BA", "Batting average", "AL minus NL, in points (1 point = .001)", 1000, "{:+.1f} pts"),
        ("R_per_G", "Runs per game", "AL minus NL, runs per team per game", 1, "{:+.2f}")]
fig, axes = ps.plt.subplots(1, 2, figsize=(10, 4.2))
for ax, (v, title, sub, scale, lab) in zip(axes, GAPS):
    g = gap[v] * scale
    colors = [ps.AL_BLUE if x > 0 else ps.NL_GRAY for x in g]
    ax.bar(g.index, g.values, width=0.62, color=colors, zorder=2)
    ax.axhline(0, color=ps.ZERO, lw=1, zorder=3)
    ax.axvline(TREAT_YEAR - 0.5, color=ps.ZERO, ls="--", lw=1, zorder=1)
    span = g.max() - g.min()
    # Labels sit over the '71 and '74 bars, which stay clear of the label area in both panels
    for lo, hi, m, xl in [(START, STRIKE_YEAR, g[g.index < TREAT_YEAR].mean(), 1971),
                          (TREAT_YEAR, END, g[g.index >= TREAT_YEAR].mean(), 1974)]:
        ax.hlines(m, lo - 0.4, hi + 0.4, color=ps.INK, lw=1.6, ls=(0, (4, 2)), zorder=4)
        ax.text(xl, m + (0.06 * span if m > 0 else -0.06 * span),
                "avg " + lab.format(m).replace("-", "−"), ha="center",
                va="bottom" if m > 0 else "top", fontsize=9.5, fontweight="bold", color=ps.INK,
                zorder=5, bbox=dict(fc="white", ec="none", pad=1))
    ax.set_title(title, pad=20, fontsize=11.5)
    ax.text(0, 1.03, sub, transform=ax.transAxes, fontsize=9, color=ps.INK2, va="bottom")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _, d=(0 if scale == 1000 else 1): ps.signed(x, d)
                                               if x != 0 else "0"))
    year_axis(ax)
    ax.set_ylim(g.min() - 0.3 * span, g.max() + 0.3 * span)
    ps.style_axes(ax)
    ax.text(0.02, 0.97, "AL ahead ↑", transform=ax.transAxes, fontsize=8.5, color=ps.AL_BLUE, va="top")
    ax.text(0.02, 0.03, "NL ahead ↓", transform=ax.transAxes, fontsize=8.5, color=ps.NL_GRAY, va="bottom")
ba_change = (gap["BA"][~pre_mask].mean() - gap["BA"][pre_mask].mean()) * 1000
r_change = gap["R_per_G"][~pre_mask].mean() - gap["R_per_G"][pre_mask].mean()
ps.frame(fig,
         title="AL batting average went from trailing the NL every season to leading every season",
         subtitle=f"Gap between the leagues each season. The change in the average gap is the simple estimate of the "
                  f"DH's effect:\nabout {ba_change:+.0f} points of batting average and {r_change:+.2f} runs per game. "
                  "Note how much of the runs gap before 1973 comes from 1972 alone.",
         notes="Bars are the AL average minus the NL average (12 teams each). Dashed lines are averages for "
               "1969–72 and 1973–76.",
         top_in=1.5, bottom_in=0.7, left=0.075, right=0.975, wspace=0.25)
ps.save(fig, "brief_fig2_gaps")

# --- Figure 3: effects in % terms --------------------------------------------
ROWS = [("BA", "Batting average", f"≈ {eff.loc['BA', 'coef'] * 1000:.0f} points"),
        ("R_per_G", "Runs per game", f"≈ {eff.loc['R_per_G', 'per_162']:.0f} runs per 162 games"),
        ("HR_per_G", "Home runs per game", f"≈ {eff.loc['HR_per_G', 'per_162']:.0f} home runs per 162 games"),
        ("log_att_per_home_game", "Attendance per home game", "≈ fans per game")]
fig, ax = ps.plt.subplots(figsize=(10, 3.9))
for i, (v, lab, note) in enumerate(ROWS):
    y = len(ROWS) - 1 - i
    r = eff.loc[v]
    clear = r["pct_low"] > 0
    col = ps.AL_BLUE if clear else ps.AL_BLUE_MUTED
    ax.hlines(y, r["pct_low"], r["pct_high"], color=col, lw=5 if clear else 4, zorder=2,
              capstyle="round")
    ax.plot(r["pct"], y, "o", ms=11, color=col, mec="white", mew=1.5, zorder=3)
    ax.text(r["pct"], y + 0.22, f"{ps.signed(r['pct'], 0)}%", ha="center", va="bottom", fontsize=10.5,
            fontweight="bold", color=ps.INK if clear else ps.INK2)
    if v == "log_att_per_home_game":
        note = f"range: {ps.signed(r['pct_low'], 0)}% to {ps.signed(r['pct_high'], 0)}%"
    ax.text(r["pct_high"] + 1.2, y, note, va="center", fontsize=9, color=ps.MUTED)
ax.axvline(0, color=ps.ZERO, lw=1.2, zorder=1)
ax.text(0.6, -0.5, "No effect", fontsize=8.5, color=ps.INK2, va="center")
ax.set_yticks(range(len(ROWS)))
ax.set_yticklabels([r[1] for r in ROWS][::-1], fontsize=10.5)
ax.set_ylim(-0.7, len(ROWS) - 0.35)
ax.set_xlim(-22, 80)
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: ps.signed(x, 0) + "%" if x else "0"))
ax.set_xlabel("Estimated change for AL teams caused by the DH, % of the AL's 1969–72 level")
ps.style_axes(ax, grid_axis="x")
ps.frame(fig,
         title="Only the gain in batting average is clearly larger than zero",
         subtitle="Estimated effect of the DH on AL teams, 1973–76. Dots are best estimates. Bars show the range of\n"
                  "plausible values (95% confidence): wider bars mean less certainty; dark blue means the whole "
                  "range is above zero.",
         notes="Difference-in-differences regression with team and year fixed effects, 1969–1976 "
               "(192 team-seasons); intervals clustered by franchise (24 franchises). Batting average, runs and "
               "home runs are scaled by the AL's 1969–72 average; attendance is converted from log points with "
               "exp(b) − 1.",
         top_in=1.2, bottom_in=1.05, left=0.2, right=0.975)
ps.save(fig, "brief_fig3_effects")

# --- Figure 4: how the estimate depends on the "before" baseline ---------------
# vs 1972 only = event-study post average; vs 1969-72 = main TWFE estimate; vs 1969-71 = re-baseline
BASES = [("vs. 1972 only", "vs1972", ps.AL_BLUE_MUTED),
         ("vs. 1969–72\n(main estimate)", "main", ps.AL_BLUE),
         ("vs. 1969–71\n(1972 left out)", "vs6971", ps.NL_GRAY)]
OFF = [("BA", "Batting average", "points", 1000, "{:+.1f}"),
       ("R_per_G", "Runs per game", "runs per game", 1, "{:+.2f}"),
       ("HR_per_G", "Home runs per game", "home runs per game", 1, "{:+.2f}")]
base_rows = []
for v, *_ in OFF:
    base_rows.append(dict(outcome=v, vs1972=reb.loc[v, "post_avg_vs_1972"], main=twfe.loc[v, "coef"],
                          vs6971=reb.loc[v, "effect_vs_1969_71"]))
base = pd.DataFrame(base_rows).set_index("outcome")
base.to_csv(TAB + "brief_baseline_compare.csv", float_format="%.5f")
# Title claims: every measure shrinks as 1972 loses weight; BA stays clearly positive; HR goes negative
for v in ["BA", "R_per_G", "HR_per_G"]:
    assert base.loc[v, "vs1972"] > base.loc[v, "main"] > base.loc[v, "vs6971"]
assert base.loc["BA", "vs6971"] / base.loc["BA", "vs1972"] > 0.6
assert base.loc["R_per_G", "vs6971"] / base.loc["R_per_G", "vs1972"] < 0.4
assert base.loc["HR_per_G", "vs6971"] < 0

fig, axes = ps.plt.subplots(1, 3, figsize=(10, 3.5))
for ax, (v, title, unit, scale, fmt) in zip(axes, OFF):
    vals = [base.loc[v, k] * scale for _, k, _ in BASES]
    ys = [2, 1, 0]
    for y, val, (lab, k, col) in zip(ys, vals, BASES):
        ax.hlines(y, 0, val, color=col, lw=2.2, zorder=2)
        ax.plot(val, y, "o", ms=10, color=col, mec="white", mew=1.4, zorder=3)
        ax.text(val, y + 0.28, fmt.format(val).replace("-", "−"), ha="center", va="bottom", fontsize=10,
                fontweight="bold" if k == "main" else "normal", color=ps.INK if k == "main" else ps.INK2)
    ax.axvline(0, color=ps.ZERO, lw=1.1, zorder=1)
    lo, hi = min(0, min(vals)), max(vals)
    ax.set_xlim(lo - 0.25 * (hi - lo), hi + 0.25 * (hi - lo))
    ax.set_ylim(-0.6, 2.75)
    ax.set_yticks(ys)
    ax.set_yticklabels([b[0] for b in BASES] if ax is axes[0] else [], fontsize=10)
    ax.set_title(title, pad=18, fontsize=11.5)
    ax.text(0, 1.03, f"Estimated DH effect, {unit}", transform=ax.transAxes, fontsize=9, color=ps.INK2,
            va="bottom")
    ax.xaxis.set_major_locator(ps.plt.MaxNLocator(4))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _, d=(0 if scale == 1000 else 2 if v == "HR_per_G" else 1):
                                               ps.signed(x, d) if x else "0"))
    ps.style_axes(ax, grid_axis="x")
ps.frame(fig,
         title="The batting-average gain holds up whichever seasons we compare against",
         subtitle="AL 1973–76 compared with three different “before” periods. The more weight the bad 1972 season "
                  "gets, the bigger the effect looks.\nThe runs effect shrinks by nearly two-thirds and home runs "
                  "vanish once 1972 is left out; batting average stays at about 8 points.",
         notes="Each value is the AL–NL gap in 1973–76 minus the AL–NL gap in the comparison period, with team and "
               "year fixed effects. The 1969–71 version is computed from the year-by-year estimates and has no "
               "confidence interval.",
         top_in=1.45, bottom_in=0.85, left=0.15, right=0.975, wspace=0.2)
ps.save(fig, "brief_fig4_baseline")

print(glance.to_string(index=False))
print(base.round(4).to_string())
print(eff.round(3).to_string())
print(reb.round(4).to_string())
print(f"Gap change: BA {ba_change:+.2f} pts, R/G {r_change:+.3f}")
