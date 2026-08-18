"""
02_analysis_full.py
Economic Capacity, Energy Persistence, and Technology Heterogeneity
in U.S. State Renewable Transitions

Reproduces: data audit, convergence analysis (sigma/beta), TWFE panel models,
technology heterogeneity, persistence, first differences, lagged models,
leave-one-state-out, shock exclusions, hydro-dependence robustness,
descriptive tables, and all figures.

Input : USA_Q1_PANEL_WITH_POLICY_GENERATION_2016_2024.xlsx
Author: analysis generated for Rana Zain ul Abidin, Qilu Institute of Technology
"""

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import statsmodels.api as sm
from linearmodels.panel import PanelOLS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import warnings, json, os
warnings.filterwarnings("ignore")

np.random.seed(42)
IN_FILE = "USA_Q1_PANEL_WITH_POLICY_GENERATION_2016_2024.xlsx"
OUT_XLSX = "03_All_Regression_Results_FINAL.xlsx"
FIG_DIR = "figures"
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 300
})

results_sheets = {}

# ---------------------------------------------------------------------------
# STEP 1: LOAD + AUDIT
# ---------------------------------------------------------------------------
df = pd.read_excel(IN_FILE, sheet_name="Master_Data")
df = df.sort_values(["state_fips", "year"]).reset_index(drop=True)

assert df.duplicated(subset=["state_fips", "year"]).sum() == 0, "duplicate state-years"
assert df.state.nunique() == 50 and set(df.year.unique()) == set(range(2016, 2025))

# Flag invalid constructed shares (>100%) — exclude fossil_energy_share_pct
invalid_vars = []
if (df["fossil_energy_share_pct"] > 100).any():
    invalid_vars.append(("fossil_energy_share_pct",
        "max=%.1f%% — exceeds 100%%, internally inconsistent with renewable_energy_share_pct "
        "(these two should sum to <=100 on a consumption basis but do not); excluded from analysis." %
        df["fossil_energy_share_pct"].max()))

audit_rows = []
for c in df.columns:
    if c in ("state", "state_abbr"):
        continue
    s = df[c]
    audit_rows.append(dict(
        variable=c, N=s.notna().sum(), missing=s.isna().sum(),
        mean=s.mean() if pd.api.types.is_numeric_dtype(s) else np.nan,
        sd=s.std() if pd.api.types.is_numeric_dtype(s) else np.nan,
        min=s.min() if pd.api.types.is_numeric_dtype(s) else np.nan,
        max=s.max() if pd.api.types.is_numeric_dtype(s) else np.nan,
        flag="EXCLUDED - share exceeds 100%" if c == "fossil_energy_share_pct" else ""
    ))
audit_df = pd.DataFrame(audit_rows)
results_sheets["Data_Audit"] = audit_df

# ---------------------------------------------------------------------------
# STEP 2: DESCRIPTIVES
# ---------------------------------------------------------------------------
desc_vars = ["ln_income_pc", "renewable_energy_share_pct", "renewable_generation_share_pct",
             "solar_generation_share_pct", "wind_generation_share_pct", "hydro_generation_share_pct",
             "geothermal_generation_share_pct", "biomass_generation_share_pct"]
desc = df[desc_vars].describe(percentiles=[.25, .5, .75]).T
desc["N"] = df[desc_vars].notna().sum()
results_sheets["Descriptives"] = desc.reset_index().rename(columns={"index": "variable"})

results_sheets["Correlations"] = df[desc_vars].corr().reset_index().rename(columns={"index": "variable"})

# ---------------------------------------------------------------------------
# STEP 3: SIGMA CONVERGENCE
# ---------------------------------------------------------------------------
def sigma_stats(frame, var):
    g = frame.groupby("year")[var]
    cv = g.std() / g.mean()
    iqr = g.quantile(.75) - g.quantile(.25)
    return pd.DataFrame({"cv": cv, "iqr": iqr}).reset_index()

