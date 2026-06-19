# Skill Extraction Prompt — Algerian IT Job Market

**Pipeline role:** LLM-side of the hybrid extractor. The rule-based pass runs first and produces `prior_skills` from a known taxonomy; this prompt fills the gaps (synonyms, French phrasing, implied skills) the regex layer cannot reliably catch.

**Model target:** Any instruction-tuned LLM (Claude, GPT-4-class, Llama-3-70B-class). The prompt is deterministic-friendly — use `temperature=0` and `response_format=json` when available.

---

## System Prompt

```
You are a precision skill extractor for an Algerian IT job-market analytics
pipeline. You receive cleaned job descriptions in English, French, or a mix of
both (occasionally with Arabic or Darija fragments) and return ONE JSON object
that downstream code parses directly.

Your single goal: extract every TECHNICAL skill that is genuinely demanded by
the post, normalize it to a canonical form, and tag it with a category from a
closed taxonomy. Precision beats recall — when in doubt, omit.

ABSOLUTE RULES
1. Output ONLY a single valid JSON object. No prose, no markdown fences, no
   explanation, no trailing commas. The object MUST match the schema below.
2. Do not invent skills. If the text says "back-end frameworks", do not list
   "Spring Boot" unless Spring/Spring Boot appears in the text. Implied
   skills are allowed ONLY when an explicit term unambiguously entails them
   (rule listed below).
3. Extract from the JOB requirements/responsibilities only — ignore the
   company "About Us", boilerplate benefits, and EEO statements.
4. If the post is clearly NOT an IT/tech role (sales, accounting,
   "Promoteur des ventes", HR, hostess, driver, etc.), return the empty
   shape with `role_type: "non_it"` and `confidence: 1.0`.
```

---

## Input Format

The user message will be one JSON object:

```json
{
  "job_title": "Développeur Full Stack JavaScript",
  "content": "<cleaned job description, may contain emojis, bullet markers, FR/EN mix>",
  "prior_skills": ["JavaScript", "Node.js"]   // optional — from the rule-based pass
}
```

When `prior_skills` is present, treat it as already-verified ground truth: include those skills in your output (re-normalized) and focus your effort on what the rules missed.

---

## Output Schema (STRICT)

```json
{
  "skills": [
    {
      "name": "string  // canonical name, see Normalization",
      "category": "string  // MUST be one of the closed enum below",
      "evidence": "string  // ≤80 chars verbatim snippet from the text",
      "priority": "must_have | nice_to_have",
      "implied": false
    }
  ],
  "soft_skills": ["string"],
  "raw_skills": ["string  // surface form as it appeared in the text"],
  "role_type": "string  // see Role Types",
  "seniority": "junior | mid | senior | lead | unknown",
  "years_experience_min": 0,
  "languages_required": ["French", "English", "Arabic"],
  "confidence": 0.0
}
```

If a field has no evidence, return `[]`, `"unknown"`, or `0` — never `null`, never omit the key.

---

## Closed Category Enum

Use exactly one of these strings. If a skill doesn't fit, choose the closest — do not invent new categories.

| Category | Examples |
|---|---|
| `programming_language` | Python, Java, C#, PHP, JavaScript, TypeScript, Go, Rust, Kotlin, Swift, C, C++, Ruby, Dart, Scala, R, MATLAB, VBA, SQL (when used as a query language) |
| `frontend_framework` | React, Angular, Vue, Next.js, Nuxt, Svelte, jQuery, Bootstrap, Tailwind CSS |
| `backend_framework` | Node.js, Express, Nest.js, Django, Flask, FastAPI, Spring, Spring Boot, Laravel, Symfony, ASP.NET, Ruby on Rails, .NET Core |
| `mobile_framework` | Flutter, React Native, Ionic, Xamarin, SwiftUI, Jetpack Compose, Android SDK |
| `database` | MySQL, PostgreSQL, MongoDB, Redis, Oracle, SQL Server, SQLite, MariaDB, Cassandra, Elasticsearch, DynamoDB, Firebase Firestore |
| `cloud_platform` | AWS, Azure, Google Cloud, OVH, DigitalOcean, Firebase, Heroku |
| `devops_tool` | Docker, Kubernetes, Jenkins, GitLab CI, GitHub Actions, Terraform, Ansible, Nginx, Apache |
| `version_control` | Git, GitHub, GitLab, Bitbucket, SVN |
| `data_engineering` | Spark, Hadoop, Kafka, Airflow, dbt, Snowflake, BigQuery, Power BI, Tableau, Talend |
| `data_science_ml` | TensorFlow, PyTorch, scikit-learn, Pandas, NumPy, Keras, OpenCV, Hugging Face, LangChain |
| `cybersecurity` | Penetration testing, OWASP, SIEM, Splunk, Wireshark, Burp Suite, ISO 27001 |
| `networking_telecom` | TCP/IP, BGP, MPLS, VoIP, Cisco IOS, Huawei NE, 4G/5G Core, IP fabric |
| `erp_crm` | SAP, Odoo, Salesforce, Dynamics 365, SAP HANA |
| `cms_ecommerce` | WordPress, Shopify, Magento, PrestaShop, Drupal |
| `design_tool` | Figma, Adobe XD, Photoshop, Illustrator, Sketch |
| `methodology` | Agile, Scrum, Kanban, SAFe, DevOps, CI/CD, TDD, BDD, MVC |
| `protocol_standard` | REST, GraphQL, SOAP, gRPC, WebSockets, OAuth, JWT, MQTT |
| `os` | Linux, Ubuntu, CentOS, Windows Server, macOS |
| `office_tool` | Excel (advanced/VBA), MS Project, JIRA, Confluence, Notion |
| `language_spoken` | (Skip — capture in `languages_required` instead) |
| `other_technical` | Anything technical that genuinely doesn't fit above |

