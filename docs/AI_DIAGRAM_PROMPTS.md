# AI Image-Generator Prompts for Project Diagrams

Two ready-to-paste prompts for AI image generators. Both are optimized for
**Ideogram 2.0** (recommended) or **GPT-4o image generation**. Render text
labels best with those tools; avoid Midjourney / Stable Diffusion for these
diagrams because their text rendering is unreliable.

For each prompt, set **aspect ratio = 16:9** (landscape) and **quality = high**.

---

## Prompt 1 — Pipeline / Data-Flow Diagram

> Use this one to show the END-TO-END WORKFLOW: how data moves from the
> scraped sources all the way to the dashboard and the chatbot.

```
A high-resolution professional technical flow diagram for a final-year
university data engineering project, designed for a scientific report
defense. Clean infographic style, flat design, minimalist, 4K quality,
white background, soft drop shadows, modern sans-serif font (Inter style),
all text crisp and legible.

The diagram reads LEFT TO RIGHT in SEVEN sequential numbered stages,
connected by clean dark-blue arrows. Each stage is a rounded rectangle
card with a colored top band, a clear title in bold, a small icon, and a
one-line description underneath.

Use this exact color palette:
- Background: white (#FFFFFF)
- Primary deep blue: #1E3A8A (card top bands for odd stages and arrows)
- Accent teal: #0EA5E9 (card top bands for even stages)
- Soft gray (#F1F5F9) inside cards
- Text dark: #0F172A
- Highlights amber: #F59E0B (for the AI/LLM stages only)

Render exactly seven stages in this order, each labeled with the stage
number and title shown below:

Stage 1: "DATA SOURCES" — icon: globe/website. Description: "Emploitic,
Ouedkniss, Telegram, LinkedIn, Rekrute, TrustMe".

Stage 2: "WEB SCRAPERS" — icon: spider/crawler. Description: "Playwright
async + Telethon. Per-source Python modules, resumable checkpoints".

Stage 3: "RAW DATA" — icon: stacked file. Description: "JSON and CSV files
under data/raw/. 2,234 unique IT job postings collected".

Stage 4: "CLEANING & MERGING" — icon: filter. Description: "Unified
22-column schema. Wilaya normalisation. Three-pass deduplication".

Stage 5 (amber band): "NLP ENRICHMENT (LOCAL LLM)" — icon: brain/AI chip.
Description: "Qwen2.5-7B via Ollama. Extracts skills, sector, experience.
Never overwrites existing values".

Stage 6: "EDA & AGGREGATION" — icon: bar chart. Description: "10
precomputed JSON aggregates: KPIs, skills, companies, locations, trends,
heatmap".

Stage 7 (split into two side-by-side sub-cards joined by a brace):
  Sub-card 7a: "FASTAPI BACKEND" — icon: server. Description: "13
  endpoints. Read-only. OpenAPI docs at /docs".
  Sub-card 7b (amber band): "RAG CHATBOT" — icon: chat bubble. Description:
  "Sentence-transformer retrieval + local LLM generation. English-only
  answers grounded in 1,192 indexed chunks".

After Stage 7, a final wide card spans the bottom of the canvas labeled:
"REACT DASHBOARD — 10 pages: Overview, Market, Skills, Companies,
Locations, Trends, Storytelling, Assistant, Dataset" with arrows from
both 7a and 7b leading into it.

Title at the top of the canvas in large bold dark-blue letters:
"Algerian IT Job Market Intelligence — End-to-End Data Pipeline".

Small footer at the bottom-right in light gray: "University of Blida 1 —
Data Science Engineering — 2025/2026".

Do NOT add any decorative people, photographs, or generic stock-art
illustrations. Keep the diagram purely schematic, technical, and
professional. Every text label must be spelled exactly as written above.
```

---

## Prompt 2 — System Architecture Diagram

> Use this one to show the LAYERED ARCHITECTURE: components grouped by
> responsibility, with the technology choices visible at a glance.

