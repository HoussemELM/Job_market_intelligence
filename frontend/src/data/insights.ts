import type { StoryInsight } from "@/types";

/**
 * Narrative insights surfaced across the storytelling page and
 * Dashboard summary. Curated from the EDA findings.
 */
export const storyInsights: StoryInsight[] = [
  {
    id: "centralized-hiring",
    title: "Hiring is heavily centralised in Alger",
    body:
      "Alger captures more than 60% of all IT openings in Algeria, with Oran a distant second. The remaining 17 wilayas contribute less than a quarter of the market combined — a familiar pattern across emerging tech ecosystems where the capital aggregates capital, talent and infrastructure.",
    metric: { label: "of jobs are in Alger", value: "61%" },
    tone: "neutral",
  },
  {
    id: "web-stack-dominates",
    title: "JavaScript and React dominate web opportunities",
    body:
      "Web roles still drive the largest share of postings. Among them, JavaScript appears in 8 of every 10 listings, while React leads the framework race, narrowly ahead of Angular and well ahead of Vue.",
    metric: { label: "web jobs cite React", value: "57%" },
    tone: "positive",
  },
  {
    id: "ai-emerging",
    title: "Data & AI roles are the fastest-growing segment",
    body:
      "Although still niche by volume, Data & AI postings are growing more than twice as fast as the market average. Python, Pandas, PyTorch and TensorFlow surge in skill demand year-over-year.",
    metric: { label: "YoY growth in AI roles", value: "+48%" },
    tone: "positive",
  },
  {
    id: "remote-doubling",
    title: "Remote-friendly listings have nearly doubled",
    body:
      "Remote work was a rounding error in early 2024. Today it represents close to a third of all postings — a meaningful shift driven by international clients hiring through ESN intermediaries.",
    metric: { label: "of new listings are remote-friendly", value: "32%" },
    tone: "positive",
  },
  {
    id: "salary-opacity",
    title: "Salary remains the market's biggest blind spot",
    body:
      "Fewer than 9% of listings publish a salary range. The dashboard surfaces an estimated distribution derived from community surveys, but transparency remains a key gap for both junior candidates and employer benchmarking.",
    metric: { label: "of listings disclose salary", value: "8.7%" },
    tone: "warning",
  },
  {
    id: "stage-vs-cdi",
    title: "Internships outnumber full-time engineering CDIs",
    body:
      "Stage contracts dominate junior IT entry, particularly for web and mobile. Mid-level and senior CDIs are concentrated in telecom, banking, and a handful of scaling startups (Yassir, Temtem, Wassla).",
    metric: { label: "junior postings are internships", value: "54%" },
    tone: "neutral",
  },
];
