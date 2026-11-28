# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: -all
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
# ---

# %% [markdown]
# # 17 – Campaign effort in 2026: the four focus seats against nine other Auckland seats
# Door knocking and phone calling, 2026 only, through election week. The focus seats are North Shore, Northcote, East Coast Bays and
# Upper Harbour. The comparison seats are Auckland Central, Mt Albert, Glendene, Henderson, Waitākere, Tāmaki, Maungakiekie, Epsom and
# Māngere. Exports are the weekly campaign-tool tables pasted into `data/raw/campaign/`, loaded by `src/campaign.py`
# (`load_all(include_comparison=True)`).
#
# **This is sensitive campaign data and stays local.** Nothing under `data/raw/campaign/` is committed, and this notebook is committed
# without outputs and without any figures in its text.
#
# **Read with care**
# * **A subset, not the country.** Thirteen of 71 seats, chosen by where data was supplied (all in Auckland). A focus seat's rank here is
#   its rank among these 13 only.
# * **No 2023 data for the nine.** The comparison is a 2026 snapshot across seats. The change from 2023 to 2026 exists for the focus seats
#   only (notebooks 13 and 14).
# * **Effort was not spread at random.** A campaign puts effort where it expects a return (strongholds, winnable or priority seats), so a
#   link between effort and a result partly reflects where effort was sent. Section 6 describes the pattern; it does not show that effort
#   moved a result.
# * **Same definitions?** We do not know that every seat's export means the same by an attempt, a contact or a meaningful interaction.
# * **Missing week = zero or not recorded**; the files cannot say which. Door-knocking exports end 1 to 2 weeks before election week in
#   most seats; phone exports run into election week.
# * Rates computed on few contacts are noise: rates are blank under `MIN_CONTACTS`.
# * **Tāmaki** is assumed to be the general-roll seat (Tāmaki), not Tāmaki Makaurau.
# * **Boundaries.** Seats were redrawn for 2026, and the Green change in section 6 compares each seat with its 2023 namesake or
#   predecessor; `comparable` marks where that is a fair match.

# %%
import sys
from pathlib import Path

ROOT = Path.cwd() if (Path.cwd() / "src").exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import campaign, electorates, plotstyle, vote_scope

FOCUS = list(campaign.SEATS.values())
OTHERS = list(campaign.COMPARISON_SEATS.values())
ALL13 = FOCUS + OTHERS
CH = {"door_knocking": "Door knocking", "phone_calls": "Phone calls"}
MIN_CONTACTS = 100            # a rate on fewer contacts than this is left blank
VOTE_SCOPE, COUNT_STAGE = "all", "final"
FOCUS_C, OTHER_C = "#1d1d1d", "#b0b0b0"     # neutral: colour means a party elsewhere in this repo
MARK = plotstyle.seat_markers(FOCUS)
pd.set_option("display.width", 220, "display.max_columns", 30, "display.max_rows", 200)

# %% [markdown]
# ## 1. Load and check
# 13 seats × 2 channels, 2026 only. `load_all` fails if any export is missing, and its checks (contacts ≤ attempts, rates equal the counts,
# Monday-to-Sunday ISO weeks) ran on every file.

# %%
eff = campaign.load_all(include_comparison=True)
eff26 = eff[eff.year == 2026].copy()
assert set(eff26.seat) == set(ALL13) and eff26.groupby(["seat", "channel"]).ngroups == 26
print(f"{eff26.groupby(['seat', 'channel']).ngroups} exports, {len(eff26)} weekly rows, weeks to election {eff26.weeks_to_election.min()} to {eff26.weeks_to_election.max()}")

# valid party votes per seat in 2026 (final count, all votes), to scale effort by seat size
pv = vote_scope.load("stg_party_votes", VOTE_SCOPE, COUNT_STAGE)
votes = pv[pv.election_year == 2026].groupby("electorate").votes.sum().reindex(ALL13)
assert votes.notna().all(), f"seat name not in the 2026 results: {votes[votes.isna()].index.tolist()}"
print(f"valid party votes per seat: min {votes.min():,.0f}, max {votes.max():,.0f}; {vote_scope.describe(VOTE_SCOPE, COUNT_STAGE)}")

# %% [markdown]
# ## 2. How much effort per seat
# Totals, then **per 100 valid party votes cast in the seat** so a bigger seat does not look busier. Per 100 votes reads as attempts as a percentage of votes cast: 100 means one attempt for every vote in the seat. Attempts are not people (the same person can be tried several times, and valid party votes are not voters or enrolment), so this is a size-adjusted scale, not a coverage rate. Sorted by total attempts per
# 100 votes. `rank` is among the 13 seats (1 = most effort). The last rows compare the focus seats with the nine others.