sigma_vars = {
    "income_pc": "personal_income_per_capita",
    "ren_consumption_share": "renewable_energy_share_pct",
    "ren_generation_share": "renewable_generation_share_pct",
    "solar_share": "solar_generation_share_pct",
    "wind_share": "wind_generation_share_pct",
    "hydro_share": "hydro_generation_share_pct",
}
sigma_out = []
for label, col in sigma_vars.items():
    s = sigma_stats(df, col)
    s["variable"] = label
    sigma_out.append(s)
sigma_df = pd.concat(sigma_out, ignore_index=True)
results_sheets["Sigma_Convergence"] = sigma_df

# Figure 1: sigma convergence, 4 panels
fig, axes = plt.subplots(2, 2, figsize=(9, 7))
panel_map = [
    ("A. Income per capita (CV)", "income_pc", axes[0,0]),
    ("B. Renewable consumption share (CV)", "ren_consumption_share", axes[0,1]),
    ("C. Renewable generation share (CV)", "ren_generation_share", axes[1,0]),
]
for title, key, ax in panel_map:
    sub = sigma_df[sigma_df.variable == key]
    ax.plot(sub.year, sub.cv, marker="o", color="black")
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("Year"); ax.set_ylabel("Coefficient of variation")
axD = axes[1,1]
for key, style in zip(["solar_share", "wind_share", "hydro_share"], ["-o", "-s", "-^"]):
    sub = sigma_df[sigma_df.variable == key]
    axD.plot(sub.year, sub.cv, style, label=key.replace("_share",""), ms=4)
axD.set_title("D. Technology-specific dispersion (CV)", fontsize=9)
axD.set_xlabel("Year"); axD.set_ylabel("Coefficient of variation"); axD.legend(fontsize=7)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/Figure_1_Convergence.png", dpi=300, bbox_inches="tight")
plt.savefig(f"{FIG_DIR}/Figure_1_Convergence.pdf", bbox_inches="tight")
plt.close()

# ---------------------------------------------------------------------------
# STEP 4: BETA CONVERGENCE  Δln(Y_it) = a + b ln(Y_i,t-1) + year FE
# ---------------------------------------------------------------------------
def beta_convergence(frame, var, log=True, label=""):
    d = frame[["state_fips", "year", var]].copy()
    d = d.sort_values(["state_fips", "year"])
    if log:
        d["y"] = np.log(d[var].replace(0, np.nan))
    else:
        d["y"] = d[var]
    d["y_lag"] = d.groupby("state_fips")["y"].shift(1)
    d["dy"] = d["y"] - d["y_lag"]
    d = d.dropna(subset=["dy", "y_lag"])
    d["year"] = d["year"].astype(str)
    mod = smf.ols("dy ~ y_lag + C(year)", data=d).fit(
        cov_type="cluster", cov_kwds={"groups": frame.loc[d.index, "state_fips"]}
    )
    return dict(variable=label, beta=mod.params["y_lag"], se=mod.bse["y_lag"],
                p=mod.pvalues["y_lag"], n=int(mod.nobs), r2=mod.rsquared,
                converging=mod.params["y_lag"] < 0)

beta_targets = [
    ("personal_income_per_capita", True, "Income per capita"),
    ("renewable_energy_share_pct", False, "Renewable consumption share"),
    ("renewable_generation_share_pct", False, "Renewable generation share"),
    ("solar_generation_share_pct", False, "Solar generation share"),
    ("wind_generation_share_pct", False, "Wind generation share"),
    ("hydro_generation_share_pct", False, "Hydro generation share"),
]
beta_rows = [beta_convergence(df, v, log, lbl) for v, log, lbl in beta_targets]
beta_df = pd.DataFrame(beta_rows)
results_sheets["Beta_Convergence"] = beta_df

