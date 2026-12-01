"""Build the four-page research brief (lay audience) as a Word document.

Reads the saved estimates in output/tables/ and the brief figures from 08, so run after 08.
Output: output/research_brief.docx  (export to PDF from Word; see README)

Run from the repo root: python src/09_research_brief.py
"""
import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

TAB, FIG = "output/tables/", "output/figures/"
OUT = "output/research_brief.docx"

BLUE = RGBColor(0x1F, 0x5F, 0xAE)   # darker than the chart blue so text passes contrast
INK = RGBColor(0x0B, 0x0B, 0x0B)
INK2 = RGBColor(0x52, 0x51, 0x4E)
MUTED = RGBColor(0x76, 0x75, 0x6F)

# --- Numbers (all read from saved outputs) -----------------------------------
g = pd.read_csv(TAB + "brief_glance.csv").set_index("outcome")
e = pd.read_csv(TAB + "brief_effects_pct.csv").set_index("outcome")
reb = pd.read_csv(TAB + "brief_rebaseline.csv").set_index("outcome")
pt = pd.read_csv(TAB + "event_study_pretrends.csv").set_index("outcome")
lt = pd.read_csv(TAB + "league_trends.csv")
did = pd.read_csv(TAB + "did_main.csv")
ym = pd.read_csv(TAB + "yearly_means.csv").set_index(["yearID", "lgID"])

ba_pts = e.loc["BA", "coef"] * 1000
ba_pct = e.loc["BA", "pct"]
ba_gap_pre = (g.loc["BA", "AL_before"] - g.loc["BA", "NL_before"]) * 1000
ba_gap_post = (g.loc["BA", "AL_after"] - g.loc["BA", "NL_after"]) * 1000
r_coef, r_pct, r_162 = e.loc["R_per_G", ["coef", "pct", "per_162"]]
r_lo, r_hi = e.loc["R_per_G", ["per_162_low", "per_162_high"]]
hr_coef, hr_162 = e.loc["HR_per_G", ["coef", "per_162"]]
att = e.loc["log_att_per_home_game"]
two = did[did["spec"] == "2x2"].set_index("outcome")["coef"]
al_r71, al_r72, nl_r72 = ym.loc[(1971, "AL"), "R_per_G"], ym.loc[(1972, "AL"), "R_per_G"], ym.loc[(1972, "NL"), "R_per_G"]
panel = pd.read_csv("data/processed/team_panel.csv")
al_post = panel[(panel.main_sample == 1) & (panel.lgID == "AL") & (panel.post == 1)]
extra_hits = e.loc["BA", "coef"] * al_post["AB"].mean()   # extra hits per team-season implied by the BA effect
r_trend_pre = lt[(lt.outcome == "R_per_G") & (lt.spec == "trend_pre")]["coef"].iloc[0]

# Sanity checks on the claims the text makes
assert e.loc["BA", "p"] < 0.05 and 0.05 < e.loc["R_per_G", "p"] < 0.10
assert e.loc["HR_per_G", "p"] > 0.10 and att["p"] > 0.10
assert ba_gap_pre < 0 < ba_gap_post and abs(ba_pts) > abs(ba_gap_pre)
assert pt.loc["BA", "p"] > 0.5
assert reb.loc["HR_per_G", "effect_vs_1969_71"] < 0 < reb.loc["R_per_G", "effect_vs_1969_71"] < r_coef


def verdict(p):
    return "Strong evidence" if p < 0.05 else ("Suggestive" if p < 0.10 else "No clear effect")


# --- Document helpers --------------------------------------------------------
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(0.8)
sec.top_margin, sec.bottom_margin = Inches(0.6), Inches(0.6)
sec.header_distance = sec.footer_distance = Inches(0.3)
TEXT_W = 8.5 - 1.6

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.font.size = Pt(11)
normal.font.color.rgb = INK
normal.paragraph_format.space_after = Pt(5)
normal.paragraph_format.line_spacing = 1.1


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def borders(table, color="FFFFFF", sz=0, inside_h=None):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        el = OxmlElement(f"w:{edge}")
        if edge == "insideH" and inside_h:
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4"); el.set(qn("w:color"), inside_h)
        elif sz and edge in ("top", "bottom"):
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:color"), color)
        else:
            el.set(qn("w:val"), "nil")
        b.append(el)
    tblPr.append(b)


def cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for k, v in dict(top=top, bottom=bottom, left=left, right=right).items():
        el = OxmlElement(f"w:{k}")
        el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa")
        m.append(el)
    tcPr.append(m)


def para(text="", size=None, bold=False, color=None, italic=False, after=None, before=None,
         align=None, container=None, keep_next=False):
    p = (container or doc).add_paragraph()
    if text:
        add_runs(p, text, size=size, bold=bold, color=color, italic=italic)
    pf = p.paragraph_format
    if after is not None:
        pf.space_after = Pt(after)
    if before is not None:
        pf.space_before = Pt(before)
    if align:
        p.alignment = align
    pf.keep_with_next = keep_next
    return p


def add_runs(p, text, size=None, bold=False, color=None, italic=False):
    """**bold** spans inside text become bold runs."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
    return p


def heading(text):
    p = para(text, size=13.5, bold=True, color=BLUE, before=9, after=3, keep_next=True)
    return p


def figure(path, label, width=TEXT_W):
    p = para(after=1, keep_next=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Inches(width))
    c = para(after=8, before=0)
    add_runs(c, f"**{label}**", size=8.5, color=MUTED)


def bullet(text, container=None):
    p = (container or doc).add_paragraph(style="List Bullet")
    add_runs(p, text)
    p.paragraph_format.space_after = Pt(3)
    return p


def page_number_footer():
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = fp.add_run("The Designated Hitter Experiment  ·  page ")
    r.font.size = Pt(8); r.font.color.rgb = MUTED
    run = fp.add_run()
    for tag, txt in [("begin", None), (None, "PAGE"), ("end", None)]:
        if tag:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = txt
        run._r.append(el)
    run.font.size = Pt(8); run.font.color.rgb = MUTED


page_number_footer()

# --- Title block -------------------------------------------------------------
para("QAMO 4800  ·  RESEARCH BRIEF  ·  NOVEMBER 2026", size=8.5, bold=True, color=BLUE, after=2)
para("Did the Designated Hitter Pay Off?", size=24, bold=True, after=0)
para("What the American League's 1973 rule change did to hitting and attendance",
     size=13, color=INK2, after=4)
para("Carson Rex", size=10, color=MUTED, after=8)

# Key takeaways box
box = doc.add_table(rows=1, cols=1)
borders(box)
c = box.cell(0, 0)
shade(c, "EEF4FC")
cell_margins(c, 120, 100, 180, 180)
c.paragraphs[0].text = ""
add_runs(c.paragraphs[0], "KEY TAKEAWAYS", size=9.5, bold=True, color=BLUE)
c.paragraphs[0].paragraph_format.space_after = Pt(3)
for t in [
    f"**Hitting went up.** After the American League (AL) let a full-time hitter bat in place of the pitcher "
    f"in 1973, AL batting averages rose about **{ba_pts:.0f} points** more than in the "
    f"National League (NL), which kept pitchers batting. That is a {ba_pct:.0f}% gain, enough to flip the AL "
    f"from trailing the NL every season to leading it every season.",
    f"**Scoring probably rose too, but the evidence is weaker.** Our best estimate is about "
    f"**{r_coef:.2f} extra runs per game**, or roughly {r_162:.0f} runs over a season. Part of that may simply "
    f"be the AL bouncing back from an unusually bad 1972 season.",
    f"**No clear effect on home runs or crowds.** The DH added hits more than power. Attendance may have risen "
    f"(best guess +{att['pct']:.0f}%), but the data cannot rule out anything from a "
    f"{abs(att['pct_low']):.0f}% drop to a {att['pct_high']:.0f}% gain.",
]:
    bullet(t, container=c)
para(after=2)

# --- Why it matters ----------------------------------------------------------
heading("Why it matters")
para("For most of baseball's history, pitchers took their turn at bat like everyone else, and they were "
     "almost always the weakest hitters in the lineup. By the early 1970s the American League had a problem: "
     "its teams scored fewer runs and hit for a lower average than National League teams, and they drew fewer "
     f"fans. From 1969 to 1972 the average AL team drew about **{g.loc['att_per_home_game', 'AL_before']:,.0f}** "
     f"fans per home game, compared with **{g.loc['att_per_home_game', 'NL_before']:,.0f}** in the NL.")
para("In January 1973 the AL tried a fix: the **designated hitter (DH)**, a player whose only job is to "
     "bat in the pitcher's place. The NL refused, and the two leagues played by different rules for the next "
     "half century, until the NL finally adopted the DH in 2022. Fans have argued about the rule the whole "
     "time. This brief asks a narrower question that the data can answer: **in its first four seasons, did "
     "the DH actually make AL offenses better and bring more fans to the ballpark?**")

# --- How we studied it -------------------------------------------------------
heading("A natural experiment")
para("Simply comparing the AL before and after 1973 would not tell us much, because many things change "
     "from year to year: the weather, the economy, the talent pool, and other rule changes. The split "
     "between the leagues solves that problem. Both leagues played the same sport in the same years with "
     "the same baseballs, but only one adopted the DH. The **NL shows what probably would have happened to "
     "the AL without the new rule.** The effect of the DH is how much more the AL changed than the NL did. "
     "Economists call this a difference-in-differences comparison.")
para("We use team-by-season records for all 24 major-league teams from 1969 to 1976 (192 team-seasons) "
     "from the Lahman Baseball Database, maintained by the Society for American Baseball Research. The window "
     "starts in 1969, when baseball lowered the pitcher's mound and shrank the strike zone, and ends in 1976, "
     "before the AL added two expansion teams. Every measure is a rate (per at-bat or per game), so the "
     "strike-shortened 1972 season can be compared with full seasons.")
para("We look at four measures. **Batting average** is hits divided by at-bats, the classic measure of how "
     "often hitters reach base on a hit. **Runs per game** and **home runs per game** capture scoring and "
     "power. **Attendance per home game** tells us whether more offense brought more fans through the gates, "
     "which was the business reason for the rule.")
para(f"Figure 1 shows the basic pattern. Before 1973 the AL (blue) trailed the NL (gray) in batting average "
     f"every season. In 1972 AL hitting collapsed: runs per game fell from {al_r71:.2f} to {al_r72:.2f}, while "
     f"the NL held steady at {nl_r72:.2f}. Then, in the first DH season, all three AL measures jumped.")
figure(FIG + "brief_fig1_offense.png",
       "Figure 1. The raw data: AL and NL averages before and after the DH.")

# --- What we found -----------------------------------------------------------
heading("What we found")
para("Figure 2 shows how the comparison works. Each bar is the gap between the leagues in one season. "
     f"Before the DH, the AL's batting average trailed the NL's by an average of {abs(ba_gap_pre):.1f} points "
     f"(a point is one-thousandth, .001). After the DH, the AL led by {ba_gap_post:.1f} points. The change in "
     f"the gap, about **{ba_pts:.0f} points**, is our estimate of what the DH did.")
figure(FIG + "brief_fig2_gaps.png",
       "Figure 2. The AL–NL gap each season. The shift in the average gap estimates the DH's effect.")

para("Our main estimates come from a regression that does the same comparison while also accounting for "
     "lasting differences between teams and cities (for example, a hitter-friendly ballpark) and for "
     "anything that affected both leagues in a given year. The results are nearly identical to the simple "
     f"comparison in Figure 2 (for example, {e.loc['BA', 'coef'] * 1000:.1f} vs. {two['BA'] * 1000:.1f} points "
     "of batting average), which is reassuring. Table 1 summarizes all four results.")

para(f"**Batting average** is the clearest result. A {ba_pts:.0f}-point gain is about {ba_pct:.0f}% of the AL's "
     f"pre-1973 average, and it is larger than the {abs(ba_gap_pre):.1f}-point deficit the AL had been running. "
     "The gain showed up immediately in 1973 and was still there in 1976. That is exactly what you would "
     "expect from replacing the weakest hitter in every lineup with a real one. In everyday terms, an AL team "
     f"came to the plate about {al_post['AB'].mean():,.0f} times a season, so 9 points works out to roughly "
     f"**{extra_hits:.0f} extra hits per team per season**, or about one more hit every three games.")
# Table 1
para("Table 1. The DH at a glance", size=10, bold=True, after=2, keep_next=True)
rows = [
    ("Batting average", "BA", lambda v: f"{v:.3f}".replace("0.", ".", 1),
     f"+{ba_pts:.0f} points (+{ba_pct:.0f}%)"),
    ("Runs per game", "R_per_G", lambda v: f"{v:.2f}",
     f"+{r_coef:.2f} (+{r_pct:.0f}%), ≈{r_162:.0f} runs a season"),
    ("Home runs per game", "HR_per_G", lambda v: f"{v:.2f}",
     f"+{hr_coef:.2f} (+{e.loc['HR_per_G', 'pct']:.0f}%), ≈{hr_162:.0f} a season"),
    ("Fans per home game", "att_per_home_game", lambda v: f"{v:,.0f}", f"+{att['pct']:.0f}%"),
]
pkey = {"BA": "BA", "R_per_G": "R_per_G", "HR_per_G": "HR_per_G", "att_per_home_game": "log_att_per_home_game"}
hdr = ["", "AL\n1969–72", "AL\n1973–76", "NL\n1969–72", "NL\n1973–76", "Estimated effect of the DH",
       "How sure are we?"]
t = doc.add_table(rows=1 + len(rows), cols=len(hdr))
t.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(t, color="52514E", sz=8, inside_h="D9D8D2")
widths = [1.35, 0.68, 0.68, 0.68, 0.68, 1.85, 0.98]
for j, h in enumerate(hdr):
    cell = t.cell(0, j)
    cell.paragraphs[0].text = ""
    add_runs(cell.paragraphs[0], h, size=8.5, bold=True, color=INK2)
    shade(cell, "F1F0EB")
for i, (lab, k, fmt, eff_txt) in enumerate(rows, start=1):
    vals = [lab, fmt(g.loc[k, "AL_before"]), fmt(g.loc[k, "AL_after"]), fmt(g.loc[k, "NL_before"]),
            fmt(g.loc[k, "NL_after"]), eff_txt, verdict(e.loc[pkey[k], "p"])]
    for j, v in enumerate(vals):
        cell = t.cell(i, j)
        cell.paragraphs[0].text = ""
        strong = j == 6 and v == "Strong evidence"
        add_runs(cell.paragraphs[0], v, size=9, bold=(j == 0 or strong),
                 color=BLUE if strong else (INK if j in (0, 5) else INK2))
for row in t.rows:
    for j, cell in enumerate(row.cells):
        cell.width = Inches(widths[j])
        cell_margins(cell, 40, 40, 70, 70)
        cell.paragraphs[0].paragraph_format.space_after = Pt(0)
        cell.paragraphs[0].paragraph_format.keep_with_next = True
        if 0 < j < 5:
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
para("Notes: Averages across the 12 teams in each league. “How sure are we?” reflects how likely an "
     "effect this large would be to appear by chance if the DH truly did nothing: strong evidence means less "
     "than a 5% chance; suggestive means 5–10%. Source: Lahman Baseball Database (2025).",
     size=8, color=MUTED, before=3, after=8)

para(f"**Runs** rose by about {r_coef:.2f} per game, or roughly {r_162:.0f} runs over a 162-game season, which "
     f"would be a meaningful change for a team. But the plausible range runs from about {abs(r_lo):.0f} fewer to "
     f"{r_hi:.0f} more runs a season, so we treat it as suggestive. **Home runs** barely moved (about "
     f"{hr_162:.0f} a season), which suggests the DH added singles and doubles more than power. "
     f"**Attendance** rose {att['pct']:.0f}% by our best estimate, but the range of plausible values is so wide "
     "that we cannot tell a real gain from noise (Figure 3).")
figure(FIG + "brief_fig3_effects.png",
       "Figure 3. Estimated effects of the DH, shown as a percent change so the four measures can be compared.")

# --- How much to trust it ----------------------------------------------------
heading("How much should we trust these results?")
para("The comparison only works if the AL and NL would have moved together without the DH. Three things "
     "could break that, and we checked each one.")
bullet(f"**A bounce-back from a bad year.** The AL adopted the DH right after its worst season for batting average and "
       f"scoring in our data. Some of the 1973 jump could be a natural rebound that would have happened anyway. To test this, "
       f"we compared 1973–76 against 1969–71 instead, leaving 1972 out. The batting-average effect barely "
       f"changes (about {reb.loc['BA', 'effect_vs_1969_71'] * 1000:.0f} points), but the runs effect shrinks to "
       f"about {reb.loc['R_per_G', 'effect_vs_1969_71']:.2f} per game and the home-run effect disappears. "
       "The batting result is solid; the scoring result leans partly on the 1972 slump (Figure 4).")
bullet("**Were the leagues already drifting apart?** Before 1973, the batting-average gap between the leagues "
       "moved up and down but showed no steady trend, which supports the comparison. Runs and home runs are "
       "less clean, again because of 1972. With only four pre-DH seasons, though, this check can catch "
       "only large differences. Statistical adjustments that project the AL's pre-1973 decline forward make "
       f"every estimate larger (runs rise to {r_trend_pre:.2f} per game), but because that decline is mostly "
       "the one-year 1972 slump, we do not treat those larger numbers as our main results.")
bullet("**New ballparks.** Cincinnati, Pittsburgh and Philadelphia (all NL) opened new stadiums in 1970–71, "
       "and Kansas City (AL) opened one in 1973, the same year as the DH. New parks draw crowds, so these "
       "openings blur the attendance comparison in particular.")
figure(FIG + "brief_fig4_baseline.png",
       "Figure 4. The estimated effect depends on which seasons count as “before” the DH, except for batting average.")
para("Finally, the study is small: 24 teams over eight seasons. Small samples produce wide ranges of "
     "plausible values, which is why only the largest and most consistent effect, batting average, stands out "
     "clearly.", before=3)

# --- Bottom line -------------------------------------------------------------
heading("The bottom line")
para(f"The designated hitter did what it was designed to do for hitting. In its first four seasons it raised "
     f"AL batting averages by about {reb.loc['BA', 'effect_vs_1969_71'] * 1000:.0f}–{ba_pts:.0f} points, "
     "turning the league from the weaker-hitting one into the stronger one. It probably added some runs, "
     "though less than a quick look at 1972 versus 1973 suggests. We find no reliable sign that it produced "
     "more home runs or more fans in those early years.")
para("There is also a broader lesson for judging any new policy. The AL changed its rules right after an "
     "unusually bad year, which is often when organizations act. A simple before-and-after comparison would "
     "give the DH credit for part of a rebound that was likely coming anyway. Comparing against a group that "
     "did not change its rules, and checking whether the starting point was unusual, gives a more honest "
     "answer. For today's game, where both leagues now use the DH, these results point to a modest boost in "
     "hitting rather than a transformation of the sport.")
heading("What's next")
para("Three extensions would sharpen these answers. First, statistical methods built for small numbers of "
     "teams would give more reliable ranges of plausible values. Second, checking each result with the "
     "teams that changed ballparks left out would show how much new stadiums drive the attendance numbers. "
     "Third, the NL's own switch to the DH in 2022 offers a second natural experiment, this time with the AL "
     "as the comparison group, to test whether the 1973 pattern repeats in the modern game.")
para("About this research: Data from the Lahman Baseball Database (2025 version, Society for American Baseball "
     "Research). Estimates use a difference-in-differences regression with team and year fixed effects; "
     "standard errors are clustered by franchise. Code and full results are in the project repository.",
     size=8, color=MUTED, italic=True, before=6, after=0)

doc.save(OUT)
print("Saved", OUT)