# %%
tot = campaign.summarize(eff26, ["seat", "channel"])
wide = pd.DataFrame({
    "door attempts": tot.attempts.xs("door_knocking", level="channel"),
    "phone attempts": tot.attempts.xs("phone_calls", level="channel"),
    "door contacts": tot.contacts.xs("door_knocking", level="channel"),
    "phone contacts": tot.contacts.xs("phone_calls", level="channel"),
    "door meaningful": tot.meaningful.xs("door_knocking", level="channel"),
    "phone meaningful": tot.meaningful.xs("phone_calls", level="channel"),
}).reindex(ALL13)
wide["valid party votes"] = votes
wide["focus"] = wide.index.isin(FOCUS)
per = pd.DataFrame(index=wide.index)
per["door / 100 votes"] = wide["door attempts"] / votes * 100
per["phone / 100 votes"] = wide["phone attempts"] / votes * 100
per["total / 100 votes"] = per["door / 100 votes"] + per["phone / 100 votes"]
per["contacts / 100 votes"] = (wide["door contacts"] + wide["phone contacts"]) / votes * 100
per["meaningful / 100 votes"] = (wide["door meaningful"] + wide["phone meaningful"]) / votes * 100
per["phone share of attempts (%)"] = wide["phone attempts"] / (wide["door attempts"] + wide["phone attempts"]) * 100
per["rank (total / 100)"] = per["total / 100 votes"].rank(ascending=False).astype(int)
per["rank (phone)"] = per["phone / 100 votes"].rank(ascending=False).astype(int)
per["rank (door)"] = per["door / 100 votes"].rank(ascending=False).astype(int)
per["focus"] = wide.focus
per = per.sort_values("total / 100 votes", ascending=False)
display(per.round(1))

grp = per.groupby("focus")[["door / 100 votes", "phone / 100 votes", "total / 100 votes", "meaningful / 100 votes"]].agg(["median", "min", "max"])
grp.index = grp.index.map({True: "focus seats (4)", False: "nine other Auckland seats"})
display(grp.round(1))
fm, om = per[per.focus].median(numeric_only=True), per[~per.focus].median(numeric_only=True)
print("Focus-seat median as a multiple of the other nine's median (per 100 votes):",
      {k: round(float(fm[k] / om[k]), 2) for k in ["door / 100 votes", "phone / 100 votes", "total / 100 votes", "meaningful / 100 votes"]})
print("Where the focus seats rank among the 13 (1 = most per 100 votes):")
display(per.loc[FOCUS, ["rank (door)", "rank (phone)", "rank (total / 100)"]])

# %% [markdown]
# ### Chart: attempts per 100 party votes, door and phone stacked
# Focus seats are in bold.

# %%
order = per.index[::-1]
fig, ax = plt.subplots(figsize=(9, 6))
ax.barh(range(len(order)), per.loc[order, "door / 100 votes"], color="#444444", label="Door knocking")
ax.barh(range(len(order)), per.loc[order, "phone / 100 votes"], left=per.loc[order, "door / 100 votes"], color="#a8a8a8", label="Phone calls")
ax.set_yticks(range(len(order)), order)
for tick, name in zip(ax.get_yticklabels(), order):
    if name in FOCUS:
        tick.set_fontweight("bold")
ax.set_xlabel("attempts per 100 valid party votes in the seat, 2026")
ax.set_title("Campaign effort by seat, 2026 (focus seats in bold)")
ax.legend(loc="lower right"); ax.grid(axis="x", alpha=.3)
plt.tight_layout(); plt.show()

# %% [markdown]
# ## 3. When the effort happened
# Cumulative % of each seat's attempts by weeks to election (left = early, right = election week). Focus seats are black with a marker per
# seat, the nine others grey. Door-knocking exports end before election week, so those lines stop short. Then the share of attempts in the
# final weeks and when each seat's effort got going.

# %%
LAST = int(eff26.weeks_to_election.max())
weeks = pd.RangeIndex(LAST, -1, -1, name="weeks_to_election")


def by_week(seat, channel):
    d = eff26[(eff26.seat == seat) & (eff26.channel == channel)].groupby("weeks_to_election").attempts.sum()
    return d.reindex(weeks, fill_value=0)


fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), sharey=True)
for ax, ch in zip(axes, CH):
    for s in OTHERS:
        w = by_week(s, ch)
        ax.plot(weeks, w.cumsum() / w.sum() * 100, color=OTHER_C, lw=1.1)
    for s in FOCUS:
        w = by_week(s, ch)
        ax.plot(weeks, w.cumsum() / w.sum() * 100, color=FOCUS_C, lw=1.5, marker=MARK[s], ms=4, label=s)
    ax.plot([], [], color=OTHER_C, lw=1.1, label="nine other seats")
    ax.set_title(f"{CH[ch]}: cumulative % of attempts"); ax.set_xlim(LAST + 1, -1); ax.grid(alpha=.3)
    ax.set_xlabel("weeks to election (0 = election week)")
axes[0].set_ylabel("cumulative % of the seat's attempts"); axes[0].legend(fontsize=8)
plt.tight_layout(); plt.show()

rows = []
for (s, ch), d in eff26.groupby(["seat", "channel"]):
    a = d.groupby("weeks_to_election").attempts.sum()
    t = a.sum()
    big = a[a >= 100]
    rows.append({"seat": s, "channel": ch, "focus": s in FOCUS,
                 "% in last 3 weeks (0-2)": a[a.index <= 2].sum() / t * 100,
                 "% in last 6 weeks (0-5)": a[a.index <= 5].sum() / t * 100,
                 "first week with 100+ attempts": int(big.index.max()) if len(big) else np.nan,
                 "peak week": int(a.idxmax()), "peak week % of attempts": a.max() / t * 100,
                 "last week with any attempts": int(a.index.min()), "weeks with 100+ attempts": len(big)})
timing = pd.DataFrame(rows).set_index(["channel", "seat"]).sort_index()
for ch in CH:
    print(f"{CH[ch]} (weeks to election: bigger = earlier; 0 = election week)")
    display(timing.loc[ch].reindex(ALL13).round(0))

# %% [markdown]
# ## 4. Contact and meaningful rates
# Contact rate = contacts / attempts; meaningful rate = meaningful interactions / contacts. Blank under `MIN_CONTACTS` contacts. Whole
# campaign per seat, then the last six weeks only (when most calls were made). Rates differ with who is called and how many times, so they
# are not a measure of how good a campaign was.

# %%
def rate_table(df):
    t = campaign.summarize(df, ["seat", "channel"])
    keep = t.contacts >= MIN_CONTACTS
    out = pd.DataFrame({"contacts": t.contacts, "contact %": (t.contact_rate * 100).where(keep), "meaningful %": (t.meaningful_rate * 100).where(keep)})
    return out.unstack("channel")


r_all = rate_table(eff26).reindex(ALL13)
print(f"Whole campaign (blank = under {MIN_CONTACTS} contacts)")
display(r_all.round(1))
r_last = rate_table(eff26[eff26.weeks_to_election <= 5]).reindex(ALL13)
print("Last six weeks only")
display(r_last.round(1))

phone = eff26[eff26.channel == "phone_calls"]
fm = campaign.summarize(phone[phone.seat.isin(FOCUS)], ["channel"]).iloc[0]
om = campaign.summarize(phone[~phone.seat.isin(FOCUS)], ["channel"]).iloc[0]
print(f"Phone, pooled: focus seats contact rate {fm.contact_rate*100:.1f}%, meaningful rate {fm.meaningful_rate*100:.1f}%; "
      f"nine others contact rate {om.contact_rate*100:.1f}%, meaningful rate {om.meaningful_rate*100:.1f}%")

# %% [markdown]
# ## 5. Weekly shape of the phone campaign
# Weekly phone attempts per 100 party votes, by weeks to election, so the seats' pushes can be compared by size and timing.

# %%
fig, ax = plt.subplots(figsize=(11, 4.8))
x = np.arange(LAST + 1)
for s in OTHERS:
    w = by_week(s, "phone_calls") / votes[s] * 100
    ax.plot(weeks, w, color=OTHER_C, lw=1.1)
for s in FOCUS:
    w = by_week(s, "phone_calls") / votes[s] * 100
    ax.plot(weeks, w, color=FOCUS_C, lw=1.5, marker=MARK[s], ms=4, label=s)
ax.plot([], [], color=OTHER_C, lw=1.1, label="nine other seats")
ax.set_xlim(LAST + 1, -1); ax.set_xlabel("weeks to election (0 = election week)"); ax.set_ylabel("phone attempts per 100 party votes")
ax.set_title("Weekly phone attempts, 2026"); ax.grid(alpha=.3); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()