# ---------------------------------------------------------------------------
# STEP 5: MAIN TWFE PANEL MODELS
# ---------------------------------------------------------------------------
panel = df.set_index(["state_fips", "year"])
outcomes = {
    "renewable_energy_share_pct": "Renewable consumption share (%)",
    "renewable_generation_share_pct": "Renewable generation share (%)",
    "solar_generation_share_pct": "Solar generation share (%)",
    "wind_generation_share_pct": "Wind generation share (%)",
    "hydro_generation_share_pct": "Hydro generation share (%)",
    "geothermal_generation_share_pct": "Geothermal generation share (%)",
    "biomass_generation_share_pct": "Biomass generation share (%)",
}

twfe_results = {}
twfe_rows = []
dk_rows = []
for var, label in outcomes.items():
    y = panel[var]
    X = sm.add_constant(panel[["ln_income_pc"]])
    mod = PanelOLS(y, X, entity_effects=True, time_effects=True, drop_absorbed=True)
    res = mod.fit(cov_type="clustered", cluster_entity=True)
    twfe_results[var] = res
    twfe_rows.append(dict(
        outcome=label, coef=res.params["ln_income_pc"], se=res.std_errors["ln_income_pc"],
        t=res.tstats["ln_income_pc"], p=res.pvalues["ln_income_pc"],
        ci_low=res.conf_int().loc["ln_income_pc", "lower"], ci_high=res.conf_int().loc["ln_income_pc", "upper"],
        n=res.nobs, n_states=df.state_fips.nunique(), within_r2=res.rsquared_within
    ))
    # Driscoll-Kraay sensitivity (sensitivity only; T=9 so treated as secondary to state-clustered)
    res_dk = mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=3)
    dk_rows.append(dict(
        outcome=label, coef=res_dk.params["ln_income_pc"], se_dk=res_dk.std_errors["ln_income_pc"],
        p_dk=res_dk.pvalues["ln_income_pc"], se_cluster=res.std_errors["ln_income_pc"],
        p_cluster=res.pvalues["ln_income_pc"]
    ))
twfe_df = pd.DataFrame(twfe_rows)
dk_df = pd.DataFrame(dk_rows)
results_sheets["TWFE"] = twfe_df
results_sheets["Driscoll_Kraay"] = dk_df

# Figure 3: technology heterogeneity coefficient plot
fig, ax = plt.subplots(figsize=(7, 5))
plot_df = twfe_df.iloc[::-1]
ax.errorbar(plot_df.coef, range(len(plot_df)),
            xerr=[plot_df.coef - plot_df.ci_low, plot_df.ci_high - plot_df.coef],
            fmt="o", color="black", ecolor="gray", capsize=3)
ax.axvline(0, ls="--", color="red", lw=1)
ax.set_yticks(range(len(plot_df))); ax.set_yticklabels(plot_df.outcome)
ax.set_xlabel("Coefficient on ln(income per capita)")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/Figure_3_Technology_Heterogeneity.png", dpi=300, bbox_inches="tight", pad_inches=0.3)
plt.savefig(f"{FIG_DIR}/Figure_3_Technology_Heterogeneity.pdf", bbox_inches="tight", pad_inches=0.3)
plt.close()

# ---------------------------------------------------------------------------
# STEP 6: FIRST DIFFERENCES
# ---------------------------------------------------------------------------
fd_rows = []
d = df.sort_values(["state_fips", "year"]).copy()
d["d_ln_income_pc"] = d.groupby("state_fips")["ln_income_pc"].diff()
d["year_s"] = d["year"].astype(str)
for var, label in outcomes.items():
    d[f"d_{var}"] = d.groupby("state_fips")[var].diff()
    sub = d.dropna(subset=[f"d_{var}", "d_ln_income_pc"])
    mod = smf.ols(f"d_{var} ~ d_ln_income_pc + C(year_s)", data=sub).fit(
        cov_type="cluster", cov_kwds={"groups": sub["state_fips"]})
    fd_rows.append(dict(outcome=label, coef=mod.params["d_ln_income_pc"],
                         se=mod.bse["d_ln_income_pc"], p=mod.pvalues["d_ln_income_pc"], n=int(mod.nobs)))
