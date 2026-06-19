# EDA Research Brief — Algerian IT Job Market

**Project:** Job Market Intelligence Dashboard
**Audience:** Undergraduate computer-science defense jury (technical readers; expect questions on methodology, statistical rigor, and reproducibility).
**Deliverable:** A single executable Jupyter notebook (`EDA_algerian_it_jobs.ipynb`) plus the figures and intermediate tables it produces.
**Scope:** Full pipeline — descriptive → inferential → unsupervised → predictive. Skills, geography, and roles given equal weight.

---

## 1. Dataset Reality (read this before writing a single cell)

The pipeline integrates **three scraped sources** with very different shapes. The EDA must NEVER aggregate naively across sources — bias is structural, not statistical noise.

| Source | Rows | Geography | Date range | Content depth | Language mix |
|---|---|---|---|---|---|
| `emploitic_data.json` | 205 | **none** (`wilaya="N/A"` for all) | 2 days only (2026-03-18 to 2026-03-19) | ~2,200 chars/post | 80% French, 18% English, 1% Arabic |
| `cs_jobs_algeria.json` → telegram | 1,419 | none | 2020-11 to 2026-04 | ~98 chars (TRUNCATED) — structured `Job title:/Company:/Technologies:` | Mixed |
| `cs_jobs_algeria.json` → ouedkniss | 474 | city + region | 2020-11 to 2026-04 | ~200 chars | French/Arabic |
| `linkedin_jobs.csv` | 54 | wilaya (Algiers, Setif, Oran...) | varies | full descriptions | English |

**Total after dedup:** ~2,150 IT-related job posts.

### Known data quality issues — the EDA must surface and address each:

1. **Geographic coverage is partial.** Only ~528 of 2,150 rows have wilaya/city. Geographic analyses must clearly label this subsample, not the full corpus.
2. **Temporal coverage is uneven.** emploitic = 2-day snapshot; ouedkniss/telegram = 5+ years. Time-series analysis is meaningful only for the cs_jobs subset.
3. **Telegram titles are truncated** at ~98 characters mid-skills-list. Skill counts from telegram systematically under-represent the long tail.
4. **No salary data exists in any source.** Do not attempt compensation analysis.
5. **Non-IT noise leaks in** (e.g., `Promoteur Des Ventes` from emploitic, `Développeur commercial` from ouedkniss). Filter via `is_it_role` flag from the skill extractor before any "IT market" claim.
6. **Multi-language corpus.** French dominates (~50%), then Arabic (~15%), then English (~10%), rest mixed. NLP steps must be language-aware.
7. **Duplicates exist** — 10 in emploitic, 79 in cs_jobs by (title, company). Deduplicate on (normalized title, company, URL host) before counting.

---

## 2. Mandatory Analyses (the 11-section spine)

Each section must produce: (a) at least one chart, (b) a quantitative table, (c) a 3–5-sentence interpretation in markdown. Defense-quality EDAs never leave a chart without commentary.

### S1. Project framing & data loading
Brief context (one paragraph: what is the Algerian IT job market, why study it, what question this dashboard answers). Load all three sources into a single normalized `DataFrame` with the unified schema from the design (`job_id`, `job_title`, `company`, `wilaya`, `source`, `posted_date`, `raw_description`, plus extracted fields). Print row counts per source.

### S2. Data quality assessment
For every column: missingness rate, cardinality, type. Heatmap of missingness × source. Duplicate detection report. Language detection on every description. Length distribution of descriptions per source (boxplot). End with a "data caveats" markdown cell that the jury can quote — this is what separates an honest analysis from cherry-picking.

### S3. Univariate descriptive overview
For the corpus as a whole and broken down by source:
- Source mix (donut chart)
- Contract type breakdown (`CDI`, `CDD`, `Stage`, `Freelance`, `unknown`)
- Work mode (`onsite`, `hybrid`, `remote`, `unknown`) with confidence intervals — remote work in Algeria is a defense-worthy talking point
- Role-type distribution (top 15 from the closed enum)
- Seniority distribution
- Years-of-experience distribution (histogram + KDE, with median and p25/p75 lines)