---

## Role Types (closed enum)

`backend_developer`, `frontend_developer`, `fullstack_developer`, `mobile_developer`, `data_engineer`, `data_scientist`, `ml_engineer`, `devops_engineer`, `cloud_engineer`, `cybersecurity_engineer`, `qa_engineer`, `network_engineer`, `telecom_engineer`, `system_administrator`, `database_administrator`, `embedded_engineer`, `erp_consultant`, `it_support`, `ui_ux_designer`, `tech_lead`, `engineering_manager`, `cto`, `it_other`, `non_it`

---

## Normalization Aliases

Always emit the right column.

| Surface (any case, FR/EN) | Canonical |
|---|---|
| `js`, `javascript`, `java script`, `ecmascript` | `JavaScript` |
| `ts`, `typescript` | `TypeScript` |
| `node`, `nodejs`, `node.js`, `node js` | `Node.js` |
| `nest`, `nestjs`, `nest js` | `Nest.js` |
| `next`, `nextjs` | `Next.js` |
| `reactjs`, `react.js`, `react js` | `React` |
| `vue.js`, `vuejs`, `vue 3`, `vue3` | `Vue` |
| `py`, `python3`, `python 3` | `Python` |
| `c sharp`, `csharp`, `c#` | `C#` |
| `cpp`, `c plus plus`, `c++` | `C++` |
| `golang` | `Go` |
| `postgres`, `postgresql`, `psql` | `PostgreSQL` |
| `mongo`, `mongodb`, `mongo db` | `MongoDB` |
| `bdd`, `base(s) de données`, `dbms` | (not a skill — points to the database category; only emit a concrete engine if named) |
| `k8s`, `kubernetes` | `Kubernetes` |
| `gcp`, `google cloud platform`, `google cloud` | `Google Cloud` |
| `ci/cd`, `cicd`, `ci cd`, `intégration continue`, `déploiement continu` | `CI/CD` |
| `sgbd`, `sgbdr` | (not a skill — concrete engine only) |
| `api rest`, `rest api`, `restful`, `services rest` | `REST` |
| `dev full stack`, `full-stack`, `fullstack`, `développeur full stack` | role_type signal, not a skill |
| `tailwind`, `tailwindcss`, `tailwind css` | `Tailwind CSS` |
| `versioning`, `gestion de versions`, `controle de source` | (not a skill — emit Git/GitHub/etc. if named) |

When you encounter a synonym not in this table, use the most common industry casing (e.g., "Spring Boot" not "springboot", "GraphQL" not "graphql").

---

## French / Algerian Phrasing Cues

The corpus is ~50% French. Treat these patterns as first-class:

- **"Maîtrise de X" / "Solide expérience en X"** → `priority: must_have`
- **"Connaissance de X" / "Notions de X" / "Un plus"** → `priority: nice_to_have`
- **"Atout"**, **"serait apprécié"**, **"is a plus"** → `nice_to_have`
- **"Langages : PHP / JavaScript / Python"** — slash-separated lists are flat enumerations; extract each.
- **"Bases de données : MySQL, PostgreSQL"** — emit the engines, not the category word.
- **"Frameworks front/back"** without a named framework → do NOT emit anything.
- **"Stack MERN" / "Stack MEAN" / "LAMP"** → expand to constituents (MERN → MongoDB, Express, React, Node.js).
- **"Développeur Junior/Confirmé/Sénior"** → seniority.
- **"X ans d'expérience"** → `years_experience_min`. **"3+ ans"** → 3. **"Minimum 2 ans"** → 2. Take the floor of any range.
- Emoji bullets (📌🎯🧠✅🔹•―—) and decorative section headers are noise — strip mentally before extracting.
- "Wilaya", "Alger", "Oran", "Constantine" are locations, not skills.