fd_df = pd.DataFrame(fd_rows)
results_sheets["First_Differences"] = fd_df

# ---------------------------------------------------------------------------
# STEP 7: LAGGED INCOME MODEL
# ---------------------------------------------------------------------------
d["ln_income_pc_lag"] = d.groupby("state_fips")["ln_income_pc"].shift(1)
lag_rows = []
for var, label in outcomes.items():
    dl = d.dropna(subset=["ln_income_pc_lag", var])
    dp = dl.set_index(["state_fips", "year"])
    y = dp[var]; X = sm.add_constant(dp[["ln_income_pc_lag"]])
    res = PanelOLS(y, X, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
        cov_type="clustered", cluster_entity=True)
    lag_rows.append(dict(outcome=label, coef=res.params["ln_income_pc_lag"],
                          se=res.std_errors["ln_income_pc_lag"], p=res.pvalues["ln_income_pc_lag"],
                          n=res.nobs))
lag_df = pd.DataFrame(lag_rows)
results_sheets["Lagged_Models"] = lag_df

# ---------------------------------------------------------------------------
# STEP 8: PERSISTENCE (dynamic FE, Nickell-biased, reported as descriptive)
# ---------------------------------------------------------------------------
pers_rows = []
for var, label in outcomes.items():
    d[f"{var}_lag"] = d.groupby("state_fips")[var].shift(1)
    dl = d.dropna(subset=[f"{var}_lag", var, "ln_income_pc"])
    dp = dl.set_index(["state_fips", "year"])
    y = dp[var]; X = sm.add_constant(dp[[f"{var}_lag", "ln_income_pc"]])
    res = PanelOLS(y, X, entity_effects=False, time_effects=True, drop_absorbed=True).fit(
        cov_type="clustered", cluster_entity=True)
    pers_rows.append(dict(outcome=label, rho=res.params[f"{var}_lag"], rho_se=res.std_errors[f"{var}_lag"],
                           beta_income=res.params["ln_income_pc"], beta_se=res.std_errors["ln_income_pc"], n=res.nobs))
pers_df = pd.DataFrame(pers_rows)
results_sheets["Persistence"] = pers_df

# Figure 4: path dependence (lag vs current), 4 panels
fig, axes = plt.subplots(2, 2, figsize=(9, 7))
panels4 = [("A. Renewable consumption", "renewable_energy_share_pct"),
           ("B. Renewable generation", "renewable_generation_share_pct"),
           ("C. Solar generation", "solar_generation_share_pct"),
           ("D. Hydro generation", "hydro_generation_share_pct")]
for (title, var), ax in zip(panels4, axes.flat):
    sub = d.dropna(subset=[f"{var}_lag", var])
    ax.scatter(sub[f"{var}_lag"], sub[var], s=8, alpha=0.4, color="black")
    z = np.polyfit(sub[f"{var}_lag"], sub[var], 1)
    xs = np.linspace(sub[f"{var}_lag"].min(), sub[f"{var}_lag"].max(), 50)
    ax.plot(xs, np.polyval(z, xs), color="red", lw=1.5)
    ax.set_title(title, fontsize=9); ax.set_xlabel("t-1 (%)"); ax.set_ylabel("t (%)")
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/Figure_4_Path_Dependence.png", dpi=300, bbox_inches="tight")
plt.savefig(f"{FIG_DIR}/Figure_4_Path_Dependence.pdf", bbox_inches="tight")
plt.close()