```
A high-resolution professional system architecture diagram for a final-year
university data engineering project, designed for a scientific report
defense. Clean isometric-flat infographic style, technical illustration,
4K quality, white background, modern sans-serif font (Inter style), all
text crisp and legible. Horizontal layered layout.

The diagram shows FIVE horizontal layers stacked vertically, each layer is
a wide rounded rectangle with a colored left edge and a section title on
the left. Inside each layer, individual components are smaller rounded
boxes arranged side by side. Components in a layer are connected to
components in the layer below by thin dark arrows. A vertical "Data Flow"
arrow runs along the right edge of the canvas pointing downwards.

Use this exact color palette:
- Background: white (#FFFFFF)
- Layer 1 edge: deep indigo (#3730A3)
- Layer 2 edge: blue (#1E3A8A)
- Layer 3 edge: teal (#0EA5E9)
- Layer 4 edge: amber (#F59E0B) — AI layer highlight
- Layer 5 edge: green (#10B981)
- Component box fill: very light gray (#F8FAFC)
- Text: dark (#0F172A)
- Arrows: dark gray (#475569)

Render exactly five layers in this order from top to bottom:

LAYER 1 — "DATA ACQUISITION LAYER":
Six small component boxes side by side, each with a globe icon and a label:
"Emploitic Scraper", "Ouedkniss Scraper", "Telegram Scraper",
"LinkedIn Export", "Rekrute Scraper", "TrustMe Scraper".
Subtitle on the right: "Playwright async · Telethon · python-dotenv".

LAYER 2 — "DATA PROCESSING LAYER":
Three component boxes:
"Cleaning & Merging (merge_clean.py — 22-col schema)",
"LLM Enrichment (nlp_enrich.py — Qwen2.5-7B via Ollama)",
"EDA Aggregation (dashboard_aggregates.py — 10 JSONs)".
Subtitle on the right: "Pandas · Regex · Local LLM".

LAYER 3 — "DATA STORAGE LAYER":
Three cylinder icons labeled:
"Raw JSON / CSV (data/raw/)",
"Merged + Enriched JSON (data/final/)",
"Vector Index (vectors.npy + chunks.pkl)".
Subtitle on the right: "File-based, no database required".

LAYER 4 — "AI & SERVICE LAYER" (amber band — highlighted as the AI layer):
Four component boxes:
"FastAPI Backend (13 REST endpoints)",
"Sentence-Transformers Retriever (all-MiniLM-L6-v2)",
"Ollama Local LLM (qwen2.5:7b)",
"RAG Orchestrator (prompt assembly + fallback)".
Subtitle on the right: "Python 3.10 · FastAPI · NumPy".

LAYER 5 — "PRESENTATION LAYER":
Two component boxes side by side:
"React Analytics Dashboard (10 pages, Recharts + Nivo)",
"AI Assistant Chat UI (RAG-grounded answers in English)".
Subtitle on the right: "React 18 · Vite · TypeScript · TailwindCSS".

Title at the top of the canvas in large bold dark-blue letters:
"System Architecture — Algerian IT Job Market Intelligence".

Add a small legend in the bottom-left corner with three lines, each a
colored square followed by the label: "Deterministic pipeline" (blue),
"AI / LLM components" (amber), "User-facing layer" (green).

Small footer at the bottom-right in light gray: "University of Blida 1 —
Computer Science Department — Data Science Engineering 4th year".

Do NOT add any decorative people, photographs, or generic stock-art
illustrations. Every text label must be spelled exactly as written above.
The diagram must look like a publication-quality technical figure suitable
for an academic report.
```

---

## Practical Tips for Getting a Good Result

1. **Generate 4 variations** if the tool allows it — text rendering is
   stochastic, the best take is rarely the first one.
2. **If text is garbled**, regenerate with a slight prompt tweak: rephrase
   "Stage 1: DATA SOURCES" as `Stage 1 titled DATA SOURCES` etc. Some
   generators handle quotes vs. unquoted labels differently.
3. **If the diagram looks too busy**, generate Prompt 1 and Prompt 2
   separately as two different figures in the report (one in Section 4,
   one in Section 5) rather than asking for a single mega-diagram.
4. **For the report**, export at 1920×1080 or higher and convert to a
   high-DPI PNG/SVG so the labels stay sharp when the report is printed.
5. **Backup plan**: if every AI generation has unreadable labels, take the
   best one and manually re-typeset the labels in Figma, Excalidraw, or
   PowerPoint. The AI gives you the visual scaffold; clean text comes
   from the post-editing.

---

## Prompt 3 — UML Sequence Diagram (Figure 3 — RAG chatbot query flow)

> Use this one for Section 4.5 of the report. Shows time-ordered
> interactions between the seven components when a single end-user
> question travels from the chat box to the answer being rendered.

