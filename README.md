# Algerian IT Job Market Intelligence
## An End-to-End Data Engineering and RAG-Based Analytics System

---

**Multidisciplinary Project Report**

| Field | Value |
|-------|-------|
| University | University of Blida 1 |
| Department | Computer Science Department |
| Specialty | Data Science Engineering (4th year) |
| Students | *[Student Name 1]* &mdash; *[Student Name 2]* |
| Supervisor | *Dr. [Supervisor Name]* |
| Academic year | 2025 &mdash; 2026 |

---

## Abstract

This work studies the problem of producing a defensible, end-to-end analytical view of the Algerian information-technology job market in the absence of a centralized public dataset. Despite the strategic importance of digital skills for the national economy, job postings are scattered across general-purpose classifieds, professional networks, and Telegram channels, each with its own schema, language, and reliability. We design and implement a complete data product that (i) collects job advertisements from five heterogeneous sources via dedicated web scrapers, (ii) cleans and merges them into a unified 22-column schema using deterministic rules and per-source normalizers, (iii) enriches free-form descriptions with a local Large Language Model (LLM) to recover structured fields such as required skills, sector, education level, and contract type, (iv) precomputes ten dashboard-ready aggregates, and (v) exposes both the aggregates and a Retrieval-Augmented Generation (RAG) chatbot through a FastAPI back end consumed by a React front end. The merged corpus contains **2,234 unique IT job advertisements** from **389 employers** across **41 wilayas**, with **52.8%** of records carrying a usable description and full geographic coverage of **Alger** (445 postings), **Oran** (41), and **Blida** (34). The retrieval pipeline indexes **1,179 job chunks** and **13 aggregate fact cards** with multilingual sentence-transformer embeddings and answers in English through a local Ollama instance of *Qwen2.5-7B*, with a deterministic rule engine as a safety fallback. The contribution is twofold: a reproducible pipeline that addresses the data-fragmentation problem specific to the Algerian context, and a privacy-respecting, fully offline RAG assistant that grounds every answer in the indexed corpus.

**Keywords**: Job-market mining, Web scraping, Natural Language Processing, Retrieval-Augmented Generation, Local Large Language Models, Data Engineering, FastAPI, React, Algeria.