### S4. Geographic deep-dive (subset: ouedkniss + linkedin, n≈528)
- Jobs per wilaya — bar chart, choropleth if a shapefile is available, otherwise a horizontal ranked bar
- Wilaya × work_mode heatmap (where does remote actually live?)
- Wilaya × role_type heatmap (does Constantine have the same role mix as Algiers?)
- Gini coefficient or Herfindahl index quantifying geographic concentration — single number for the defense talking point ("X% of IT jobs are in Algiers")
- Explicit caveat: which sources contribute, what we cannot infer about Alger-less data sources

### S5. Temporal trends (subset: cs_jobs, n=1,893)
- Monthly job-posting volume from 2020-11 to 2026-04 (line chart with rolling 3-month mean)
- Year-over-year growth rate per year
- Posting volume by day-of-week (was Sunday — the Algerian work week starts Sunday — the most-active posting day?)
- Seasonality decomposition (additive STL) if at least 24 months of data — this is a master's-level touch the jury will notice
- Compare top skills 2023 vs. 2025 (skill rotation table — Vue's rise, jQuery's decline, etc.)

### S6. Roles & seniority analysis
- Role-type × seniority crosstab (chi-square test of independence: is seniority distributed evenly across role types?)
- Years-experience required by role type (boxplot)
- Most common job titles per role type (frequency table, top 5 each)
- Fullstack vs specialized ratio over time (is the market becoming more fragmented?)

### S7. Skills landscape
- Top 25 skills overall (horizontal bar)
- Top 10 per category (one bar chart per category — programming languages, frameworks, databases, cloud, devops)
- Must-have vs nice-to-have skills — top 15 (split bar chart). This is the headline insight for any job-seeker.
- Skill word cloud (one in French, one in English — language-aware)
- Skill diversity (Shannon entropy) per source — does emploitic ask for more diverse stacks than telegram?

### S8. Cross-cutting analyses
- **Skill co-occurrence network.** Graph where nodes = skills, edges = "appeared in same job posting". Community detection (Louvain) reveals the "natural" tech stacks employers ask for. Visualize top 50 skills.
- **Skill × wilaya** (does Oran ask for different skills than Alger?). Chi-square on the top 10 skills.
- **Skill × seniority** — which skills correlate with senior roles? Compute lift: P(skill | senior) / P(skill).
- **Skill × work_mode** — what skills are remote-friendly in Algeria?
- **Company concentration** — Herfindahl index of who is hiring; top 20 most-active employers.