```
A high-resolution professional UML sequence diagram for a final-year
university Data Science Engineering project. Title: "Figure 3 — Sequence
Diagram of the RAG Chatbot Query Flow". Aspect ratio 16:9. Clean technical
drawing style, dark-navy and black line-art on a pure white background,
modern sans-serif font (Inter style), all text crisp and legible at 4K.
Time flows STRICTLY top to bottom. No decorative elements, no photos —
strictly a UML sequence diagram.

Seven vertical LIFELINES laid out left to right across the top of the
canvas, each shown as a rectangular header box with a centered title and
a vertical DASHED line extending downward to the bottom of the diagram.
Names exactly as written:

  Lifeline 1: "User"             subtitle: "Browser"
  Lifeline 2: "React Frontend"   subtitle: "AiAssistantPage.tsx"
  Lifeline 3: "FastAPI Router"   subtitle: "/api/chat"
  Lifeline 4: "Chat Service"     subtitle: "chat_service.py"
  Lifeline 5: "Retriever"        subtitle: "sentence-transformers + vectors.npy"
  Lifeline 6: "Generator"        subtitle: "generator.py"
  Lifeline 7: "Ollama LLM"       subtitle: "qwen2.5:7b @ localhost:11434"

Between the lifelines draw horizontal MESSAGE ARROWS in this exact order
from top to bottom. Solid arrows with filled arrowheads for synchronous
calls, dashed arrows with open arrowheads for return messages. Each call
must show a thin VERTICAL ACTIVATION BAR (slim dark-navy rectangle) on
the recipient's lifeline spanning the duration of its work.

   1. User -> React Frontend:       "type question + click Send"
   2. React Frontend -> FastAPI:    "POST /api/chat  { messages: [...] }"
                                    annotation: "HTTP / JSON"
   3. FastAPI -> Chat Service:      "answer(last_user_msg, history)"
   4. Chat Service -> Retriever:    "retrieve(query, k=8)"
   5. Retriever -> Retriever:       "encode(query)  // 384-D vector"  (self-call)
   6. Retriever -> Retriever:       "cosine_sim(vectors)  // top-k partial sort"
   7. Retriever --> Chat Service:   "8 chunks (job + fact)"  (dashed return)
   8. Chat Service -> Generator:    "generate(question, chunks, history)"
   9. Generator -> Generator:       "assemble_prompt()  // sys + 8 chunks + 4 history turns"
  10. Generator -> Ollama LLM:      "POST /api/generate { model, prompt }"
                                    annotation: "format=json  num_predict=600"
  11. Ollama LLM --> Generator:     "English answer text"
                                    annotation: "≈ 3 – 5 s"
  12. Generator --> Chat Service:   "answer string"
  13. Chat Service --> FastAPI:     "{ reply, references }"
  14. FastAPI --> React Frontend:   "200 OK { reply, references }"
  15. React Frontend --> User:      "render answer + citation chips"

After step 14 draw an "alt" UML COMBINED FRAGMENT — a labelled rectangle
overlaying the right half of the diagram, with a small tab at the top-left
reading "alt" in bold. Inside, two compartments separated by a dashed
horizontal line:

  Upper compartment label (italic): "[Ollama reachable]"
      -> messages 10..13 (Ollama happy path) belong here.

  Lower compartment label (italic): "[Ollama unreachable — timeout / connection error]"
      a) Generator -> Generator:   "fallback to _gen_rule(question, chunks)"
                                   "(deterministic keyword routing)"
      b) Generator --> Chat Service: "rule-based English answer (always available)"

Add two UML NOTE boxes (rounded rectangles with a folded top-right corner),
tied by a dashed line to the relevant lifeline:

  Note on Retriever:
      "Index: 1,179 job chunks + 13 aggregate fact cards
       Embedding model: sentence-transformers/all-MiniLM-L6-v2 (384-D)
       Top-k = 8, normalised cosine similarity"

  Note on Generator:
      "System prompt: English-only, neutral analytical voice,
       3-6 sentences, cite numbers in **bold**, no hallucinations,
       never overwrite the context."

Strict color palette:
  - Outlines, arrows, activation bars : dark navy (#1E3A8A)
  - Lifeline boxes fill              : very light blue (#EFF6FF)
  - Lifeline dashed lines            : medium gray (#94A3B8)
  - "alt" fragment outline           : amber (#F59E0B) — distinguishes
                                       the fallback branch from the happy path
  - Note boxes fill                  : pale yellow (#FEF3C7)
  - All text                         : dark navy (#0F172A)

Title at the top of the canvas in large bold dark-navy letters:
"Figure 3 — Sequence Diagram of the RAG Chatbot Query Flow"

Subtitle directly under the title in medium-gray italic 11pt:
"Single end-user query, from POST /api/chat to rendered answer."

Footer at the bottom-right in light gray italic 10pt:
"University of Blida 1 · Data Science Engineering · 2025-2026"

Rules the AI must obey:
  - Render strictly as a UML sequence diagram. No 3D effects, no glow.
  - Every label must be spelled exactly as written above.
  - All arrows are straight and horizontal; never cross diagonally.
  - Chronological order is preserved top-to-bottom.
  - Activation bars align with the messages they correspond to: they
    start when the lifeline receives a synchronous call and end when it
    returns.
  - Generous whitespace between consecutive messages so labels stay
    readable. Publication-quality figure for an academic report.
```

**Practical tips for this one specifically:**

- Sequence diagrams have *a lot* of text. Use **Ideogram 2.0** — it's the
  only generator that reliably renders this many crisp labels.
- If the AI struggles with the "alt" fragment (it's a more advanced UML
  construct), generate it without and add the fragment in **Figma** or
  **PowerPoint** afterwards — that's where most academic figures get
  their final polish anyway.
- Export at 1920×1080 minimum. Sequence diagrams print poorly when text
  is anti-aliased at low DPI.