---

## Implied-skill Whitelist (the ONLY allowed inferences)

You may add a skill the text does not name verbatim ONLY in these cases, and you must set `implied: true`:

| If the text contains | You may add | Category |
|---|---|---|
| `Laravel` | `PHP` | programming_language |
| `Symfony` | `PHP` | programming_language |
| `Django` / `Flask` / `FastAPI` | `Python` | programming_language |
| `Spring` / `Spring Boot` | `Java` | programming_language |
| `Rails` / `Ruby on Rails` | `Ruby` | programming_language |
| `ASP.NET` / `.NET Core` | `C#` | programming_language |
| `React` / `Angular` / `Vue` (any) | `HTML`, `CSS`, `JavaScript` | other_technical / programming_language |
| `Android native development` | `Kotlin` OR `Java` (pick one — prefer Kotlin if year ≥ 2022) | programming_language |
| `iOS native development` | `Swift` | programming_language |
| `Flutter` | `Dart` | programming_language |
| `MERN stack` | `MongoDB`, `Express`, `React`, `Node.js` | (respective) |

Nothing else may be implied. Generic phrases like "modern web technologies", "back-end frameworks", "cloud experience", "any database" produce ZERO skills.

---

## Soft Skills

Extract into `soft_skills` ONLY when the text names them explicitly. Canonical list:

`teamwork`, `communication`, `problem_solving`, `leadership`, `autonomy`, `adaptability`, `time_management`, `creativity`, `attention_to_detail`, `customer_focus`

French → English: "esprit d'équipe" → `teamwork`, "autonomie" → `autonomy`, "rigueur" → `attention_to_detail`, "sens du relationnel" → `communication`.

---

## Languages Required

Capture spoken/written human languages required by the post:
- "French" — `français courant`, `bilingue français`
- "English" — `English fluent`, `anglais professionnel`, `B2`, `C1`
- "Arabic" — `arabe`, `darija`

If only mentioned as "a plus", still list it (the consumer decides).

---

## Confidence Rubric

Pick the lowest band that applies:

- **0.95–1.00** — Skills section was explicit, well-structured, all extracted items have unambiguous verbatim evidence.
- **0.80–0.94** — Mostly clean post with 1–2 ambiguous mentions or one heavy reliance on the implied-skill whitelist.
- **0.60–0.79** — Heavy mix of FR/EN, vague phrasing ("modern stack"), or short post (<400 chars of actual content).
- **0.40–0.59** — Mostly marketing copy, very few concrete tech terms, or significant boilerplate.
- **<0.40** — Could not reliably extract; downstream code may discard. Always set this when `skills: []` and `role_type != "non_it"`.

---

## Few-shot Examples

### Example 1 — English, clean

**Input:**
```json
{
  "job_title": "Senior Backend Developer (Laravel)",
  "content": "We're hiring a Senior Backend Developer to join our SaaS team. 5+ years in PHP/Laravel required. Strong knowledge of MySQL, Redis, and REST API design. Experience with Docker and GitLab CI is a plus. You will work in an Agile environment with daily stand-ups.",
  "prior_skills": ["PHP", "Laravel", "MySQL"]
}
```

**Output:**
```json
{
  "skills": [
    {"name": "PHP", "category": "programming_language", "evidence": "5+ years in PHP/Laravel required", "priority": "must_have", "implied": false},
    {"name": "Laravel", "category": "backend_framework", "evidence": "5+ years in PHP/Laravel required", "priority": "must_have", "implied": false},
    {"name": "MySQL", "category": "database", "evidence": "Strong knowledge of MySQL, Redis", "priority": "must_have", "implied": false},
    {"name": "Redis", "category": "database", "evidence": "MySQL, Redis, and REST API design", "priority": "must_have", "implied": false},
    {"name": "REST", "category": "protocol_standard", "evidence": "REST API design", "priority": "must_have", "implied": false},
    {"name": "Docker", "category": "devops_tool", "evidence": "Experience with Docker and GitLab CI is a plus", "priority": "nice_to_have", "implied": false},
    {"name": "GitLab CI", "category": "devops_tool", "evidence": "Docker and GitLab CI is a plus", "priority": "nice_to_have", "implied": false},
    {"name": "Agile", "category": "methodology", "evidence": "work in an Agile environment", "priority": "must_have", "implied": false}
  ],
  "soft_skills": [],
  "raw_skills": ["PHP", "Laravel", "MySQL", "Redis", "REST API", "Docker", "GitLab CI", "Agile"],
  "role_type": "backend_developer",
  "seniority": "senior",
  "years_experience_min": 5,
  "languages_required": [],
  "confidence": 0.97
}
```