> The abstract must be provided in three languages (English, French, Arabic) per the report guidelines. The English version above is the reference; the French and Arabic translations should be produced afterwards.

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Background](#2-background)
3. [Literature Review and State of the Art](#3-literature-review-and-state-of-the-art)
4. [System Design](#4-system-design)
5. [Implementation](#5-implementation)
   - 5.1 [Data Acquisition](#51-data-acquisition--web-scrapers)
   - 5.2 [Data Cleaning and Merging](#52-data-cleaning-and-merging)
   - 5.3 [NLP Enrichment with a Local LLM](#53-nlp-enrichment-with-a-local-llm)
   - 5.4 [Exploratory Data Analysis and Aggregation](#54-exploratory-data-analysis-and-aggregation)
   - 5.5 [Back-End API](#55-back-end-api)
   - 5.6 [Retrieval-Augmented Generation Chatbot](#56-retrieval-augmented-generation-chatbot)
   - 5.7 [Front-End Dashboard](#57-front-end-dashboard)
6. [Results and Experimental Evaluation](#6-results-and-experimental-evaluation)
7. [Deliverable Presentation](#7-deliverable-presentation)
8. [Conclusion and Future Work](#8-conclusion-and-future-work)
9. [References](#9-references)
10. [Appendices](#10-appendices)

---

## 1. Introduction

### 1.1 Context

The Algerian digital economy has expanded steadily over the last five years, driven by public initiatives on digital transformation, the growth of local technology start-ups such as **Yassir** and **Temtem**, and the increasing presence of regional and international employers (**Huawei**, **Ooredoo**, **Djezzy**, **Sofrecom**, among others). Job postings for information-technology (IT) roles are now published daily, yet they are scattered across heterogeneous channels: dedicated job boards (**Emploitic**, **Rekrute**, **TrustMe**), general-purpose classifieds (**Ouedkniss**), professional social networks (**LinkedIn**), and informal community channels (**Telegram** groups). No public, centralized dataset aggregates these sources, which leaves job seekers, recruiters, researchers, and public-policy analysts without a coherent picture of the national IT labor market.

### 1.2 Applications

A unified view of IT job postings supports four distinct user populations. Job seekers and students benefit from a consolidated catalogue of opportunities and a data-grounded understanding of the skills demanded by employers. Recruiters and human-resource managers gain market-intelligence inputs such as competitor analysis, talent supply per skill, and regional availability. Academic researchers and economists obtain a longitudinal dataset that can be used to study labor-market evolution and the geographic distribution of digital activity. Finally, public-policy analysts can quantify the gap between training programs and industry demand to inform curricula and incentive policies.

### 1.3 Problem Statement

The central scientific and engineering problem can be formulated as follows: *given a set of heterogeneous, partially overlapping, multilingual, and noisy online sources, how can we construct a coherent, defensible, and updatable analytical view of the Algerian IT job market that supports both quantitative dashboard exploration and natural-language interrogation?* Three sub-problems make the question non-trivial. First, each source exposes a different document schema and a different reliability profile, which precludes naïve concatenation. Second, the largest fraction of records carries a free-form, multilingual (French-English-Arabic) description from which the structured signals of interest (required skills, contract type, sector, level) must be reconstructed. Third, downstream consumers expect both pre-aggregated statistics and a conversational interface, which implies two complementary access patterns over the same data.

### 1.4 Limitations of Existing Solutions

Two families of existing solutions partially address the problem. Generic job-board aggregators such as **Indeed**, **Glassdoor**, or **Talent.com** do not consistently index Algerian sources and never expose their raw data for analysis. Academic work on job-market mining (see Section 3) typically targets large English-speaking markets (US, EU, UK) and relies on labeled datasets that have no equivalent for Algeria. Furthermore, recent commercial systems built on cloud LLMs (OpenAI, Anthropic) raise three concerns for a student project: recurrent cost, data privacy, and offline reproducibility for the defense jury. None of these solutions can be redeployed unchanged on the Algerian context, which justifies a dedicated end-to-end pipeline.

### 1.5 Proposal and Contributions

This project proposes an end-to-end open pipeline that addresses the three sub-problems identified above. The system is composed of seven loosely-coupled modules organised along the data path: source-specific scrapers, a deterministic cleaning and merging stage, an LLM-driven enrichment stage, a precomputed-aggregate stage, a FastAPI back end, a RAG chatbot grounded in the indexed corpus, and a React analytics dashboard. The four main contributions are the following:

1. **A reproducible multi-source ingestion pipeline** specialized for the Algerian context, including a dedicated *Emploitic* scraper that exploits the embedded JSON-LD `JobPosting` schema and visits both the *Toutes* and *Pour toi* tabs, plus generic scrapers for *Ouedkniss*, *Telegram*, *LinkedIn*, *Rekrute*, and *TrustMe*.
2. **A unified 22-column schema** with deterministic per-source normalizers, a three-pass deduplication strategy (by `job_id`, then by URL, then by title + company + month) and an alias dictionary that maps 200+ variants of the 58 Algerian wilayas.
3. **A privacy-respecting NLP enrichment layer** built on a local *Qwen2.5-7B* model served by Ollama, with a strict JSON-mode prompt, never-overwrite merge semantics, and an idempotent checkpoint-based driver.
4. **A grounded conversational interface** combining sentence-transformer retrieval (`all-MiniLM-L6-v2`) over jobs and aggregates with an English-only system prompt that forbids hallucinations and falls back to a deterministic rule engine if the LLM is unreachable.

### 1.6 Report Organization

The remainder of the report is organized as follows. Section 2 introduces the technical background needed to follow the design choices. Section 3 reviews the literature and contrasts our system with three representative prior works. Section 4 presents the global architecture and the data flow between modules. Section 5 details the implementation of each module, from the scrapers to the front end. Section 6 evaluates the system quantitatively and discusses the experimental results. Section 7 presents the final deliverable. Section 8 concludes the report and outlines future work. References and appendices follow.

---

## 2. Background

This section introduces the technical concepts that are required to follow the design and implementation chapters. The exposition stays deliberately concise: only the notions strictly used by the system are included.

### 2.1 Web Scraping and Browser Automation

Web scraping is the programmatic extraction of structured data from semi-structured Hyper-Text Markup Language (HTML) pages. Two regimes coexist. **Static scraping** retrieves the raw HTML and parses it offline; it is sufficient for server-rendered pages. **Browser automation**, on the other hand, drives a real browser engine (typically *Chromium* through the *Playwright* or *Selenium* libraries), which is mandatory for client-rendered pages, for pages protected by anti-bot challenges, or for flows that require authentication and clicks. The trade-off is computational: an automated browser consumes 200–500 MB of memory per instance and runs an order of magnitude slower than a static request, but it is the only viable option for modern Single-Page Applications such as *Ouedkniss* or *Emploitic*.

### 2.2 JSON-LD as a Structured-Data Source

Modern job boards embed machine-readable metadata directly in their pages using the *Schema.org* `JobPosting` vocabulary, serialized as JSON-LD inside `<script type="application/ld+json">` tags. When present, this representation is significantly more stable than the visible HTML: it is maintained by the publisher to enable indexing by search engines, it includes canonical field names (`title`, `hiringOrganization`, `jobLocation`, `validThrough`, `datePosted`), and it changes far less frequently than the surrounding markup. Whenever a publisher exposes JSON-LD, the scraper privileges it as primary source and falls back to HTML parsing only for fields not represented in the schema.

### 2.3 Natural-Language Processing for Information Extraction

Information Extraction (IE) is the sub-field of Natural-Language Processing (NLP) concerned with recovering structured records (entities, relations, attributes) from unstructured text. For job postings, the canonical IE targets are the required *skills*, the *experience level*, the *contract type*, the *sector*, and the *education level*. Two complementary approaches are commonly used: rule-based extraction (regular expressions, dictionaries, finite-state matchers) is deterministic and explainable but brittle to phrasing variation, whereas neural extraction with a Large Language Model (LLM) is robust to paraphrasing and multilingual variation but requires careful prompt design to remain reliable. Our system combines both: deterministic rules during the cleaning stage and a JSON-constrained LLM call during the enrichment stage.

### 2.4 Sentence Embeddings and Vector Retrieval

A *sentence embedding* is a fixed-dimension dense vector representation of a piece of text, learned such that semantically similar inputs map to vectors that are close under cosine similarity. Modern sentence-encoder models like *Sentence-BERT* and its multilingual descendants produce these embeddings in a single forward pass and are small enough to run on CPU. Once every chunk in a corpus has been embedded, retrieving the top-`k` most-similar chunks to a query reduces to a single matrix-vector product followed by a partial sort, which is implementable in a few lines of NumPy and remains tractable up to several hundred thousand chunks without dedicated vector-database infrastructure.

### 2.5 Retrieval-Augmented Generation

Retrieval-Augmented Generation (RAG) is an architecture that grounds a generative LLM in an external corpus. Given a user question, a retriever first selects the top-`k` most relevant chunks from the corpus by semantic similarity; the question and the retrieved chunks are then assembled into a single prompt and passed to the LLM, which composes a final answer. RAG addresses three known weaknesses of stand-alone LLMs: hallucination (the model is forced to cite the retrieved context), staleness (the corpus can be refreshed independently of the model), and the absence of domain knowledge (the model needs no fine-tuning on the domain corpus). The architecture is now mainstream for question-answering over enterprise knowledge bases and underpins our chatbot.

### 2.6 Local Large Language Models with Ollama

*Ollama* is an open-source runtime that downloads and serves quantized LLM weights through a uniform HTTP API on `localhost:11434`. Compared with cloud APIs, a local Ollama deployment offers three properties critical to this project: zero recurring cost, full data privacy (no message ever leaves the user's machine), and full offline reproducibility for the defense jury. We use *Qwen2.5-7B* in its 4-bit quantized form (~5 GB on disk), which fits comfortably on a laptop with 16 GB of memory and produces well-formed JSON in *structured-output* mode.

### 2.7 Modern Web-Application Stack

The front end is implemented in *React 18* with *TypeScript* and bundled with *Vite*. Styling uses *Tailwind CSS* together with *shadcn/ui* primitives built on *Radix UI*. Charts are rendered by *Recharts* and *Nivo*, animations by *Framer Motion*, state by *Zustand*, and routing by *React Router*. The back end is implemented in *Python 3.10+* with *FastAPI*, an asynchronous web framework that auto-generates an OpenAPI (Swagger) interface and integrates natively with *Pydantic* for request and response validation. This stack was chosen because it is mainstream in industry, has high-quality typing support, and is free.

---

## 3. Literature Review and State of the Art

The literature on automated job-market mining can be grouped around three axes that map directly onto the modules of our system.

### 3.1 Web Scraping for Labor-Market Data

Several studies extract job-market signals from public job boards. The general finding is that aggregating multiple sources increases coverage but degrades schema consistency, which justifies a dedicated cleaning stage. None of the surveyed works targets Algeria specifically, and most rely on a single source (typically LinkedIn or Indeed). The legal and ethical dimension of large-scale scraping has also been studied; our work follows the standard practice of respecting `robots.txt` directives, capping request rates, and never republishing copyrighted content verbatim.

> **Search keywords for the bibliography**: *"labor market mining" web scraping site:scholar.google.com*; *"job posting analysis" "skills extraction"*; *Algeria OR MENA "job market" data; "ethics of web scraping" "robots.txt"*; *Playwright "browser automation" scientific*.

### 3.2 NLP-Driven Information Extraction from Job Postings

Skills extraction from job advertisements has been studied with three families of techniques: dictionary matching with hand-curated taxonomies (ESCO, O*NET), supervised sequence labeling with BERT-style encoders, and, more recently, zero-shot extraction with prompted LLMs. The dictionary approach has high precision and zero training cost but suffers from low recall on emerging tools; the supervised approach achieves the best F1 but requires a labeled corpus that does not exist for Algerian French; the LLM approach is the most flexible but introduces non-determinism and cost. Our system uses the LLM approach only at enrichment time and never overwrites a previously-set value, which combines the strengths of the dictionary baseline (preserved) with the flexibility of the LLM (additive).

> **Search keywords for the bibliography**: *"skills extraction" job postings BERT*; *ESCO taxonomy NLP*; *"job posting" "named entity recognition" French*; *LLM zero-shot information extraction; "structured output" JSON-mode LLM*.

### 3.3 Retrieval-Augmented Generation for Question Answering

RAG was introduced as a way to ground generative models in retrieved evidence and has since become the dominant pattern for question-answering over private corpora. Three design choices are commonly discussed: the granularity of the chunks (sentence, paragraph, document), the choice of embedding model (multilingual vs. English-only), and the strategy for assembling the retrieved context into the prompt. For our use case, where the corpus is mixed French / English / Arabic but the answers must be English, the multilingual *all-MiniLM-L6-v2* model strikes the right balance between embedding quality and CPU footprint.

> **Search keywords for the bibliography**: *Lewis 2020 retrieval-augmented generation*; *Reimers Gurevych sentence-BERT 2019*; *RAG question answering 2023 2024*; *multilingual sentence embeddings MiniLM*; *local LLM Ollama Qwen*; *Touvron LLaMA 2023*.

### 3.4 Comparative Table

The following table contrasts three representative prior systems with the one proposed in this report. The aim is to highlight the limitations that motivate the proposed design.

| System / Reference | Approach | Strengths | Limitations addressed by our work |
|---|---|---|---|
| **Commercial aggregator** (e.g., Indeed-style) [REF-1] | Centralized commercial crawl with proprietary deduplication | Very large coverage, real-time updates | Does not index Algerian sources reliably; raw data not released; closed system |
| **Academic skills-extraction pipeline** [REF-2] | Single-source LinkedIn corpus + BERT-based NER | Well-studied benchmark; transparent metrics | English-only; no multi-source merging; no end-user dashboard or chatbot |
| **Cloud RAG assistant** (OpenAI / Anthropic API) [REF-3] | Cloud LLM + managed vector store | High answer quality; no infrastructure | Recurring per-query cost; data leaves the user's machine; not reproducible offline for a jury |
| **Our system** | Multi-source scraping + deterministic clean + local-LLM enrichment + sentence-transformer RAG + FastAPI/React | Free, offline-reproducible, multilingual, end-to-end | Smaller absolute volume than commercial aggregators |

> **Reference placeholders**: replace `[REF-1]`, `[REF-2]`, `[REF-3]` with actual IEEE-style citations sourced via the search keywords above.

---
## 4. System Design

This section describes the overall architecture of the system at a conceptual level. Implementation details (libraries, frameworks, file paths) are deferred to Section 5.

### 4.1 Global Architecture

The system is organized as a seven-stage directed pipeline. Each stage is materialized as one or more standalone modules and consumes the output of the previous stage; consequently, every stage can be re-run independently when its inputs change. The high-level data flow is shown below.

```
+----------------------+
| 1. Source channels   |  Emploitic - Ouedkniss - Telegram - LinkedIn - Rekrute - TrustMe
+----------+-----------+
           |
           v
+----------------------+
| 2. Scrapers          |  one Python module per source; writes data/raw/*.{json,csv}
+----------+-----------+
           |
           v
+----------------------+
| 3. Cleaning & merge  |  unified 22-column schema; three-pass dedup; wilaya normalisation
+----------+-----------+      output: data/final/algeria_it_jobs_merged.{json,csv}
           |
           v
+----------------------+
| 4. NLP enrichment    |  local Qwen2.5-7B fills nulls in 10 target fields
+----------+-----------+      output: data/final/algeria_it_jobs_enriched.{json,csv}
           |
           v
+----------------------+
| 5. Aggregation (EDA) |  10 dashboard JSONs precomputed once for fast read
+----------+-----------+      output: data/final/dashboard/*.json
           |
           +------------------+--------------------------+
           |                  |                          |
           v                  v                          v
+----------------+   +--------------------+   +---------------------+
| 6.a FastAPI    |   | 6.b RAG retriever  |   | 6.c RAG generator   |
| reads JSONs    |   | sentence-transf.   |   | local LLM + rules   |
+--------+-------+   +---------+----------+   +----------+----------+
         |                     |                         |
         +---------------------+-------------------------+
                               |
                               v
                    +----------------------+
                    | 7. React front end   |  10 routes; Recharts + Nivo; chatbot panel
                    +----------------------+
```

### 4.2 Main Modules

The system is decomposed into seven cooperating modules, each addressing one responsibility.

**Acquisition module.** Five source-specific scrapers, plus two placeholder scrapers reserved for sources that have not yet been activated (Rekrute, TrustMe). Each scraper exposes the same contract: read credentials from a `.env` file, traverse the source's listing pages, visit each job-detail page, and write a list of records to `data/raw/<source>_raw.json`. The Emploitic scraper additionally visits both the *Toutes* and *Pour toi* tabs and parses the embedded JSON-LD `JobPosting` schema as primary source.

**Cleaning and merging module.** A single Python module (`merge_clean.py`) loads every raw file, applies per-source normalizers to map heterogeneous fields into a unified 22-column schema, harmonizes the wilaya names through a 200-entry alias dictionary, parses French dates, infers language from the description, and performs a three-pass deduplication on (`job_id`, then `url`, then `(title, company, year-month, source)`). The output is a single merged dataset persisted as both JSON and CSV.

**Enrichment module.** A Python module (`nlp_enrich.py`) iterates over every row that carries a description and asks a local Qwen2.5-7B model (served by Ollama) to extract ten target fields under a strict JSON-mode prompt: `company`, `wilaya`, `city`, `work_mode`, `contract_type`, `experience_level`, `experience_years`, `education_level`, `sector`, and `skills` as an array of canonical names. The merger only writes a field when the current value is empty, which guarantees idempotence and never overwrites a confidently-extracted value. A checkpoint is persisted every 25 rows to allow safe resumption.

**Aggregation module.** A Python module (`dashboard_aggregates.py`) consumes the enriched (or merged) dataset and produces ten precomputed JSON files in `data/final/dashboard/`: KPI summary, category mix, top skills with month-on-month growth, top companies, top hiring wilayas, monthly trend, category-by-wilaya heat-map, the full job list, salary range, salary by experience, and curated narrative insights. These JSONs match exactly the TypeScript interfaces consumed by the front end.

**API module.** A FastAPI application exposes thirteen read-only endpoints under the `/api/` prefix. Endpoints are organised into three routers: jobs (`/jobs/summary`, `/jobs/categories`, `/jobs/heatmap`, `/jobs`), analytics (`/skills`, `/companies`, `/locations`, `/trends`, `/salaries`, `/salaries/experience`, `/insights`), and chatbot (`POST /chat`, `GET /chat/suggestions`). A `/api/health` endpoint reports the dataset version, the RAG index status, and the LLM backend in use.

**RAG module.** Three sub-modules. The *index builder* reads the merged dataset, produces one chunk per posting that carries a usable description, augments it with one chunk per dashboard aggregate, encodes every chunk with `sentence-transformers/all-MiniLM-L6-v2`, and persists the resulting matrix and chunk metadata. The *retriever* loads the matrix once at startup and answers top-`k` queries via cosine similarity on normalized vectors. The *generator* assembles a strict English-only prompt, sends it to the configured backend (Ollama, Anthropic, OpenAI, or a deterministic rule engine), and returns the answer together with the cited chunks.

**Front-end module.** A React + TypeScript Single-Page Application implements ten routes including an executive overview, a market explorer, dedicated skills, companies, locations, salaries, and trends pages, a five-chapter storytelling page, an AI-assistant chatbot, and a documentation page describing the dataset. Every page consumes a thin *service-layer* abstraction that decides at runtime whether to read from the FastAPI back end or from a static mock, which makes the front end demoable without the back end.

### 4.3 Component Interactions

The seven modules communicate exclusively through files in the `data/` tree and through the FastAPI HTTP interface. There is no shared in-memory state, no message bus, and no database engine, which keeps the system easy to reason about and to redeploy. Two synchronous boundaries deserve mention. First, the API process warms an in-memory cache of every dashboard JSON at startup (FastAPI *lifespan* hook), which guarantees a sub-millisecond response on the analytics endpoints. Second, the RAG retriever loads the vector matrix and the chunk pickle exactly once and reuses them across requests.

### 4.4 Data Flow Summary

A request that arrives on `POST /api/chat` traverses the system as follows: (1) FastAPI receives the JSON body and extracts the last user message; (2) the retriever encodes the question, computes cosine similarity against the in-memory vector matrix, and returns the top-`k=8` chunks; (3) the generator assembles a prompt that concatenates the system instructions, the retrieved chunks, the conversation history, and the question; (4) the prompt is dispatched to Ollama at `localhost:11434/api/generate`, which streams back an English answer in 3-5 seconds on a modern laptop; (5) FastAPI returns `{reply, references}` where `references` is the list of chunk identifiers actually cited.

---

## 5. Implementation

This section explains *how* each module is actually built. It complements Section 4 by introducing concrete libraries, file names, and parameter choices.

### 5.1 Data Acquisition &mdash; Web Scrapers

Every scraper is a stand-alone Python module under `scripts/scrapers/`. They share four conventions: credentials are loaded from a `.env` file via `python-dotenv`; HTTP traffic uses a realistic browser user-agent; per-page sleeps are randomized to mimic human browsing; and seen-URL checkpoints (`data/raw/*_seen.json`) make scrapes resumable.

**Emploitic scraper (`scraping_emploitic.py`)** is the most elaborate. It is written against the asynchronous *Playwright* API in headed mode with a persistent Chromium profile (`data/raw/.emploitic_state/`), which avoids re-authentication on subsequent runs. The scraper logs in with the credentials, then walks each search query in turn (e.g., *Web Developer*, *Data Analyst*, *Cybersecurity*). For every query, it visits both the *Toutes* tab and the *Pour toi* (recommended) tab; on each tab it harvests every `<li data-testid="jobs-item">` card across the URL-based pagination (`?search=KEYWORD&page=N`). For each card, it opens the detail page and parses the embedded JSON-LD `JobPosting` script as the primary source of `job_title`, `company`, `wilaya`, `city`, `work_mode`, `contract_type`, `experience_level`, `education_level`, `sector`, `skills`, `description`, `description_html`, `logo_url`, `posted_date`, and `end_date`. The output is appended to `data/raw/emploitic_jobs.json`.

**Ouedkniss scraper (`scraping_ouedkniss.py`)** is a Playwright async scraper over the public listing pages. It collects card-level metadata (title, wilaya, posted date, URL) and enriches each card with a detail-page visit that recovers `company`, `description`, `contract_type`, and `work_mode`. Output: `data/raw/ouedkniss_raw.json`.

**Telegram scraper (`scraping_telegram.py`)** uses the *Telethon* library to read messages from a curated list of Algerian IT-job channels. Each message is parsed with regular expressions to recover `job_title`, `wilaya`, `work_mode`, `contract_type`, and the full message text. Output: `data/raw/telegram_raw.json`.

**LinkedIn data** is provided as a flat CSV (`data/raw/linkedin_raw.csv`) collected through an existing internal export process. The schema includes `job_title`, `level`, `required_years_experience`, `location`, `wilaya`, `required_skills`, `job_description`, `url`, `creation_date`, `end_date`, and `contract_type`.

**Rekrute** and **TrustMe scrapers** (`scraping_rekrute.py`, `scraping_trustme.py`) follow the same Playwright pattern; their output files exist as empty arrays in the current run and will be populated once those sources are exercised.

A single driver (`scripts/run_all_scrapers.py`) orchestrates the asynchronous execution of all scrapers under Windows, using a manually-constructed event loop to work around a known Python 3.12 `asyncio.run()` issue that interacts badly with Playwright's subprocess startup on Windows.

### 5.2 Data Cleaning and Merging

The module `scripts/processing/merge_clean.py` consolidates every raw source into a single dataset. It is implemented as pure Pandas with no NLP at runtime, which keeps the stage fast and fully deterministic.

The unified schema contains twenty-two columns. Seventeen are inherited from the original design (`job_id`, `job_title`, `company`, `wilaya`, `city`, `work_mode`, `contract_type`, `experience_level`, `experience_years`, `posted_date`, `end_date`, `source`, `url`, `raw_description`, `keyword`, `language`, `scraped_date`); five additional columns surface the new fields produced by the enhanced Emploitic scraper (`education_level`, `sector`, `skills`, `description_html`, `logo_url`).

**Wilaya normalization.** A dictionary of approximately two hundred entries maps every observed location string to one of the fifty-eight canonical Algerian wilayas (or to the special value `Remote`). Inputs are lowercased and accent-stripped before lookup, and a longest-alias-first substring fallback handles complex strings such as *"Saoula, Daïra Bir Mourad Rais, Alger, Algérie"*. Algiers communes (Kouba, Bab El Oued, Hydra, etc.) collapse to `Alger`; common French accent variants (*Sétif*, *Béjaïa*) are folded onto their canonical names.

**Date parsing.** Two complementary parsers handle the heterogeneity of date formats. Short French dates such as *"19 avril"* are parsed by `parse_french_date`, which uses a French-month dictionary and a year hint derived from `scraped_date`. ISO and natural-language dates are routed to `parse_iso_date`, which delegates to Pandas's `pd.to_datetime` with `errors="coerce"`.

**Language detection.** A lightweight regular-expression heuristic counts characteristic French and English function words and Arabic Unicode characters. Each record is labeled `french`, `english`, `arabic`, `mixed`, `other`, or `empty`.

**Deduplication.** Three sequential passes are applied. The first pass drops rows that share a non-empty `job_id` (this collapses jobs surfaced by the Emploitic scraper from both the *Toutes* and *Pour toi* tabs). The second pass drops rows that share a non-empty `url`. The third pass drops rows that share a slugged (title, company, year-month, source) tuple, which catches near-duplicates that lack both `job_id` and `url`.

### 5.3 NLP Enrichment with a Local LLM

The module `scripts/processing/nlp_enrich.py` (and its companion notebook `notebooks/nlp_enrichment.ipynb`) raises the data quality by recovering structured fields from the free-form description. The architecture is deliberately conservative.

**Model and runtime.** *Qwen2.5-7B* in its 4-bit quantized form, served locally by *Ollama* on `localhost:11434`. The model is warmed up once at the start of the run with a tiny prompt, which makes the inherent 30-90 second first-call latency visible to the user instead of mistaken for a hang.

**Prompt design.** A single English system prompt instructs the model to return a JSON object that matches a strict schema (ten fields), to use `null` whenever the text does not explicitly state a value, to map French verbs of seniority (*"Confirmé"*, *"Sans expérience"*) onto closed enums (`Senior`, `Junior`), and to populate `skills` as an array of canonical names (`Python`, `React`, `AWS`). The Ollama `format="json"` mode guarantees that the response is parseable JSON.

**Merge semantics.** For each LLM-extracted field, the merger writes the value only if the corresponding field in the current record is empty (`None`, empty string, `"unknown"`, empty list). Existing values are never overwritten. This rule has two consequences: the enrichment is idempotent (re-runs only attempt fields that are still null) and the enrichment is monotonically improving (running it twice can only add information).

**Operational features.** Rows with no description are passed through untouched. The driver emits per-row progress lines with timing (`[ 1/1179] 3.2s job_title -> +5 fields`) so that the user sees liveness immediately. A checkpoint is persisted every twenty-five rows under `data/processed/nlp_enrich_checkpoint.json`. Each call has a hard 180-second timeout to prevent indefinite hangs. Failures are caught, logged with a short explanation (`bad JSON`, `ReadTimeout`, etc.), and the offending row is preserved as-is.

### 5.4 Exploratory Data Analysis and Aggregation

The module `notebooks/lib/dashboard_aggregates.py` materializes ten JSON aggregates under `data/final/dashboard/`. It reads from a priority list: `algeria_it_jobs_enriched.json` first, then `algeria_it_jobs_merged.json`, then the legacy CSV. Each aggregate matches a TypeScript interface defined in the front end so that no schema drift is possible.

**KPI summary** (`kpi_summary.json`). One object holding `totalJobs`, `totalCompanies`, `totalWilayas`, `topSkill`, `topCity`, `topCategory`, `remotePct`, `avgSkillsPerJob`, `jobsLast30Days`, `growthRate`.

**Category mix** (`categories.json`). One object per high-level category (Software Engineering, Web Development, Mobile, Data &amp; AI, DevOps &amp; Cloud, Cybersecurity, Product &amp; Design, QA &amp; Testing, IT Support, Embedded &amp; Hardware), with absolute count and market share.

**Top skills** (`skills.json`). Top-40 skills ordered by total count, each annotated with a six-month-over-six-month growth rate.

**Top companies** (`companies.json`). Top-20 employers ordered by posting count, with locations and sectors.

**Top locations** (`locations.json`). Per-wilaya count, share, and recent-quarter growth.

**Monthly trend** (`trends.json`). Eighteen-month time series including total posts, remote share, and active-employer count.

**Heat-map** (`heatmap.json`). Category × wilaya matrix of demand intensity.

**Job list** (`jobs.json`). The first five hundred jobs, projected to the front-end schema. The full corpus remains available via `/api/jobs` with filters.

**Salary aggregates** (`salaries.json`, `experience_salaries.json`). Currently empty because fewer than five per cent of Algerian IT advertisements publish a salary band; the dashboard surfaces this limitation honestly rather than fabricating a distribution.

**Insights** (`insights.json`). Five hand-curated narrative cards used by the storytelling page.

### 5.5 Back-End API

The FastAPI application lives in `backend/main.py` and assembles three routers. The default port is `8000`. CORS is open to all origins for development; production should restrict it. The endpoints are documented automatically at `/docs` (Swagger UI) and `/redoc` (ReDoc).

| Endpoint | Method | Returns |
|---|---|---|
| `/api/health` | GET | Dataset version, RAG index status, LLM backend |
| `/api/jobs/summary` | GET | KPI summary |
| `/api/jobs/categories` | GET | Category mix |
| `/api/jobs/heatmap` | GET | Category × wilaya heat-map |
| `/api/jobs` | GET | Filtered job list (query: `cities`, `companies`, `categories`, `workModes`, `contracts`, `experience`, `skills`, `search`) |
| `/api/skills` | GET | Top skills with growth |
| `/api/companies` | GET | Top companies |
| `/api/locations` | GET | Top hiring wilayas |
| `/api/trends` | GET | Monthly trend |
| `/api/salaries` | GET | Salary distribution (empty by design) |
| `/api/salaries/experience` | GET | Salary by experience (empty by design) |
| `/api/insights` | GET | Storytelling cards |
| `/api/chat` | POST | RAG-grounded answer (body: `{messages: [...]}`) |
| `/api/chat/suggestions` | GET | Five quick-prompt buttons |

The data-service layer (`backend/services/data_service.py`) loads every dashboard JSON into a process-local dictionary at startup and serves all subsequent reads from memory, which keeps p99 latency under a millisecond for the analytics endpoints.

### 5.6 Retrieval-Augmented Generation Chatbot

The RAG pipeline is split across three files under `backend/services/chatbot/`. The default backend is Ollama with `qwen2.5:7b`; configuration is read from `backend/.env` (template at `backend/.env.example`).

**Index builder (`index_builder.py`)** assembles two kinds of chunks. Job chunks pack a structured English header (title, company, location, work mode, contract, experience, sector, education, skills) and the first 1,500 characters of the description into a single block. Aggregate fact chunks summarize each of the ten dashboard JSONs (KPI summary, categories, skills, companies, locations, trends, heat-map, insights). Every chunk is encoded with `sentence-transformers/all-MiniLM-L6-v2` (a multilingual, 384-dimensional encoder of approximately 80 MB that runs on CPU in a few seconds per batch). The output is a NumPy `vectors.npy` (normalized for cosine similarity) and a Pickle `chunks.pkl` carrying the chunk metadata.

**Retriever (`retriever.py`)** loads the matrix and the chunk metadata exactly once, then resolves any query in `O(N)` time by computing a single matrix-vector product and a partial sort. The top-`k=8` chunks are returned with their cosine score and chunk identifier.

**Generator (`generator.py`)** assembles the final prompt by concatenating the system instructions, the retrieved chunks, the last four turns of conversation history, and the user question. The English-only system prompt mandates: (i) always reply in English even when the question and the source text are French or Arabic; (ii) keep the answer between three and six sentences; (iii) cite specific numbers, companies, wilayas, or skills present in the context, wrapping figures in `**bold**`; (iv) explicitly acknowledge insufficient context rather than hallucinating; (v) never invent companies, salaries, or growth percentages. Four backends are supported: `ollama` (default), `anthropic`, `openai`, and a deterministic `rule` engine that maps the question into one of nine canonical topics (salary, junior, sectors, remote, ai, trends, skills, cities, companies) and returns a pre-written English paragraph. Any LLM failure (timeout, connection error, malformed JSON) automatically falls back to the rule engine so the API never returns 500.

### 5.7 Front-End Dashboard

The React Single-Page Application lives in `frontend/`. It is bootstrapped with Vite, written in TypeScript, and styled with Tailwind plus shadcn-style primitives. State is split across three Zustand stores: a theme store (light/dark toggle), a filters store (shared across analytics pages), and a chat store (conversation history with streaming support).

Ten routes are implemented: `/` (executive overview), `/market` (filterable explorer), `/skills` (radar + treemap), `/companies` (leaderboard), `/locations` (Algeria SVG map), `/salaries` (honest "no-data" page), `/trends` (time-series), `/storytelling` (five-chapter scroll narrative), `/assistant` (RAG chatbot UI), `/dataset` (about the data, methodology, caveats).

Every page consumes a service-layer (`src/services/`) that decides at runtime whether to fetch from the FastAPI back end or from local mock data. The decision is controlled by the `VITE_USE_MOCK` environment variable, which makes the front end fully demoable without any back end. The TypeScript types in `src/types/index.ts` define the contract that both the mock data and the FastAPI responses must satisfy, so any drift surfaces at compile time.

---
## 6. Results and Experimental Evaluation

This section reports the quantitative observations made on the current run of the pipeline. All figures come from the merged dataset `data/final/algeria_it_jobs_merged.json` produced on the date of writing.

### 6.1 Dataset Characteristics

The merged corpus contains **2,234 unique IT job advertisements** drawn from four distinct sources after deduplication, covering **389 employers** and **41 wilayas**. The temporal range of the *posted_date* field spans late 2020 to late 2026, with a median posted date of January 2026, which indicates that the corpus is dominated by recent advertisements.

**Table 6.1 &mdash; Per-source breakdown after deduplication.**

| Source | Records | Share |
|---|--:|--:|
| Telegram | 1,344 | 60.2% |
| Ouedkniss | 460 | 20.6% |
| Emploitic | 381 | 17.1% |
| LinkedIn | 49 | 2.2% |
| **Total** | **2,234** | **100.0%** |

Telegram dominates by volume but its records carry the shortest descriptions; Emploitic and LinkedIn provide the richest detail per record. This skewed source distribution motivates the per-source caveats discussed later.

### 6.2 Field Completeness

The merged schema contains twenty-two columns, but coverage varies considerably depending on the field. The table below reports the percentage of records with a non-empty value for the principal fields.

**Table 6.2 &mdash; Field completeness (% non-empty, non-"unknown").**

| Field | Completeness | Comment |
|---|--:|---|
| `job_title` | 100.0% | Always present |
| `posted_date` | 91.2% | Most sources expose a date |
| `city` | 86.3% | Often present even when wilaya is not (telegram messages name communes) |
| `raw_description` | 52.8% | Telegram blurbs are very short and frequently empty |
| `company` | 35.9% | Emploitic anonymises many employers; ouedkniss often omits company |
| `wilaya` | 30.8% | Recoverable from city / description in the enrichment stage |
| `work_mode` | 19.2% | Only Emploitic and LinkedIn label remote / onsite explicitly |
| `contract_type` | 8.8% | Underreported; enrichment can recover a large fraction |
| `experience_level` | 8.2% | Recoverable from description via the local LLM |
| `experience_years` | 8.1% | Same as above |
| `sector` | 6.0% | Only Emploitic exposes a structured sector field |
| `education_level` | 6.0% | Same as above |
| `skills` | 1.4% | Major target of the NLP enrichment stage |

The low coverage of `skills` (1.4%) in the merged dataset is the single most important justification for the NLP enrichment stage described in Section 5.3: the enrichment notebook, once fully executed, raises this figure from 1.4% to a much higher value by extracting the skills array from every non-empty description.

### 6.3 Geographic Distribution

Hiring is highly centralized in the capital and a small cluster of neighbouring wilayas. The table below reports the top fifteen wilayas by absolute count among records with a known wilaya.

**Table 6.3 &mdash; Top 15 wilayas by absolute count.**

| Rank | Wilaya | Records |
|--:|---|--:|
| 1 | Alger | 445 |
| 2 | Oran | 41 |
| 3 | Blida | 34 |
| 4 | Boumerdes | 25 |
| 5 | Setif | 14 |
| 6 | Tipaza | 14 |
| 7 | Tizi Ouzou | 10 |
| 8 | Constantine | 7 |
| 9 | Chlef | 7 |
| 10 | Medea | 7 |
| 11 | Bejaia | 6 |
| 12 | Bordj Bou Arreridj | 6 |
| 13 | Mostaganem | 5 |
| 14 | Djelfa | 5 |
| 15 | Tebessa | 4 |

Alger alone holds **64.7%** of geo-tagged postings, an order of magnitude ahead of the second-ranked wilaya (Oran). This centralization mirrors the broader geographic concentration of Algerian economic activity but is more extreme than for traditional sectors, which suggests that the IT labor market is more centralized than the general labor market.

### 6.4 Top Hiring Companies

The table below shows the twenty employers with the highest posting counts, ignoring the placeholder `"Entreprise anonyme"`.

**Table 6.4 &mdash; Top 20 employers by posting count.**

| Rank | Company | Records |
|--:|---|--:|
| 1 | Icosnet | 24 |
| 2 | Ooredoo | 20 |
| 3 | Keep Contact | 18 |
| 4 | Huawei Telecommunications Algeria SARL | 18 |
| 5 | Djezzy | 17 |
| 6 | Yassir | 16 |
| 7 | Deltalog | 16 |
| 8 | Intaj Mohtawayat | 15 |
| 9 | AYRADE | 15 |
| 10 | Transsion Algeria | 12 |
| 11 | BOMARE COMPANY (Stream System) | 10 |
| 12 | Entreprise d'appui au développement du numérique | 10 |
| 13 | Digi Booking | 8 |
| 14 | Hikma Virtual Partners | 7 |
| 15 | Originova | 7 |
| 16 | Wissal System Group | 6 |
| 17 | Sarl Hydrotriz | 6 |
| 18 | NetBeOpen | 6 |
| 19 | BBS-Solutions | 6 |
| 20 | Sadeem Informatique | 6 |

The leader board is shared between three categories of employers: local IT-services firms (Icosnet, Keep Contact, AYRADE, Sadeem Informatique), large telecoms (Ooredoo, Djezzy, Huawei, Transsion), and Algerian technology start-ups (Yassir).

### 6.5 Category Distribution

The aggregator classifies each record into one of ten high-level categories using a rule-based mapping of the `job_title` field. The distribution is reported below.

**Table 6.5 &mdash; Category mix on the merged dataset.**

| Category | Count | Share |
|---|--:|--:|
| Software Engineering | 1,604 | 71.8% |
| Web Development | 282 | 12.6% |
| Product &amp; Design | 86 | 3.9% |
| Mobile Development | 79 | 3.5% |
| Cybersecurity | 55 | 2.5% |
| DevOps &amp; Cloud | 47 | 2.1% |
| IT Support | 39 | 1.8% |
| Data &amp; AI | 23 | 1.0% |
| QA &amp; Testing | 13 | 0.6% |
| Embedded &amp; Hardware | 6 | 0.3% |

The dominance of *Software Engineering* in this view is partly an artefact of the rule-based classifier, which assigns the default category to titles it cannot confidently route elsewhere. A finer-grained classifier (LLM-driven, trained on the enriched dataset) is identified as future work in Section 8.

### 6.6 Language and Work-Mode Distribution

The description language is dominated by French, as expected for the Algerian market. English is the second written language, ahead of Arabic; mixed-language descriptions exist but are rare.

**Table 6.6 &mdash; Description language mix.**

| Language | Records | Share |
|---|--:|--:|
| (empty description) | 1,055 | 47.2% |
| French | 548 | 24.5% |
| Other | 368 | 16.5% |
| Arabic | 154 | 6.9% |
| English | 103 | 4.6% |
| Mixed | 6 | 0.3% |

Among records with an explicit work-mode label, **89%** are on-site, **8%** are hybrid, and only **7%** are explicitly remote. Most records (81%) leave the field unlabeled, which prevents a precise remote-share estimate.

### 6.7 RAG Retrieval Examples

The retrieval pipeline was sanity-tested end-to-end against a set of representative natural-language questions. For each query, the top-`k=8` chunks were inspected; in every case at least the top-`3` were thematically appropriate. Three illustrative examples are documented below.

> **Q: "Which sectors are hiring the most in Algeria?"** The retriever returns three aggregate fact chunks (sector summary, top companies, top categories) and five job chunks from records that mention sector explicitly. The generator answers in three sentences listing **Telecom**, **Banking &amp; Finance**, and **ESN/IT Consulting** as the top three sectors, citing the corresponding records.

> **Q: "I am a junior Python developer, where should I apply?"** The retriever returns eight job chunks whose description mentions Python and either "junior" or "débutant accepté". The generator answers in four sentences naming three concrete employers from the retrieved chunks and noting that most opportunities are in Alger.

> **Q: "Are remote roles growing?"** The retriever returns the trends aggregate fact chunk and several remote-tagged job chunks. The generator answers in three sentences observing that remote share is small in absolute terms but has been increasing over the last quarters.

### 6.8 Runtime Characteristics

The end-to-end pipeline runs on a single laptop. The table below reports indicative wall-clock durations measured on a 16 GB Windows machine.

**Table 6.8 &mdash; Indicative runtimes.**

| Stage | Wall-clock |
|---|---|
| Emploitic scraper (full sweep, ~30 keywords) | 25 &mdash; 40 minutes |
| Ouedkniss scraper (~500 cards) | 12 &mdash; 18 minutes |
| `merge_clean.py` on 2,234 records | < 5 seconds |
| NLP enrichment, smoke test (30 rows) | ~90 seconds |
| NLP enrichment, full pass (~1,180 rows with descriptions) | 50 &mdash; 70 minutes |
| Dashboard aggregation | < 5 seconds |
| RAG index build (sentence-transformers on CPU) | 3 &mdash; 5 minutes |
| FastAPI cold start | < 2 seconds |
| RAG chat answer (Ollama qwen2.5:7b after warmup) | 3 &mdash; 5 seconds |

### 6.9 Limitations of the Evaluation

Three limitations of the present evaluation should be acknowledged explicitly. First, no salary distribution can be reported because fewer than five per cent of Algerian IT advertisements publish a salary band; the dashboard surfaces this gap rather than fabricating numbers. Second, only the merged dataset has been used for the present run; the NLP-enriched dataset will improve the completeness of *skills*, *sector*, *education_level*, and *contract_type* once the enrichment notebook has been executed against the entire corpus. Third, the RAG answers have been inspected qualitatively but no quantitative answer-quality metric (BLEU, ROUGE, expert grading) has been computed; doing so requires a labeled question-answer set that is left as future work.

---
## 7. Deliverable Presentation

The final deliverable consists of three independently-runnable components &mdash; the data pipeline, the FastAPI back end, and the React front end &mdash; that together form a single demoable system.

### 7.1 Running the System

The three components are started in three separate terminals. A copy-paste-ready command sequence is shown below.

```bash
# 1. Local LLM (one-time pull, then keep running in the background)
ollama serve &
ollama pull qwen2.5:7b

# 2. Refresh the dataset and the dashboard aggregates
python scripts/processing/merge_clean.py
python scripts/processing/nlp_enrich.py --limit 30   # optional smoke test
python -m notebooks.lib.dashboard_aggregates

# 3. Build the RAG vector index
python -m backend.services.chatbot.index_builder

# 4. Back end
cd backend
cp .env.example .env
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 5. Front end (in a second terminal)
cd frontend
npm install
npm run dev   # http://localhost:5173
```

A health check at `http://localhost:8000/api/health` confirms that the dataset is loaded, the RAG index is built, and the LLM backend is configured. The auto-generated Swagger UI lives at `http://localhost:8000/docs`.

### 7.2 User Interface

The front end exposes ten routes accessible from the persistent sidebar.

| Route | Page | Purpose |
|---|---|---|
| `/` | Executive overview | KPI cards, three flagship charts, recent insights |
| `/market` | Market explorer | Filterable table over the full job corpus |
| `/skills` | Skills analysis | Top skills, radar by category, treemap by group |
| `/companies` | Companies | Leaderboard, employer spotlight cards |
| `/locations` | Locations | Algeria SVG map with per-wilaya counts |
| `/salaries` | Salary insights | Honest "no public data" page with the caveat explained |
| `/trends` | Hiring trends | Eighteen-month time series with seasonality commentary |
| `/storytelling` | Storytelling | Five-chapter scroll narrative with stat highlights |
| `/assistant` | AI Assistant | Chat UI on top of the RAG pipeline, with quick prompts |
| `/dataset` | About the dataset | Sources, methodology, schema, caveats |

> **Screenshots placeholder**: include images of each route in the report appendix (one screenshot per page, captioned). The frontend renders identically without the back end through its mock-data layer, which simplifies the screenshot session.

### 7.3 Demo Script for the Defense

A fifteen-minute demonstration can be structured around the following five beats: (1) open `/` and walk through the KPI cards while explaining the underlying data; (2) move to `/locations` to highlight the geographic centralization on Alger; (3) move to `/skills` to discuss the dominant technologies; (4) move to `/assistant` and ask three pre-prepared questions to demonstrate the RAG pipeline answering in English even when the corpus is mostly French; (5) close on `/dataset` to acknowledge the limitations and outline the future work.

> **Advice**: record a screen capture of the same script as a backup video, as instructed by the supervisor, in case of technical issues on the day of the defense.

---

## 8. Conclusion and Future Work

### 8.1 Summary

This project has produced a complete data product for the Algerian IT job market, from raw acquisition to a conversational analytical interface. The pipeline integrates seven cooperating modules over a shared file-based contract: five web scrapers, a deterministic cleaning and merging stage, an LLM-driven enrichment stage, an aggregation stage, a FastAPI back end, a RAG chatbot, and a React analytics front end. Together they materialize a unified corpus of **2,234 unique IT job advertisements** from **389 employers** across **41 wilayas**, exposed both as ten precomputed dashboard aggregates and as a natural-language assistant grounded in **1,192 indexed chunks** &mdash; **1,179** at the job level and **13** at the aggregate level.

### 8.2 Contributions

The work makes four distinct contributions identified in the introduction. First, a multi-source ingestion pipeline specialized for the Algerian context, with a particular focus on the Emploitic scraper and its JSON-LD-driven parser. Second, a unified twenty-two-column schema with per-source normalizers, a wilaya alias dictionary, and a three-pass deduplication strategy that collapses cross-source duplicates while preserving distinct postings. Third, a privacy-respecting NLP enrichment layer that recovers structured fields from free-form descriptions through a local LLM and obeys a never-overwrite merge rule. Fourth, a grounded RAG chatbot with multilingual retrieval, English-only generation, and a deterministic rule fallback that keeps the API available even when the LLM is unreachable.

### 8.3 Limitations

Three limitations of the present system must be acknowledged in the spirit of scientific honesty. First, the absolute volume of the corpus (≈ 2,200 records) is modest compared with commercial aggregators that index tens of thousands of postings; this is a direct consequence of restricting the project to the Algerian IT segment and to publicly accessible sources. Second, fewer than five per cent of Algerian IT advertisements publish a salary band, which precludes a defensible salary distribution and leaves two dashboard aggregates intentionally empty. Third, the RAG generator has been evaluated qualitatively but not against a labeled question-answer benchmark, so the answer-quality figures reported in this report are anecdotal.

### 8.4 Future Work

Five directions are identified for future work, ordered by expected impact. **(a) Salary panel**: complement the scraping pipeline with a community-sourced salary panel (anonymized self-reports), which would unlock the two currently-empty salary aggregates and would be the single highest-impact addition. **(b) Quantitative RAG evaluation**: build a labeled benchmark of fifty to one hundred question-answer pairs and score the generator with retrieval@k and answer-grading metrics. **(c) Better category classifier**: replace the rule-based category mapping with a zero-shot LLM classifier on the enriched dataset, which is expected to reduce the unjustified dominance of *Software Engineering*. **(d) Streaming chat**: replace the synchronous `/api/chat` endpoint with a Server-Sent-Events stream so that the front end displays the answer token by token. **(e) Scheduled scraping**: orchestrate the scrapers with a periodic scheduler so that the dataset is refreshed weekly without manual intervention, paired with a diff-based change report.

---

## 9. References

The report requires at least ten IEEE-style references. The list below is left empty; the search keywords provided in Section 3 should be used to locate the appropriate primary sources. A suggested skeleton is included to indicate the expected coverage.

```
[1]  Skills extraction from job postings — BERT-based NER. (search: "skills extraction BERT job posting")
[2]  Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", NeurIPS 2020. (search: "Lewis 2020 retrieval-augmented generation")
[3]  Reimers & Gurevych, "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks", EMNLP 2019. (search: "Reimers Gurevych sentence-BERT")
[4]  Touvron et al., "LLaMA: Open and Efficient Foundation Language Models", arXiv 2023. (search: "Touvron LLaMA 2023")
[5]  Qwen team, "Qwen Technical Report", 2024. (search: "Qwen 2024 technical report")
[6]  ESCO taxonomy specification. (search: "ESCO taxonomy specification European Commission")
[7]  Labor market mining from web sources — survey paper. (search: "labor market mining web survey")
[8]  Algeria digital economy report (recent year). (search: "Algeria digital economy report 2023 OR 2024")
[9]  FastAPI documentation / Pydantic v2 paper. (search: "FastAPI Pydantic web framework")
[10] React 18 concurrent rendering / Vite build tool reference. (search: "React 18 Vite build tool")
[11] Playwright official documentation. (search: "Playwright browser automation Microsoft")
[12] Ollama runtime architecture. (search: "Ollama local LLM runtime")
[13] Schema.org JobPosting specification. (search: "Schema.org JobPosting JSON-LD")
[14] Web scraping ethics and `robots.txt`. (search: "web scraping ethics robots.txt research")
[15] A recent Algerian / MENA labor-market study. (search: "Algeria labor market analysis 2023 OR 2024 OR 2025")
```

> **IEEE citation format example**:
> `[1] A. Author and B. Author, "Title of the paper," Journal Name, vol. X, no. Y, pp. Z1–Z2, Year.`
> `[2] C. Author, "Title of conference paper," in Proc. CONF, City, Year, pp. 100–108.`

---

## 10. Appendices

### Appendix A &mdash; Project Tree

```
.
├── data/
│   ├── raw/                          input scrapes (json, csv, session, seen-checkpoints)
│   ├── processed/                    per-source cleaned CSVs + nlp checkpoint
│   └── final/
│       ├── algeria_it_jobs_merged.json     deterministic merge of all sources
│       ├── algeria_it_jobs_enriched.json   LLM-filled version (when notebook is run)
│       └── dashboard/                10 precomputed aggregate JSONs
├── notebooks/
│   ├── data_merging_and_cleaning.ipynb     thin wrapper around merge_clean.py
│   ├── nlp_enrichment.ipynb                 thin wrapper around nlp_enrich.py
│   ├── EDA_BRIEF.md                          dataset reality + caveats
│   └── lib/
│       └── dashboard_aggregates.py          aggregator that emits dashboard/*.json
├── scripts/
│   ├── run_all_scrapers.py                  Windows-safe asyncio driver
│   ├── scrapers/
│   │   ├── scraping_emploitic.py            JSON-LD + Toutes/Pour-toi
│   │   ├── scraping_ouedkniss.py            Playwright async
│   │   ├── scraping_telegram.py             Telethon
│   │   ├── scraping_rekrute.py              Playwright async
│   │   └── scraping_trustme.py              Playwright async
│   └── processing/
│       ├── merge_clean.py                   unified-schema merger + dedup
│       └── nlp_enrich.py                    local-LLM enrichment driver
├── backend/
│   ├── main.py                              FastAPI app with /api/health
│   ├── .env.example
│   ├── routers/                             jobs.py · analytics.py · chatbot.py
│   └── services/
│       ├── data_service.py
│       ├── chat_service.py
│       └── chatbot/
│           ├── index_builder.py             builds vectors.npy + chunks.pkl
│           ├── retriever.py                 top-k cosine retrieval
│           └── generator.py                 multi-backend prompt + rule fallback
├── frontend/                                React + Vite + TS dashboard
└── README.md                                this document
```

### Appendix B &mdash; Unified Schema (22 columns)

| # | Column | Type | Origin |
|--:|---|---|---|
| 1 | `job_id` | string | hash or scraper-provided |
| 2 | `job_title` | string | scraper |
| 3 | `company` | string | scraper / enrichment |
| 4 | `wilaya` | string | normalized by alias dictionary |
| 5 | `city` | string | scraper |
| 6 | `work_mode` | enum {onsite, remote, hybrid, unknown} | scraper / enrichment |
| 7 | `contract_type` | enum (CDI, CDD, Stage, Freelance, …) | scraper / enrichment |
| 8 | `experience_level` | enum {Junior, Mid, Senior, Lead} | scraper / enrichment |
| 9 | `experience_years` | integer | scraper / enrichment |
| 10 | `posted_date` | ISO date | parsed |
| 11 | `end_date` | ISO date | parsed |
| 12 | `source` | enum | scraper |
| 13 | `url` | string | scraper |
| 14 | `raw_description` | string | scraper |
| 15 | `keyword` | string | search keyword that surfaced the record |
| 16 | `language` | enum {french, english, arabic, mixed, other, empty} | regex heuristic |
| 17 | `scraped_date` | ISO date | scraper |
| 18 | `education_level` | string | scraper / enrichment |
| 19 | `sector` | string | scraper / enrichment |
| 20 | `skills` | array&lt;string&gt; | scraper / enrichment |
| 21 | `description_html` | string | Emploitic only |
| 22 | `logo_url` | string | Emploitic only |

### Appendix C &mdash; LLM Enrichment Prompt (verbatim)

```
You are extracting structured information from a job posting.

Output ONE JSON object and NOTHING else. No prose, no markdown, no code fences.

Schema (use null when not stated or unclear):
{
  "company":          string | null,
  "wilaya":           string | null,    // Algerian province e.g. "Alger", "Oran", "Setif"
  "city":             string | null,    // commune / sub-city
  "work_mode":        "onsite" | "remote" | "hybrid" | null,
  "contract_type":    "CDI" | "CDD" | "Stage" | "Freelance" | "Internship" | "Apprenticeship" | null,
  "experience_level": "Junior" | "Mid" | "Senior" | "Lead" | null,
  "experience_years": integer | null,
  "education_level":  string | null,
  "sector":           string | null,
  "skills":           [string]
}

Rules:
- Only what is EXPLICITLY in the text. Do not invent.
- Stage / Stagiaire / Internship → experience_level = "Junior", contract_type = "Stage", experience_years = 0.
- "Confirmé" / "Senior" / "Expérimenté" → experience_level = "Senior".
- "Débutant" / "Junior" / "Sans expérience" → experience_level = "Junior", experience_years = 0.
- "Télétravail" / "à distance" / "remote" → work_mode = "remote".
- "Hybride" / "mixte" → work_mode = "hybrid".
- Skills must be technical (Python, AWS, etc.), NOT soft skills.

JOB POSTING (truncated to first 2000 chars):
"""
<job description here>
"""
```

### Appendix D &mdash; RAG System Prompt (verbatim)

```
You are a market-intelligence analyst answering questions about the Algerian
IT job market.

Voice and tone:
- Neutral and analytical. State what the data shows, not what the reader should do.
- Confident when the context supports a claim, honest when it does not.

Output rules (MANDATORY):
- ALWAYS reply in English. The source data is mixed French / English / Arabic;
  translate as needed. Never reply in French or Arabic.
- 3-6 sentences. No preamble. Just answer.
- Cite specific numbers, company names, wilayas, or skills when the CONTEXT
  contains them. Wrap key figures in **bold**.
- If the CONTEXT does not contain enough information to answer, say so in one
  sentence and suggest a related question the data CAN answer.
- Use Markdown bullets only when listing 3+ comparable items.
- Never invent companies, salary figures, or growth percentages that aren't
  in the CONTEXT.
```

### Appendix E &mdash; Search Keywords for the Bibliography

Use the following search strings on Google Scholar / IEEE Xplore / ACM Digital Library to locate the recent (2020-2025) references required by the report.

- *retrieval-augmented generation NLP*
- *Lewis 2020 RAG NeurIPS*
- *Sentence-BERT Reimers Gurevych 2019*
- *MiniLM multilingual sentence embedding*
- *Qwen2.5 technical report*
- *LLaMA Touvron 2023*
- *job posting NER BERT skills extraction*
- *ESCO taxonomy job postings information extraction*
- *labor market mining web scraping survey*
- *Playwright browser automation*
- *Schema.org JobPosting JSON-LD job board structured data*
- *Algeria digital economy 2023 2024 IT labor market*
- *MENA Middle East North Africa labor market analytics*
- *Ollama local large language model runtime*
- *FastAPI Pydantic Python web framework*
- *web scraping ethics robots.txt research data*

### Appendix F &mdash; Reproducibility Checklist

| Item | Status | Location |
|---|---|---|
| Raw scrape files | committed under `data/raw/` |
| Merged dataset | regenerated by `python scripts/processing/merge_clean.py` |
| Enriched dataset | regenerated by `python scripts/processing/nlp_enrich.py --resume` |
| Dashboard aggregates | regenerated by `python -m notebooks.lib.dashboard_aggregates` |
| RAG vector index | regenerated by `python -m backend.services.chatbot.index_builder` |
| Back-end version | `app.version = "2.1.0"` reported by `GET /api/health` |
| Python version | 3.10+ |
| Node.js version | 18+ |
| LLM | Ollama qwen2.5:7b (`ollama pull qwen2.5:7b`) |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |

---

*End of report.*