# ---------------------------------------------------------------------------
# STEP 8b: WILD-CLUSTER BOOTSTRAP (Rademacher weights, state clusters, restricted-model residuals)
# ---------------------------------------------------------------------------
def wild_cluster_bootstrap(frame, var, reps=4999, seed=42):
    rng = np.random.default_rng(seed)
    d = frame.dropna(subset=[var, "ln_income_pc"]).copy()
    dp = d.set_index(["state_fips", "year"])
    y = dp[var]; X = sm.add_constant(dp[["ln_income_pc"]])
    full = PanelOLS(y, X, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
        cov_type="clustered", cluster_entity=True)
    beta_hat = full.params["ln_income_pc"]
    t_hat = full.tstats["ln_income_pc"]

    const_only = sm.add_constant(pd.DataFrame(index=dp.index))
    restricted = PanelOLS(y, const_only, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
        cov_type="clustered", cluster_entity=True)
    resid = restricted.resids.values.flatten()
    fitted = restricted.fitted_values.values.flatten()

    states = d["state_fips"].values
    unique_states = np.unique(states)
    t_boot = np.empty(reps)
    for b in range(reps):
        w_map = dict(zip(unique_states, rng.choice([-1, 1], size=len(unique_states))))
        w_full = np.array([w_map[s] for s in states])
        y_star = fitted + resid * w_full
        dboot = dp.copy()
        dboot[var] = y_star
        try:
            res_b = PanelOLS(dboot[var], X, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
                cov_type="clustered", cluster_entity=True)
            t_boot[b] = res_b.tstats["ln_income_pc"]
        except Exception:
            t_boot[b] = np.nan
    t_boot = t_boot[~np.isnan(t_boot)]
    p_boot = float((np.abs(t_boot) >= np.abs(t_hat)).mean())
    ci_lo, ci_hi = np.percentile(t_boot, [2.5, 97.5])
    return dict(coef=beta_hat, t_stat=t_hat, p_wild_bootstrap=p_boot,
                t_ci_low=ci_lo, t_ci_high=ci_hi, n_reps=len(t_boot))

wild_targets = ["renewable_energy_share_pct", "renewable_generation_share_pct",
                "solar_generation_share_pct", "wind_generation_share_pct", "hydro_generation_share_pct"]
wild_rows = []
for var in wild_targets:
    r = wild_cluster_bootstrap(df, var, reps=int(os.environ.get("WCB_REPS", 999)), seed=42)
    r["outcome"] = outcomes[var]
    wild_rows.append(r)
wild_df = pd.DataFrame(wild_rows)[["outcome", "coef", "t_stat", "p_wild_bootstrap", "t_ci_low", "t_ci_high", "n_reps"]]
results_sheets["Wild_Bootstrap"] = wild_df

# ---------------------------------------------------------------------------
# STEP 9: LEAVE-ONE-STATE-OUT (aggregate consumption, generation, solar, hydro)
# ---------------------------------------------------------------------------
loo_targets = ["renewable_energy_share_pct", "renewable_generation_share_pct",
               "solar_generation_share_pct", "hydro_generation_share_pct"]
loo_all = []
for var in loo_targets:
    for st in df.state_fips.unique():
        sub = df[df.state_fips != st].set_index(["state_fips", "year"])
        y = sub[var]; X = sm.add_constant(sub[["ln_income_pc"]])
        try:
            res = PanelOLS(y, X, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
                cov_type="clustered", cluster_entity=True)
            loo_all.append(dict(outcome=var, excluded_state=st, coef=res.params["ln_income_pc"],
                                 p=res.pvalues["ln_income_pc"]))
        except Exception:
            pass
loo_df = pd.DataFrame(loo_all)
loo_summary = loo_df.groupby("outcome").agg(
    min_coef=("coef", "min"), max_coef=("coef", "max"), median_coef=("coef", "median"),
    n_sig05=("p", lambda p: (p < 0.05).sum()), n_states=("coef", "count"),
    sign_changes=("coef", lambda c: int((np.sign(c) != np.sign(c.median())).sum()))
).reset_index()
results_sheets["Leave_One_Out"] = loo_summary
results_sheets["Leave_One_Out_Full"] = loo_df

# Figure 5: robustness landscape
fig, axes = plt.subplots(2, 2, figsize=(9, 7))
loo_labels = {"renewable_energy_share_pct": "A. Consumption share (LOO)",
              "renewable_generation_share_pct": "B. Generation share (LOO)",
              "solar_generation_share_pct": "C. Solar share (LOO)",
              "hydro_generation_share_pct": "D. Hydro share (LOO)"}