# %% [markdown]
# ## 6. Effort beside the Green result
# Each seat's Green party vote in 2026 and its change since 2023 (all votes, 2023 matched to 2026 seats as in notebook 16), next to its effort per
# 100 votes. With 13 seats the table can be read directly; any statistic would be fragile. Effort was sent to where the campaign expected
# a return, so a seat with both high effort and a high Green share may simply be a stronghold.

# %%
pva = electorates.align_2023(pv)
gv = pva[pva.party == "Green Party"].groupby(["election_year", "electorate"]).votes.sum()
tv = pva.groupby(["election_year", "electorate"]).votes.sum()
share = (gv / tv * 100).unstack("election_year").reindex(ALL13)
rel = pd.read_csv(ROOT / "data/reference/electorate_relationships_2026.csv").set_index("electorate_2026")
res = pd.DataFrame({
    "Green % 2023": share[2023], "Green % 2026": share[2026], "Green change (pts)": share[2026] - share[2023],
    "comparable boundaries": rel.comparable.reindex(ALL13).astype(bool),
    "total / 100 votes": per["total / 100 votes"], "phone / 100 votes": per["phone / 100 votes"],
    "door / 100 votes": per["door / 100 votes"], "focus": per.focus,
}).sort_values("total / 100 votes", ascending=False)
display(res.round(2))
print("Correlation across the 13 seats (a description, not a cause; n is tiny and effort was not random):")
print(f"  effort per 100 votes vs Green share 2026:  {res['total / 100 votes'].corr(res['Green % 2026']):+.2f}")
print(f"  effort per 100 votes vs Green change:      {res['total / 100 votes'].corr(res['Green change (pts)']):+.2f}")
cm = res[res["comparable boundaries"]]
print(f"  same, comparable-boundary seats only (n={len(cm)}): share {cm['total / 100 votes'].corr(cm['Green % 2026']):+.2f}, "
      f"change {cm['total / 100 votes'].corr(cm['Green change (pts)']):+.2f}")

heavy = res["total / 100 votes"].nlargest(2).index.tolist()
rest = res.drop(index=heavy)
print(f"  without the two heaviest-effort seats ({', '.join(heavy)}; n={len(rest)}): share {rest['total / 100 votes'].corr(rest['Green % 2026']):+.2f}, "
      f"change {rest['total / 100 votes'].corr(rest['Green change (pts)']):+.2f}")
print("Two seats carry most of the pattern: they had by far the most effort AND are the strongest Green seats, and a very high share has more room to fall "
      "(and to regress toward the average) than to rise. Read the scatter as 'effort went to the strongholds', not as 'effort lowered the Green vote'.")

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
for ax, ycol, ttl in zip(axes, ["Green % 2026", "Green change (pts)"], ["Green party vote 2026 (%)", "change in Green party vote 2023 → 2026 (points)"]):
    for s, r in res.iterrows():
        if s in FOCUS:
            ax.scatter(r["total / 100 votes"], r[ycol], s=90, marker=MARK[s], color="#098137", edgecolor="black", zorder=3)
        else:
            ax.scatter(r["total / 100 votes"], r[ycol], s=40, color="#a8d5ba" if not r["comparable boundaries"] else "#098137", edgecolor="#098137", lw=.6)
        ax.annotate(s, (r["total / 100 votes"], r[ycol]), fontsize=7, xytext=(4, 3), textcoords="offset points", fontweight="bold" if s in FOCUS else None)
    ax.set_xlabel("campaign attempts per 100 valid party votes, 2026"); ax.set_ylabel(ttl); ax.grid(alpha=.3)
axes[1].axhline(0, color="black", lw=.8)
fig.suptitle("Effort beside the Green result, 13 seats (light fill = boundaries changed more; focus seats have their own marker)")
plt.tight_layout(); plt.show()

# %% [markdown]
# ## 7. Save
# One row per seat, for a spreadsheet. `data/staging/` is gitignored, and this file holds campaign figures: keep it local.

# %%
out = per.drop(columns="focus").join(wide.drop(columns="focus")).join(res[["Green % 2026", "Green change (pts)", "comparable boundaries"]]).assign(focus=wide.focus)
out.round(3).to_csv(ROOT / "data/staging/campaign_effort_auckland.csv")
print("saved data/staging/campaign_effort_auckland.csv", out.shape)
