# Presentation plan: the DH and AL offense (10 minutes)

The talk is built around one storyline: **the DH clearly raised AL batting average. The runs and home-run gains are smaller and less certain than they first look, because the AL had an unusually bad 1972. Attendance shows no detectable effect.**

Every number below comes from `output/tables/`, and the source file is listed next to it. If the estimates change, re-check this plan.

## Timing at a glance

| # | Slide | Time | Visual |
|---|---|---|---|
| 1 | Title + the question | 0:30 | none (or a photo of a 1973 DH) |
| 2 | Why the DH is a natural experiment | 1:00 | simple AL vs. NL timeline |
| 3 | Design: difference-in-differences | 1:15 | 2×2 diagram + one equation |
| 4 | Data and sample | 0:45 | small table |
| 5 | What the raw data show | 1:15 | `fig1b_offense_window.png` |
| 6 | Main results | 1:30 | results table (or `brief_fig3_effects.png`) |
| 7 | Checking parallel trends | 1:30 | `fig2_event_study.png` |
| 8 | The 1972 problem: how sensitive is the result? | 1:15 | `brief_fig4_baseline.png` |
| 9 | Limitations + next steps | 0:30 | bullets |
| 10 | Takeaways | 0:30 | three lines |
| | **Total** | **~10:00** | |
| B1–B3 | Backup slides for Q&A | — | trend adjustments, full regression table, summary stats |

Plan for about 9:30 when rehearsing. Live delivery runs long.

---

## Slide-by-slide

### 1. Title: "Did the Designated Hitter Boost Offense? Evidence from 1973" (0:30)
- Say the question in one sentence: *When the American League let a hitter bat for the pitcher in 1973, did AL offense and attendance actually rise, compared with what would have happened anyway?*
- Name, course, date.

### 2. A natural experiment (1:00)
- In January 1973 the AL adopted the DH. The NL kept pitchers batting until 2022.
- The two leagues played the same sport in the same years, with no interleague play until 1997, so the NL shows what the AL would have looked like without the DH.
- Motivation: the AL adopted the DH *because its offense lagged the NL's*. Bring this up now; it returns on slides 7–8.

### 3. Design: difference-in-differences (1:15)
- Draw the 2×2: AL/NL × before (1969–72)/after (1973–76). The effect is the change in the AL minus the change in the NL.
- Show the equation once: `Y = β1·(AL × Post) + team FE + year FE`, and say that **β1 is the DH effect**.
- Window choice, one line each:
  - It starts in 1969, when the mound was lowered and the strike zone shrank.
  - It ends in 1976, before the 1977 AL expansion.
- Key assumptions in plain words: parallel trends, no anticipation (the rule came just before the season), and no spillovers.

### 4. Data (0:45)
- Lahman Baseball Database (SABR, 2025), team-season level.
- 12 AL + 12 NL teams × 8 seasons = **192 team-seasons**. SEs are clustered by franchise (24 clusters).
- Outcomes are rates, so the strike-shortened 1972 season is comparable: batting average, runs/game, HR/game, and log attendance per home game.
- One line on OBP: it was dropped because HBP and SF are missing in 1969. Mention it only if you have time.

### 5. What the raw data show (1:15). Figure: `output/figures/fig1b_offense_window.png`
- Read the title aloud: the AL went from **trailing the NL in batting average every season to leading every season**.
- Then point to the 1972 dip, which sets up the rest of the talk. AL runs/game fell to **3.47** while the NL stayed at **3.91** (`yearly_means.csv`). This was an AL-only slump the year right before treatment.
- "Keep this dip in mind. It's the main thing that could fool us."

### 6. Main results (1:30). Source: `did_main.csv`, `brief_effects_pct.csv`
Show a compact table (TWFE estimates, clustered SEs):

| Outcome | DH effect | In plain terms | p |
|---|---|---|---|
| Batting average | +0.009 (9 points) | about +3.7% | 0.018 |
| Runs per game | +0.27 | ~44 more runs over a 162-game season, about +7% | 0.08 |
| HR per game | +0.03 | no detectable effect | 0.61 |
| Attendance per home game | +14% | very noisy (95% CI −16% to +54%) | 0.38 |