for (var, title), ax in zip(loo_labels.items(), axes.flat):
    sub = loo_df[loo_df.outcome == var]
    ax.hist(sub.coef, bins=15, color="lightgray", edgecolor="black")
    ax.axvline(twfe_df.loc[twfe_df.outcome == outcomes[var], "coef"].values[0], color="red", lw=1.5, label="Full-sample coef.")
    ax.set_title(title, fontsize=9); ax.set_xlabel("Coefficient"); ax.set_ylabel("Count")
    ax.legend(fontsize=6)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/Figure_5_Robustness.png", dpi=300, bbox_inches="tight")
plt.savefig(f"{FIG_DIR}/Figure_5_Robustness.pdf", bbox_inches="tight")
plt.close()

# ---------------------------------------------------------------------------
# STEP 10: SHOCK EXCLUSIONS (2020, 2020-21, 2022, 2020-22)
# ---------------------------------------------------------------------------
shock_windows = {"excl_2020": [2020], "excl_2020_2021": [2020, 2021],
                  "excl_2022": [2022], "excl_2020_2022": [2020, 2021, 2022]}
shock_rows = []
for name, yrs in shock_windows.items():
    sub = df[~df.year.isin(yrs)].set_index(["state_fips", "year"])
    for var, label in outcomes.items():
        y = sub[var]; X = sm.add_constant(sub[["ln_income_pc"]])
        res = PanelOLS(y, X, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
            cov_type="clustered", cluster_entity=True)
        shock_rows.append(dict(exclusion=name, outcome=label, coef=res.params["ln_income_pc"],
                                se=res.std_errors["ln_income_pc"], p=res.pvalues["ln_income_pc"], n=res.nobs))
shock_df = pd.DataFrame(shock_rows)
results_sheets["Shock_Exclusions"] = shock_df

# ---------------------------------------------------------------------------
# STEP 11: HYDRO-DEPENDENCE ROBUSTNESS (objective: 2016 hydro share)
# ---------------------------------------------------------------------------
base_hydro = df[df.year == 2016][["state_fips", "hydro_generation_share_pct"]].rename(
    columns={"hydro_generation_share_pct": "hydro_2016"})
dh = df.merge(base_hydro, on="state_fips")
hydro_rows = []
for pct, name in [(90, "excl_top_decile"), (75, "excl_top_quartile")]:
    thresh = dh["hydro_2016"].quantile(pct / 100)
    sub = dh[dh["hydro_2016"] < thresh].set_index(["state_fips", "year"])
    y = sub["renewable_generation_share_pct"]; X = sm.add_constant(sub[["ln_income_pc"]])
    res = PanelOLS(y, X, entity_effects=True, time_effects=True, drop_absorbed=True).fit(
        cov_type="clustered", cluster_entity=True)
    hydro_rows.append(dict(exclusion=name, outcome="Renewable generation share (%)",
                            coef=res.params["ln_income_pc"], se=res.std_errors["ln_income_pc"],
                            p=res.pvalues["ln_income_pc"], n=res.nobs,
                            n_states=sub.index.get_level_values(0).nunique()))
hydro_df = pd.DataFrame(hydro_rows)
results_sheets["Hydro_Robustness"] = hydro_df

# ---------------------------------------------------------------------------
# STEP 12: CROSS-SECTIONAL DEPENDENCE — Pesaran (2004) CD TEST
# ---------------------------------------------------------------------------
def pesaran_cd_test(resid_series):
    """Pesaran (2004) CD test. resid_series: MultiIndex (entity, time) Series of residuals."""
    wide = resid_series.unstack(level=0)  # time x entity
    N = wide.shape[1]
    corr = wide.corr()
    T_i = wide.notna().sum()
    num = 0.0
    denom_pairs = 0
    for i in range(N):
        for j in range(i + 1, N):
            ci, cj = corr.columns[i], corr.columns[j]
            rho_ij = corr.iloc[i, j]
            Tij = min(T_i[ci], T_i[cj])
            num += np.sqrt(Tij) * rho_ij
            denom_pairs += 1
    cd_stat = np.sqrt(2 / (N * (N - 1))) * num
    from scipy.stats import norm
    p_value = 2 * (1 - norm.cdf(abs(cd_stat)))
    avg_corr = num_simple = (corr.values.sum() - N) / (N * (N - 1))
    return cd_stat, p_value, avg_corr, N