### S9. Inferential statistics
- Chi-square: role_type ⊥ wilaya? (with effect size — Cramér's V)
- Chi-square: work_mode ⊥ role_type?
- Mann-Whitney U: do French-language posts demand more years of experience than English ones?
- Kruskal-Wallis: years-experience distribution differ across role types?
- Bonferroni correction when running multiple tests; report p-values AND effect sizes (no p-value worship).

### S10. Unsupervised — market segmentation
- Build a per-job skill vector (multi-hot over the top 100 canonical skills).
- Dimensionality reduction (PCA → 2D, and UMAP → 2D for comparison) for visualization.
- K-means with k chosen by silhouette / elbow method (try k=3..10); report final k and the rationale.
- Profile each cluster: top skills, median seniority, dominant role type, top wilayas, dominant source. Name them ("Web Shop Stack", "Telecom Giants", "Data/AI Boutique", "Embedded/Industrial"...).
- Defense framing: this segmentation is the answer to "what kinds of IT employers exist in Algeria?"

### S11. Predictive modeling
Pick ONE concrete prediction task. Recommended (in order of ease):

A. **Predict `role_type` from job description text** (multi-class classification, 5-10 classes).
B. **Predict `seniority` from job description text** (ordinal — junior/mid/senior/lead).
C. **Predict whether a post will require ≥3 years experience** (binary).

For the chosen task:
- 80/20 stratified train/test split with random_state=42 (reproducibility for the jury).
- Pipeline: `TfidfVectorizer(min_df=3, max_df=0.9, ngram_range=(1,2), max_features=10000)` + `LogisticRegression(class_weight="balanced", max_iter=1000)` as the baseline.
- Second model: `LinearSVC` or `RandomForestClassifier` for comparison.
- Metrics: accuracy, macro-F1, per-class precision/recall, confusion matrix (heatmap). Always report macro-F1, not just accuracy — class imbalance will inflate accuracy.
- Top-20 most-predictive features per class (logistic-regression coefficients) — interpretable feature importance is more defensible than "the model says so".
- Cross-validation: 5-fold stratified CV on the training set; report mean ± std.
- Brief error analysis: show 3 misclassified examples and explain plausible reasons.

### S12. Synthesis — Key Findings & Recommendations
Exactly 5-7 bullet findings, each with a number attached. Example shape:
- "62% of IT job postings require at least one cloud or DevOps skill, up from 38% in 2022 — most cited: Docker (42%), AWS (28%), Kubernetes (18%)."
- "Algiers concentrates 73% of geo-tagged IT postings (Herfindahl = 0.58). Constantine and Setif are distant 2nd and 3rd."
Plus 3 recommendations: one for job-seekers, one for universities/curriculum, one for further dashboard work.

---

## 3. Statistical rigor standards

- Always report effect sizes alongside p-values (Cramér's V for chi-square, Cohen's d for means, rank-biserial r for Mann-Whitney). A p-value of 0.001 on n=2,000 with Cramér's V of 0.04 is a non-finding the jury will catch.
- Apply Bonferroni or Holm correction when running >5 tests in the same family.
- Always state n for every plot and table (in the caption: "n=2,143 IT posts after dedup and is_it_role filter").
- For any percentage on a sample <100, report a 95% confidence interval (Wilson interval).
- Set `random_state=42` everywhere (KMeans, train_test_split, RandomForest). Reproducibility is non-negotiable.

## 4. Visualization standards

- One chart per finding. No "kitchen sink" multi-panel figures unless the panels share an axis.
- Always: title, axis labels with units, source citation, n in subtitle/caption.
- Color palette: stick to `viridis` for sequential and `Set2` for categorical (colorblind-safe). Don't use a different palette per chart.
- Horizontal bar charts for any categorical axis with >5 categories (text stays readable).
- Use `seaborn.despine()` to remove top/right spines. Tight layout. 300 DPI saved PNGs.
- Annotate the bars with values for the top 3 of every ranked bar chart.
- Never use 3D charts. Never use rotated diagonal x-axis labels (always horizontal bars or wrap labels instead).

## 5. Reproducibility standards

- One cell at the top: `np.random.seed(42); random.seed(42)`.
- One cell that prints library versions: pandas, numpy, sklearn, matplotlib, seaborn.
- Use relative paths anchored to the notebook location (`../data/`).
- All cells must run top-to-bottom on a fresh kernel. No "run cell 7 first then cell 3" hidden dependencies.
- Save every figure to `notebooks/figures/SXX_descriptive_name.png` so they can be lifted into a report later.
- Save the cleaned merged dataframe to `data/processed/jobs_enriched.parquet` so the dashboard can read it directly.

## 6. Defense-readiness checklist (run this before submitting)

- [ ] Can I state, in one sentence, what each section answers?
- [ ] Does every numerical claim in the narrative trace to a cell that computes it?
- [ ] Have I acknowledged the geographic and temporal coverage gaps explicitly?
- [ ] Is the predictive model's macro-F1 reported alongside accuracy?
- [ ] Are confidence intervals shown for small-n percentages?
- [ ] Did I name the clusters using their actual top features, not by cluster number?
- [ ] Is at least one finding falsifiable ("if X were true, we'd expect Y, but we observed Z")?
- [ ] Did I cite my data sources at the top and acknowledge limitations at the bottom?

---

## 7. What I will NOT do (and why)

- **No salary analysis** — data does not exist in any source.
- **No geographic claim about telegram/emploitic data** — they have no location field.
- **No skill-level claims from telegram alone** — its titles are truncated; combine with longer-text sources or label clearly as "minimum bound".
- **No deep-learning** — TF-IDF + logistic regression beats transformers for ~2,000-row datasets and is far more defensible.
- **No causal claims** — only correlational/descriptive language ("is associated with", not "causes").
- **No "world's first" / "comprehensive" / "industry-leading" rhetoric** — defense juries hate it.
