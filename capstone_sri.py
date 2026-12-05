"""
ISM2411 Capstone — IT Help Desk Ticket Analysis
Author: Sri
Date:   December 2026

Business Questions:
  1. Which ticket categories generate the most net billed revenue?
  2. Do higher-priority tickets actually get resolved faster?
  3. Does slower resolution lead to lower customer satisfaction?
  4. Which categories lose the most billed revenue to credits, and what
     drives those credits?

AI Disclosure: I used Claude (Anthropic) to help write and debug this script
and to draft the report and video outline, with my instructor's permission.
I reviewed and ran all of the code myself on my own data.
"""

import os

# Set to True if you want each chart to pop up in a window while the script
# runs (you have to close each window to continue). Charts are ALWAYS saved
# to the charts/ folder either way.
SHOW_CHARTS = False

import matplotlib
if not SHOW_CHARTS:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(BASE, "charts"), exist_ok=True)
os.makedirs(os.path.join(BASE, "data"), exist_ok=True)


def save_chart(fig, filename):
    """Tidy the layout, save the PNG BEFORE showing it, then show/close it."""
    fig.tight_layout()
    fig.savefig(os.path.join(BASE, "charts", filename), dpi=150, bbox_inches="tight")
    if SHOW_CHARTS:
        plt.show()
    plt.close(fig)


# ── 1. LOAD ───────────────────────────────────────────────────
# Look in data/ first, then next to the script
DATA_FILE = os.path.join(BASE, "data", "capstone_it_helpdesk.csv")
if not os.path.exists(DATA_FILE):
    DATA_FILE = os.path.join(BASE, "capstone_it_helpdesk.csv")

df = pd.read_csv(DATA_FILE)
print("Raw shape:", df.shape)
print(df.head())
df.info()
print(df.isnull().sum())

# Data quality issues observed before cleaning:
#  - Column names have spaces and capitals ("Ticket ID")
#  - Opened Date: 27 blanks plus mixed formats ("December 1 2025")
#  - Billed Amount is text with "$"; 739 negative values ("-$140.47")
#  - Category has typos: "Netwrok", "Hard Ware"
#  - Channel has 120 blanks; Satisfaction has 702 blanks
#  - Resolution Hours has impossible 9999 values (median is only 4.5)
#  - 40 exact duplicate rows

# ── 2. CLEAN ──────────────────────────────────────────────────
# Document every decision with a comment explaining WHY.
raw_rows = len(df)

# Standardize column names (easier to type, no spaces)
df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

# Remove exact duplicate rows
# Reason: a ticket logged twice would be double-counted in revenue
df = df.drop_duplicates()

# Parse dates; anything unparseable (blank, "TBD") becomes NaT
df["opened_date"] = pd.to_datetime(df["opened_date"], errors="coerce", format="mixed")

# Drop rows with no usable date
# Reason: a ticket with no open date can't be placed in time
df = df.dropna(subset=["opened_date"])

# Billed amount: strip "$" and "," then convert to a number
# Reason: money stored as text can't be summed. "-$140.47" becomes -140.47
df["billed_amount"] = (
    df["billed_amount"]
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .astype(float)
)

# Negative billed amounts are KEPT, not dropped
# Reason: I treat them as credits/refunds issued to clients. They are real
# business events and are analyzed in Question 4.

# Fix category typos: case and spaces first, then the misspellings
# that value_counts() shows
for col in ["category", "priority", "channel", "client_size"]:
    df[col] = df[col].str.strip().str.title()
df["category"] = df["category"].replace({"Netwrok": "Network", "Hard Ware": "Hardware"})

# Channel blanks -> "Unknown"
# Reason: keeps the tickets for every other analysis without guessing a channel
df["channel"] = df["channel"].fillna("Unknown")

# Remove impossible resolution times
# Reason: 9999 hours (about 14 months) is a placeholder, not a real ticket
df = df[df["resolution_hours"] < 1000]

# Satisfaction blanks are left empty (NaN), not filled
# Reason: filling would invent survey answers; averages skip blanks automatically

print("Clean shape:", df.shape, "| rows removed:", raw_rows - len(df))

# ── 3. DERIVED COLUMNS ────────────────────────────────────────
df["month"] = df["opened_date"].dt.month
df["is_credit"] = df["billed_amount"] < 0

# Group resolution time into buckets for Questions 3 and 4
bins = [-0.01, 1, 4, 12, 24, 1000]
labels = ["Under 1h", "1-4h", "4-12h", "12-24h", "Over 24h"]
df["speed_bucket"] = pd.cut(df["resolution_hours"], bins=bins, labels=labels)

# ── 4. DESCRIPTIVE SUMMARY ────────────────────────────────────
print("\nDescriptive stats (clean):")
print(df.describe())
print("\nTickets by category:")
print(df["category"].value_counts())

# ── 5. BUSINESS QUESTION 1 ────────────────────────────────────
# Q1: Which ticket categories generate the most net billed revenue?
cat_rev = df.groupby("category")["billed_amount"].sum().sort_values(ascending=False)
cat_share = (cat_rev / cat_rev.sum() * 100).round(1)
print("\n=== Q1: Net billed amount by category ($) ===")
print(cat_rev.round(0))
print("Share of total (%):")
print(cat_share)
print("Total net billed ($):", round(cat_rev.sum(), 0))

fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(cat_rev.index, cat_rev.values, color="#2b6cb0")
ax.bar_label(bars, labels=[f"${v / 1000:,.0f}K" for v in cat_rev.values], padding=3)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1000:,.0f}K"))
ax.set_title("Net Billed Amount by Ticket Category")
ax.set_xlabel("Ticket category")
ax.set_ylabel("Net billed amount ($)")
plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
save_chart(fig, "q1_net_billed_by_category.png")
# Finding: Hardware drove $604,127 (29.6% of net billing), and Hardware,
# Software and Network together drove 67.5%; Security was smallest at 4.6%.

# ── 6. BUSINESS QUESTION 2 ────────────────────────────────────
# Q2: Do higher-priority tickets actually get resolved faster?
# Median is used because a few very long tickets skew the average
order = ["Critical", "High", "Medium", "Low"]
prio = df.groupby("priority")["resolution_hours"].agg(["median", "mean", "count"]).reindex(order)
print("\n=== Q2: Resolution hours by priority ===")
print(prio.round(1))

fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(prio.index, prio["median"], color="#c05621")
ax.bar_label(bars, labels=[f"{v:.1f}h" for v in prio["median"]], padding=3)
ax.set_title("Median Resolution Time by Ticket Priority")
ax.set_xlabel("Ticket priority")
ax.set_ylabel("Median resolution time (hours)")
save_chart(fig, "q2_resolution_by_priority.png")
# Finding: Critical tickets take a median 15.1 hours versus 2.1 hours for
# Low tickets, the opposite of what priority should mean.

# ── 7. BUSINESS QUESTION 3 ────────────────────────────────────
# Q3: Does slower resolution lead to lower customer satisfaction?
sat = df.groupby("speed_bucket", observed=True)["satisfaction"].agg(["mean", "count"])
print("\n=== Q3: Satisfaction by resolution speed ===")
print(sat.round(2))

fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(sat.index.astype(str), sat["mean"], color="#2f855a")
ax.bar_label(bars, labels=[f"{v:.2f}" for v in sat["mean"]], padding=3)
ax.set_title("Average Satisfaction by Resolution Time")
ax.set_xlabel("Resolution time bucket")
ax.set_ylabel("Average satisfaction (1-5)")
ax.set_ylim(1, 5)
save_chart(fig, "q3_satisfaction_by_speed.png")
# Finding: Satisfaction falls from 4.59 (under 1 hour) to 2.79 (over 24 hours),
# a drop of 1.8 points.

# ── 8. BUSINESS QUESTION 4 ────────────────────────────────────
# Q4: Which categories lose the most billed revenue to credits, and what
#     drives those credits?
gross = df["billed_amount"].clip(lower=0).groupby(df["category"]).sum()
credits = (-df["billed_amount"].clip(upper=0)).groupby(df["category"]).sum()
credit_rate = (credits / gross * 100).sort_values(ascending=False)
credit_by_speed = df.groupby("speed_bucket", observed=True)["is_credit"].mean() * 100

print("\n=== Q4: Credits as % of gross billing, by category ===")
print(credit_rate.round(1))
print("Overall credit rate (%):", round(credits.sum() / gross.sum() * 100, 1))
print("Total credits ($):", round(credits.sum(), 0))
print("Credit tickets (count):", int(df["is_credit"].sum()))
print("\n% of tickets that are credits, by resolution time:")
print(credit_by_speed.round(1))

sec = df[df["category"] == "Security"]
print("\nSecurity credits ($):", round(credits["Security"], 0))
print("Security share of all credits (%):", round(credits["Security"] / credits.sum() * 100, 1))
print("Security tickets:", len(sec), "of", len(df))
print("Security median resolution hours:", round(sec["resolution_hours"].median(), 1))
print("Security tickets High/Critical (%):",
      round(sec["priority"].isin(["High", "Critical"]).mean() * 100, 1))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
bars = ax1.bar(credit_rate.index, credit_rate.values, color="#9b2c2c")
ax1.bar_label(bars, labels=[f"{v:.1f}%" for v in credit_rate.values], padding=3)
ax1.set_title("Credits as a Share of Billing, by Ticket Category")
ax1.set_xlabel("Ticket category")
ax1.set_ylabel("Credits as % of gross billed amount")
plt.setp(ax1.get_xticklabels(), rotation=45, ha="right")

bars = ax2.bar(credit_by_speed.index.astype(str), credit_by_speed.values, color="#744210")
ax2.bar_label(bars, labels=[f"{v:.1f}%" for v in credit_by_speed.values], padding=3)
ax2.set_title("Share of Tickets That Received a Credit, by Resolution Time")
ax2.set_xlabel("Resolution time bucket")
ax2.set_ylabel("% of tickets that received a credit")
save_chart(fig, "q4_credit_rate_by_category.png")
# Finding: Security loses 28.4% of billing to credits versus 5.2% overall, and
# credits rise sharply once resolution takes longer than 4 hours.

# ── 9. SAVE CLEAN DATA ────────────────────────────────────────
df.to_csv(os.path.join(BASE, "data", "clean_data.csv"), index=False)
print("\nCapstone complete. Clean data saved to data/clean_data.csv")