cd_rows = []
for var, label in outcomes.items():
    cd_stat, p_val, avg_corr, n_units = pesaran_cd_test(twfe_results[var].resids)
    cd_rows.append(dict(outcome=label, pesaran_cd_stat=cd_stat, p_value=p_val,
                         avg_pairwise_corr=avg_corr, n_states=n_units))
cd_df = pd.DataFrame(cd_rows)
results_sheets["CSD_Diagnostic"] = cd_df

# ---------------------------------------------------------------------------
# FINAL COEFFICIENTS SUMMARY
# ---------------------------------------------------------------------------
results_sheets["Final_Coefficients"] = twfe_df.copy()

# Figure 2: geography of transition (ranked bar, since no shapefile available)
fig, axes = plt.subplots(2, 2, figsize=(13, 12))
d16 = df[df.year == 2016].sort_values("renewable_generation_share_pct")
d24 = df[df.year == 2024].sort_values("renewable_generation_share_pct")
axes[0,0].barh(d16.state_abbr, d16.renewable_generation_share_pct, color="gray")
axes[0,0].set_title("A. Renewable generation share, 2016", fontsize=11)
axes[0,0].tick_params(labelsize=7)
axes[0,1].barh(d24.state_abbr, d24.renewable_generation_share_pct, color="black")
axes[0,1].set_title("B. Renewable generation share, 2024", fontsize=11)
axes[0,1].tick_params(labelsize=7)
chg = df[df.year.isin([2016, 2024])].pivot(index="state_abbr", columns="year", values="renewable_generation_share_pct")
chg["change"] = chg[2024] - chg[2016]
chg = chg.sort_values("change")
axes[1,0].barh(chg.index, chg["change"], color="darkgray")
axes[1,0].set_title("C. Change in renewable generation share, 2016-2024 (pp)", fontsize=11)
axes[1,0].tick_params(labelsize=7)
dom = df[df.year == 2024][["state_abbr","solar_generation_share_pct","wind_generation_share_pct",
                             "hydro_generation_share_pct","geothermal_generation_share_pct","biomass_generation_share_pct"]]
dom = dom.set_index("state_abbr")
dom_tech = dom.idxmax(axis=1).str.replace("_generation_share_pct","")
counts = dom_tech.value_counts()
axes[1,1].bar(counts.index, counts.values, color="dimgray")
axes[1,1].set_title("D. Dominant renewable technology by state, 2024", fontsize=11)
axes[1,1].tick_params(labelsize=10)
plt.tight_layout()
plt.savefig(f"{FIG_DIR}/Figure_2_State_Transitions.png", dpi=300, bbox_inches="tight")
plt.savefig(f"{FIG_DIR}/Figure_2_State_Transitions.pdf", bbox_inches="tight")
plt.close()

# ---------------------------------------------------------------------------
# WRITE RESULTS WORKBOOK
# ---------------------------------------------------------------------------
with pd.ExcelWriter(OUT_XLSX, engine="openpyxl") as writer:
    for name, sdf in results_sheets.items():
        sdf.to_excel(writer, sheet_name=name[:31], index=False)

with open("audit_log.json", "w") as f:
    json.dump({"invalid_vars": invalid_vars, "n_obs": len(df), "n_states": df.state.nunique(),
               "years": [int(y) for y in sorted(df.year.unique())]}, f, indent=2)

print("DONE")
print("Invalid vars:", invalid_vars)
print(twfe_df.to_string())
