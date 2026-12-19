"""Task 2: Unemployment analysis (India, May 2019 - Jun 2020).

Usage: python unemployment_analysis.py [csv_path] [output_dir]
Defaults: the included CSV and the outputs/ directory beside this script.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

parser = argparse.ArgumentParser(description="Analyze unemployment data and generate charts.")
parser.add_argument(
    "csv_path",
    nargs="?",
    type=Path,
    default=Path(__file__).with_name("Unemployment in India.csv"),
    help="input CSV (defaults to Unemployment in India.csv beside this script)",
)
parser.add_argument(
    "output_dir",
    nargs="?",
    type=Path,
    default=Path(__file__).with_name("outputs"),
    help="directory for generated results (defaults to outputs beside this script)",
)
args = parser.parse_args()
csv_path = args.csv_path
if not csv_path.is_file():
    parser.error(f"CSV file not found: {csv_path}")
out = args.output_dir
out.mkdir(parents=True, exist_ok=True)

# Clean
raw = pd.read_csv(csv_path, skipinitialspace=True)
raw.columns = raw.columns.str.strip()
raw = raw.rename(columns={
    "Estimated Unemployment Rate (%)": "rate",
    "Estimated Employed": "employed",
    "Estimated Labour Participation Rate (%)": "lfpr",
    "Region": "state", "Area": "area", "Date": "date"})
n_raw = len(raw)
df = raw.dropna(how="all").copy()                      # blank ",," rows
for c in ["state", "area", "Frequency"]:
    df[c] = df[c].str.strip()
if not df["rate"].between(0, 100, inclusive="left").all():
    raise ValueError("Invalid unemployment rate detected.")
if (df["employed"] < 0).any():
    raise ValueError("Negative employment values detected.")
df["date"] = pd.to_datetime(df["date"].str.strip(), format="%d-%m-%Y")
df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
print(f"Rows in file: {n_raw} | blank rows dropped: {n_raw - len(df)} | usable: {len(df)}")
print(f"Duplicates: {int(df.duplicated(['state','area','month']).sum())} | "
      f"nulls: {int(df[['rate','employed','lfpr']].isna().sum().sum())}")
print(f"States: {df.state.nunique()} | months: {df.month.nunique()} "
      f"({df.month.min():%b %Y} to {df.month.max():%b %Y})")
cnt = df.groupby(["state", "area"]).size()
print("State-area series with fewer than 14 months:")
print(cnt[cnt < 14].to_string(), "\n")

# Labour force implied by the rate: employed = LF * (1 - rate/100).
# Weighting by LF gives a proper aggregate rate; a plain mean of state rates
# would let tiny states (Sikkim, Puducherry) count as much as Uttar Pradesh.
df["lf"] = df["employed"] / (1 - df["rate"] / 100)
df["unemployed"] = df["lf"] - df["employed"]


def agg(g):
    return pd.Series({"rate": 100 * g["unemployed"].sum() / g["lf"].sum(),
                      "employed_m": g["employed"].sum() / 1e6})


national = df.groupby("month").apply(agg, include_groups=False)
by_area = df.groupby(["month", "area"]).apply(agg, include_groups=False).unstack()
by_state = df.groupby(["state", "month"]).apply(agg, include_groups=False)["rate"].unstack()

# Sensitivity: same national rate using only series present in all 14 months
full = cnt[cnt == 14].index
d_full = df.set_index(["state", "area"]).loc[full].reset_index()
national_full = d_full.groupby("month").apply(agg, include_groups=False)
print("National weighted unemployment rate (%), all data vs complete series only:")
print(pd.concat([national["rate"].rename("all"),
                 national_full["rate"].rename("complete_only")], axis=1).round(1).to_string(), "\n")
print("Employed (millions):")
print(by_area["employed_m"].assign(total=national["employed_m"]).round(1).to_string(), "\n")
print("Rate by area (%):")
print(by_area["rate"].round(1).to_string(), "\n")

# Covid
PRE = (df.month >= "2019-05-01") & (df.month <= "2020-02-01")
pre = by_state.loc[:, by_state.columns[(by_state.columns >= "2019-05-01") & (by_state.columns <= "2020-02-01")]].mean(axis=1)
peak = by_state[[pd.Timestamp("2020-04-01"), pd.Timestamp("2020-05-01")]].mean(axis=1)
apr_may_months = [pd.Timestamp("2020-04-01"), pd.Timestamp("2020-05-01")]
apr_may_rates = by_state.reindex(columns=apr_may_months)
incomplete_apr_may = apr_may_rates[apr_may_rates.isna().any(axis=1)]
peak = apr_may_rates.mean(axis=1).where(apr_may_rates.notna().all(axis=1))
jun = by_state[pd.Timestamp("2020-06-01")]
impact = pd.DataFrame({"pre_covid": pre, "apr_may_2020": peak, "jun_2020": jun})
impact["jump_pts"] = impact["apr_may_2020"] - impact["pre_covid"]
impact = impact.sort_values("jump_pts", ascending=False)
print("State impact (rate %, weighted rural+urban):")
print(impact.round(1).to_string(), "\n")
print("Excluded from the April-May comparison due to missing months:")
for state, rates in incomplete_apr_may.iterrows():
    missing = [month.strftime("%B") for month, rate in rates.items() if pd.isna(rate)]
    print(f"  {state}: missing {', '.join(missing)}")
if "Puducherry" in impact.index and pd.notna(impact.loc["Puducherry", "apr_may_2020"]):
    puducherry_rows = df.loc[
        df["state"].eq("Puducherry")
        & df["month"].between(pd.Timestamp("2020-03-01"), pd.Timestamp("2020-06-01")),
        ["month", "area", "rate", "employed"],
    ].sort_values(["month", "area"])
    print(
        f"\nPuducherry April-May average: "
        f"{impact.loc['Puducherry', 'apr_may_2020']:.1f}% "
        "(unverified source-data spike; do not generalize without validation)."
    )
    print("Puducherry source observations (March-June; reported rate %, employed):")
    print(puducherry_rows.to_string(index=False), "\n")
impact.round(2).to_csv(out / "state_covid_impact.csv")

emp = national["employed_m"]
print(f"Employed (all series): Mar-20 {emp['2020-03-01']:.1f}m -> Apr-20 {emp['2020-04-01']:.1f}m "
      f"({100*(emp['2020-04-01']/emp['2020-03-01']-1):.0f}%) -> Jun-20 {emp['2020-06-01']:.1f}m")
emp_f = national_full["employed_m"]
print(f"Employed (complete series only): Mar-20 {emp_f['2020-03-01']:.1f}m -> "
      f"Apr-20 {emp_f['2020-04-01']:.1f}m ({100*(emp_f['2020-04-01']/emp_f['2020-03-01']-1):.0f}%)")
lf = df.groupby("month")["lfpr"].mean()
print("Mean LFPR (simple mean of series):")
print(lf.round(1).to_string(), "\n")

# Pre-Covid month-to-month variation (ten observations; not a seasonality test)
pre_nat = national.loc["2019-05-01":"2020-02-01", "rate"]
print("Pre-Covid monthly variation (10 observations; not a recurring seasonality test): "
      "mean %.1f, min %.1f (%s), max %.1f (%s)" % (
    pre_nat.mean(), pre_nat.min(), pre_nat.idxmin().strftime("%b %Y"),
    pre_nat.max(), pre_nat.idxmax().strftime("%b %Y")))

# 3. Charts
BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRID,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True})
lockdown = pd.Timestamp("2020-03-25")
months = national.index

# National + rural/urban trend
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4))
a1.plot(months, by_area["rate"]["Rural"], color=BLUE, lw=2, marker="o", ms=5, label="Rural")
a1.plot(months, by_area["rate"]["Urban"], color=ORANGE, lw=2, marker="o", ms=5, label="Urban")
a1.plot(months, national["rate"], color=INK, lw=2, ls="--", label="All India")
a1.axvline(lockdown, color=MUTED, lw=1)
a1.text(lockdown - pd.Timedelta(days=6), 17,
        "national lockdown begins\n25 Mar (March is monthly data)", color=MUTED,
        fontsize=8.5, va="center", ha="right")
a1.set_ylabel("Unemployment rate (%)")
a1.set_title("Unemployment rate", loc="left", color=INK, fontsize=12)
a1.legend(frameon=False, loc="upper left", fontsize=9)
a2.plot(months, by_area["employed_m"]["Rural"], color=BLUE, lw=2, marker="o", ms=5, label="Rural")
a2.plot(months, by_area["employed_m"]["Urban"], color=ORANGE, lw=2, marker="o", ms=5, label="Urban")
a2.axvline(lockdown, color=MUTED, lw=1)
a2.set_ylabel("Estimated employed (millions)")
a2.set_title("People employed", loc="left", color=INK, fontsize=12)
a2.legend(frameon=False, loc="lower left", fontsize=9)
for a in (a1, a2):
    a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%y"))
    a.set_xticks(months[::2])
fig.tight_layout()
fig.savefig(out / "01_national_trend.png", dpi=150)
plt.close(fig)

# State dumbbell: pre-Covid vs April-May 2020
d = impact.dropna(subset=["pre_covid", "apr_may_2020"]).sort_values("apr_may_2020")
fig, ax = plt.subplots(figsize=(8, 9))
y = np.arange(len(d))
ax.hlines(y, d["pre_covid"], d["apr_may_2020"], color=GRID, lw=3, zorder=1)
ax.scatter(d["pre_covid"], y, color=BLUE, s=55, zorder=2, label="Pre-Covid average (May 2019 - Feb 2020)")
ax.scatter(d["apr_may_2020"], y, color=ORANGE, s=55, zorder=2,
           label="April–May 2020 average")
ax.set_yticks(y)
ax.set_yticklabels(d.index, color=INK)
ax.set_xlabel("Unemployment rate (%)")
ax.set_title("Unemployment rate by state: pre-Covid vs April–May 2020",
             loc="left", color=INK, fontsize=12)
ax.legend(frameon=False, loc="lower right", fontsize=9)
ax.grid(axis="y", visible=False)
coverage_note = "Not plotted (incomplete April–May data): " + "; ".join(
    f"{state} (missing {', '.join(month.strftime('%B') for month, rate in rates.items() if pd.isna(rate))})"
    for state, rates in incomplete_apr_may.iterrows()
) + "."
puducherry_note = ""
if "Puducherry" in impact.index and pd.notna(impact.loc["Puducherry", "apr_may_2020"]):
    puducherry_june = impact.loc["Puducherry", "jun_2020"]
    puducherry_note = (
        f"Puducherry's {impact.loc['Puducherry', 'apr_may_2020']:.1f}% average is an "
        f"unverified spike (June: {puducherry_june:.1f}%); do not generalize it."
    )
fig.tight_layout(rect=(0, 0.10, 1, 1))
fig.text(0.02, 0.015, coverage_note + "\n" + puducherry_note,
         fontsize=8, color=MUTED, va="bottom")
fig.savefig(out / "02_state_impact.png", dpi=150)
plt.close(fig)

# Heatmap (single-hue sequential), states ordered by peak
order = impact.sort_values("apr_may_2020", ascending=False).index
hm = by_state.loc[order]
fig, ax = plt.subplots(figsize=(10, 8))
im = ax.imshow(hm.values, aspect="auto", cmap="Blues", vmin=0, vmax=50)
ax.set_xticks(range(len(hm.columns)))
ax.set_xticklabels([m.strftime("%b\n%y") for m in hm.columns], fontsize=8)
ax.set_yticks(range(len(hm.index)))
ax.set_yticklabels(hm.index, fontsize=9, color=INK)
ax.grid(False)
for s in ax.spines.values():
    s.set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=0.6, pad=0.02)
cb.set_label("Unemployment rate (%); values above 50% use the 50% cap", color=MUTED)
ax.set_title("Monthly unemployment rate by state (blank = no data; color capped at 50%)", loc="left",
             color=INK, fontsize=12)
fig.tight_layout()
fig.savefig(out / "03_state_heatmap.png", dpi=150)
plt.close(fig)

# Pre-Covid month-to-month variation (ten observations)
fig, ax = plt.subplots(figsize=(8, 3.8))
pn = national.loc["2019-05-01":"2020-02-01", "rate"]
ax.bar(range(len(pn)), pn.values, color=BLUE, width=0.6)
ax.set_xticks(range(len(pn)))
ax.set_xticklabels([m.strftime("%b\n%y") for m in pn.index])
ax.set_ylim(0, max(pn.max() * 1.25, 10))
for i, v in enumerate(pn.values):
    ax.text(i, v + 0.2, f"{v:.1f}", ha="center", fontsize=9, color=INK)
ax.set_ylabel("Unemployment rate (%)")
ax.set_title("Pre-Covid monthly variation (10 months)", loc="left", color=INK, fontsize=12)
ax.grid(axis="x", visible=False)
fig.tight_layout()
fig.savefig(out / "04_precovid_months.png", dpi=150)
plt.close(fig)
print("Charts saved to", out)
