# FINAL_REPLACE_ORIGINAL_CORRECTED.md

Corrections made while assembling `01_Manuscript_Q1_US_Renewable_Transitions_SUBMISSION_READY.docx`
from the prior FINAL manuscript. Only actual, substantive changes are listed; sections with no
correction are omitted.

---

### Section 6.6 — Robustness and Sensitivity (opening sentence)

**Original:** "The solar and hydro results are stable across every alternative specification and
inference procedure applied."

→

**Corrected:** "The hydro association is stable in sign, magnitude, and statistical significance
across every alternative specification and inference procedure applied. The solar association is
stable in sign throughout but is more sensitive to specification and inference procedure: it is
significant under the primary state-clustered specification, the lagged-income specification, and
most shock-window exclusions, but loses statistical significance — while retaining its positive sign
— under first differencing, and is only marginally significant under the 800-replication wild-cluster
bootstrap."

*Reason:* the first-difference solar estimate (β = 2.93, p = 0.26) is not significant, and at the
higher (800-rep) bootstrap replication count run for this assembly, solar's bootstrap p-value is 0.054
— not significant at conventional 5-percent level. The prior claim of uniform stability was inaccurate
for solar specifically; hydro's stability claim is accurate and retained.

---

### Abstract — bootstrap and solar/hydro robustness language

**Original:** "...both robust to first-differencing, lagged specifications, leave-one-state-out
resampling across all 50 states, and shock-window exclusions" (400-replication bootstrap not
distinguished by outcome).

→

**Corrected:** "The hydro association remains negative and significant across every alternative
specification and inference procedure applied, including first differences, a one-year lag,
leave-one-state-out resampling across all 50 states, and an 800-replication wild-cluster bootstrap
(bootstrap p < 0.001). The solar association is positive throughout but is more sensitive to
specification: it is significant under the primary state-clustered and lagged specifications and
marginal under an 800-replication wild-cluster bootstrap (p = 0.054), and loses statistical
significance, while retaining its sign, under first differencing."

*Reason:* matches the corrected Section 6.6 language and the updated 800-rep bootstrap results;
previously the abstract implied uniform robustness for both coefficients.

---

### Section 6.6 — wild-cluster bootstrap paragraph, replication count and results

**Original:** "...a wild-cluster (Rademacher) bootstrap with 400 replications... bootstrap p = 0.043
for solar (asymptotic p = 0.041) and bootstrap p < 0.001 for hydro..."

→

**Corrected:** "...a wild-cluster (Rademacher) bootstrap with 800 replications... bootstrap p = 0.054
for solar (asymptotic p = 0.041) and bootstrap p < 0.001 for hydro..."

*Reason:* the bootstrap was rerun at 800 replications (up from 400) as part of this assembly pass; the
higher replication count moved the solar bootstrap p-value from 0.0425 to 0.054, a materially different
conclusion (crossing the 5-percent threshold) that had to be reflected accurately rather than left at
the old, more favorable number.

---

### Section 5 — cross-sectional-dependence claim about the bootstrap

**Original (implicit framing in prior draft):** language that could be read as treating the wild-cluster
bootstrap as addressing cross-sectional dependence broadly.

→

**Corrected:** "...a wild-cluster (Rademacher) bootstrap with 800 replications per headline coefficient,
resampling at the state level under the null and reporting bootstrap-based p-values alongside asymptotic
state-clustered p-values — the bootstrap addresses cluster-size and asymptotic-distribution concerns
specific to few-cluster inference, but does not by itself correct for cross-sectional dependence in the
underlying residuals, which is assessed separately..."

*Reason:* the editorial brief specifically flagged this claim as too broad; the corrected sentence states
exactly what the bootstrap does and does not address, and points to the separate Pesaran CD test as the
actual cross-sectional-dependence check.

---

### Section 6.6 — Pesaran CD paragraph, closing sentence

**Original:** general statement that the bootstrap corroborating the headline results meant dependence
"does not appear to be driving" the findings, without a caveat on precision.

→

**Corrected:** "Residual cross-sectional dependence of this kind is a genuine limitation for precise
inference on the technology-specific coefficients, and is not resolved by the wild-cluster bootstrap;
it is disclosed here as a caveat on the precision, rather than the sign, of the solar and hydro
associations (Section 9)."

*Reason:* avoids overclaiming that the bootstrap "proves" dependence is irrelevant; distinguishes
precision from sign as the brief requested.

---

### Table/figure identity — Table 6

**Original state (prior FINAL.docx):** Table 6 was referenced in prose for both "dynamic persistence"
and, separately, for the general robustness battery, without a single physically consolidated table
carrying clearly separated panels.

→

**Corrected:** One physical Table 6 ("Robustness and Persistence") with seven lettered panels
(A. Lagged-Income Specifications; B. First-Difference Specifications; C. Dynamic Persistence;
D. Wild-Cluster Bootstrap; E. Shock-Window Exclusions; F. Hydro-Dependence Exclusions; G. Pesaran
Cross-Sectional-Dependence Test), inserted once in Section 6.6, with Section 6.4 citing only Panel C
by name rather than implying a separate Table 6.

*Reason:* directly resolves the "Table 6 identity conflict" flagged in the editorial brief.

---

### Figure 2 — integration

**Original state:** Figure 2 existed as a standalone PNG file with comparatively thin manuscript
integration relative to Figures 1, 3, 4, and 5.

→

**Corrected:** Figure 2 is now physically inserted in Section 6.1 immediately after its introducing
sentence, captioned ("Figure 2. State Renewable Transitions, 2016–2024"), with a four-line panel note
and a five-sentence interpretive paragraph following it, matching the treatment given to every other
figure.

*Reason:* directly resolves the "Fix Figure 2" instruction in the editorial brief.

---

### Table 1 — Source column (data bug, not a wording correction)

**Original (first build of this assembly pass, caught before delivery):** the "Source" column in
Table 1 was misaligned by one row due to a pandas column-mapping order bug, causing income-per-capita
rows to display "EIA" instead of "BEA Regional Economic Accounts."

→

**Corrected:** column mapping fixed and re-verified visually against the rendered PDF; all eight rows
now show the correct source.

*Reason:* caught during the mandatory render-and-inspect cycle for this assembly pass, not present in
the reader-facing prose of the prior FINAL.docx (which did not contain a physical table at all).

---

### Equation formatting

**Original (prior FINAL.docx, plain text):** "ΔY_it = α + βY_i,t−1 + λ_t + ε_it" rendered with symbols
out of visual order in Word's default text flow.

→

**Corrected:** Both equations (beta convergence; two-way fixed-effects model) are now centered,
italicized display lines using consistent Unicode/Cambria Math formatting:
"Δ ln(Yᵢₜ) = α + β ln(Yᵢ,ₜ₋₁) + λₜ + εᵢₜ" and "REᵢₜ = β · ln(Income per capita)ᵢₜ + αᵢ + λₜ + εᵢₜ".

*Reason:* directly resolves the "Fix equation formatting" instruction.