- Economic significance: 9 points of batting average is real but modest. It is roughly what you'd expect from replacing one weak hitter (the pitcher) in a 9-man lineup.
- The simple 2×2 without fixed effects gives nearly the same numbers (BA 0.0091, runs 0.27). Saying so in one sentence shows the result isn't driven by the FE.
- Alternative visual: `brief_fig3_effects.png` (effects in % with 95% intervals) if you'd rather show a chart than a table.

### 7. Checking parallel trends: the event study (1:30). Figure: `output/figures/fig2_event_study.png`
- Explain how to read it: each dot is the AL–NL gap that year minus the 1972 gap.
- **Batting average:** pre-1973 dots sit near zero (joint pre-trend p = **0.77**), then jump to +14 points in 1973 and stay positive. This is the cleanest evidence.
- **Runs and HR:** the *pre*-period dots are already well above zero (e.g., runs +0.47 in 1969, +0.40 in 1971). Joint pre-trend p = **0.09** (runs) and **0.11** (HR) (`event_study_pretrends.csv`).
- Why: 1972 is the reference year, and it was the AL's bad year. Everything is measured against a low point.
- Caveat to say out loud: with only 3 pre-years, this test has little power.

### 8. How much does 1972 matter? (1:15). Figure: `output/figures/brief_fig4_baseline.png`
Compare the AL's 1973–76 performance with three different "before" periods (`brief_baseline_compare.csv`):

| Compared against | Batting avg (points) | Runs/game | HR/game |
|---|---|---|---|
| 1972 only | +11.8 | +0.51 | +0.14 |
| 1969–72 (main) | +9.0 | +0.27 | +0.03 |
| 1969–71 (drop 1972) | +7.9 | +0.19 | −0.02 |

- **The batting-average effect holds up** whichever baseline you use.
- The **runs effect shrinks by about two-thirds** when 1972 is left out, and **HR disappears**.
- This is the mean-reversion threat from the proposal. Part of the AL's 1973 rebound may be a recovery from a temporary slump, not the DH.

### 9. Limitations and next steps (0:30)
- Only 24 clusters: plan wild cluster bootstrap p-values (not done yet; don't claim them).
- Ballpark changes the team FE don't absorb: new NL parks in Cincinnati, Pittsburgh, and Philadelphia (1970–71), and Kansas City's Royals Stadium (1973, the same year as the DH). These matter most for attendance.
- Short pre-period, so the parallel-trends test has little power.

### 10. Takeaways (0:30)
1. **The DH raised AL batting average by about 9 points (≈4%)**, and this holds across every check.
2. **Runs probably rose too, but by less than the headline 0.27** once the 1972 slump is accounted for.
3. **No detectable effect on home runs or attendance**: the estimates are too noisy to say either way.

End on the broader lesson: *a policy adopted because something was going badly is often measured against its worst year, so check the baseline.*

---

## Backup slides (for Q&A only)

- **B1. League-specific trends.** `output/figures/fig3_robustness.png` and `league_trends.csv`. Adding an AL trend *raises* the estimates (runs: 0.27 → 0.50 → 0.71) because the fitted AL pre-trend slopes down, driven by 1972. Present it as a sensitivity check that extrapolates the dip, **not** as a preferred estimate.
- **B2. Full regression table.** `did_main.tex`: TWFE and 2×2, SEs, CIs, N, clusters.
- **B3. Summary statistics.** `summary_by_league_period.tex`: means/SDs by league and period.

## Likely questions and short answers
- **"Isn't the 1973 jump just the AL bouncing back from 1972?"** Partly, for runs and HR. That's slide 8. Batting average survives dropping 1972 (+7.9 points).
- **"Why not use more years?"** The 1977 AL expansion spread pitching across more teams, which would contaminate the comparison.
- **"Why cluster by franchise but use team-city FE?"** Two AL franchises relocated in 1970 and 1972. Each city gets its own FE, and errors are allowed to correlate across a franchise's move.
- **"Why log attendance?"** It gives effects in percent and reduces the influence of big-market teams. The 2×2 gives a similar answer (0.14, p = 0.30).

## Design tips for the slides
- Use the existing presentation figures as-is. They already follow the course style: takeaway titles, AL = blue / NL = gray, direct labels, plain-language units.
- One message per slide, and make the slide title that message (e.g., "Batting average rose ~9 points and held up").
- Keep equations to slide 3 only. Everywhere else, use "points," "runs per season," and "%."
- Put p-values in the table but talk in terms of "clear," "suggestive," and "can't tell."