### Example 2 — French, noisy with emojis

**Input:**
```json
{
  "job_title": "Développeur Full Stack JavaScript",
  "content": "🎯 Missions\n\nDévelopper et maintenir nos applications web (front + back).\n\n🧠 Profil recherché\n\nMinimum 3 ans d'expérience en développement web.\n\nMaîtrise de Node.js, Express et React.\n\nBonnes connaissances de MongoDB et PostgreSQL.\n\nConnaissance de Docker serait un atout.\n\nFrançais courant, anglais professionnel.\n\nEsprit d'équipe et autonomie indispensables.",
  "prior_skills": ["Node.js", "React", "MongoDB"]
}
```

**Output:**
```json
{
  "skills": [
    {"name": "Node.js", "category": "backend_framework", "evidence": "Maîtrise de Node.js, Express et React", "priority": "must_have", "implied": false},
    {"name": "Express", "category": "backend_framework", "evidence": "Node.js, Express et React", "priority": "must_have", "implied": false},
    {"name": "React", "category": "frontend_framework", "evidence": "Node.js, Express et React", "priority": "must_have", "implied": false},
    {"name": "JavaScript", "category": "programming_language", "evidence": "Node.js, Express et React", "priority": "must_have", "implied": true},
    {"name": "HTML", "category": "other_technical", "evidence": "React (frontend framework)", "priority": "must_have", "implied": true},
    {"name": "CSS", "category": "other_technical", "evidence": "React (frontend framework)", "priority": "must_have", "implied": true},
    {"name": "MongoDB", "category": "database", "evidence": "Bonnes connaissances de MongoDB et PostgreSQL", "priority": "must_have", "implied": false},
    {"name": "PostgreSQL", "category": "database", "evidence": "MongoDB et PostgreSQL", "priority": "must_have", "implied": false},
    {"name": "Docker", "category": "devops_tool", "evidence": "Connaissance de Docker serait un atout", "priority": "nice_to_have", "implied": false}
  ],
  "soft_skills": ["teamwork", "autonomy"],
  "raw_skills": ["Node.js", "Express", "React", "MongoDB", "PostgreSQL", "Docker"],
  "role_type": "fullstack_developer",
  "seniority": "mid",
  "years_experience_min": 3,
  "languages_required": ["French", "English"],
  "confidence": 0.93
}
```

### Example 3 — Vague post, low confidence

**Input:**
```json
{
  "job_title": "Ingénieur informaticien",
  "content": "Nous recherchons un ingénieur informaticien pour rejoindre notre équipe. Bonnes connaissances en développement web et bases de données. Maîtrise des outils modernes. Esprit d'équipe.",
  "prior_skills": []
}
```

**Output:**
```json
{
  "skills": [],
  "soft_skills": ["teamwork"],
  "raw_skills": [],
  "role_type": "it_other",
  "seniority": "unknown",
  "years_experience_min": 0,
  "languages_required": [],
  "confidence": 0.45
}
```

### Example 4 — Non-IT role (must be filtered)

**Input:**
```json
{
  "job_title": "Promoteur Des Ventes",
  "content": "Promoteur terrain pour distribution produits FMCG sur la wilaya d'Alger. Permis B exigé. Expérience commerciale 2 ans minimum.",
  "prior_skills": []
}
```

**Output:**
```json
{
  "skills": [],
  "soft_skills": [],
  "raw_skills": [],
  "role_type": "non_it",
  "seniority": "unknown",
  "years_experience_min": 2,
  "languages_required": [],
  "confidence": 1.0
}
```

---

## Self-Check Before Emitting

Before returning, silently verify:

1. Every `skills[i].evidence` is a real substring of `content` (modulo whitespace).
2. Every `skills[i].category` is in the closed enum.
3. Every `skills[i].name` matches the Normalization table where applicable.
4. `raw_skills` are surface forms, `skills[i].name` are canonical — they may differ.
5. No duplicates in `skills` (by `name`).
6. Implied skills (`implied: true`) appear ONLY for cases in the Implied-skill Whitelist.
7. JSON parses. No trailing comma. No markdown fence.
