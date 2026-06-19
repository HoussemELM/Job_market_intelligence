import { apiClient, USE_MOCK, unwrap } from "./api";
import { sleep } from "@/lib/utils";
import type { ApiResponse, ChatMessage, QuickPrompt } from "@/types";

/**
 * Chat service — RAG-grounded answers about the Algerian IT job market.
 *
 * Backend contract (locked Step 2):
 *   POST /api/chat
 *     body:     { messages: ChatMessage[] }
 *     response: ApiResponse<{ reply: string; references: { label, href? }[] }>
 *   GET /api/chat/suggestions
 *     response: ApiResponse<QuickPrompt[]>
 *
 * The frontend may keep more fields on each ChatMessage (id, createdAt,
 * isStreaming, references); the backend's ChatMessageIn ignores them.
 */

export interface ChatReply {
  reply: string;
  references: { label: string; href?: string | null }[];
}

const FALLBACK_PROMPTS: QuickPrompt[] = [
  { label: "Most demanded skills", prompt: "Which IT skills are most demanded in Algeria right now?", icon: "Sparkles" },
  { label: "Top hiring cities",    prompt: "Which Algerian cities hire the most IT talent?",              icon: "MapPin" },
  { label: "AI job growth",        prompt: "Are AI and data science roles growing in Algeria?",           icon: "Brain" },
  { label: "Remote opportunities", prompt: "What share of Algerian IT jobs are remote-friendly?",         icon: "Globe" },
  { label: "Top companies",        prompt: "Which Algerian companies are hiring the most engineers?",     icon: "Building2" },
];

const MOCK_RESPONSES: Record<string, string> = {
  skills:
    "Across the 2,234 indexed listings, **JavaScript**, **Python** and **React** lead skill demand.\n\n" +
    "- **Web stack:** JavaScript appears in ~80% of web roles.\n" +
    "- **Cloud:** Docker, Kubernetes and AWS are the fastest-growing infra skills.\n" +
    "- **AI:** PyTorch and TensorFlow show strong YoY growth from a small base.",
  cities:
    "Hiring is highly centralised: **Alger** holds **64.7%** of geo-tagged postings, ahead of **Oran**, **Blida**, and **Boumerdes**.",
  ai:
    "Data & AI is one of the smaller but fastest-growing categories. Local ESN players and fintechs (Yassir, Temtem) are scaling data teams.",
  remote:
    "Among posts that label work mode, **89%** are on-site, **8%** hybrid and **7%** remote. Most posts leave the field unlabeled.",
  companies:
    "Top employers in the corpus: **Icosnet (24)**, **Ooredoo (20)**, **Keep Contact (18)**, **Huawei (18)**, **Djezzy (17)**, **Yassir (16)**.",
  salary:
    "Fewer than 5% of Algerian IT postings publish a salary band — the dashboard surfaces this gap honestly rather than fabricating a distribution.",
};

function pickMockReply(question: string): string {
  const q = question.toLowerCase();
  if (/(skill|technolog|stack|framework|language)/.test(q)) return MOCK_RESPONSES.skills;
  if (/(city|cities|wilaya|location|alger|oran)/.test(q)) return MOCK_RESPONSES.cities;
  if (/(\bai\b|ml|data|machine learning|artificial)/.test(q)) return MOCK_RESPONSES.ai;
  if (/(remote|hybrid|telework|work from home)/.test(q)) return MOCK_RESPONSES.remote;
  if (/(company|companies|employer|hiring|firms)/.test(q)) return MOCK_RESPONSES.companies;
  if (/(salary|pay|wage|compensation|earn|dzd)/.test(q)) return MOCK_RESPONSES.salary;
  return (
    "I can help you explore the Algerian IT job market. Try asking about " +
    "skills, hiring cities, remote share, top employers, or growth trends."
  );
}

export const chatService = {
  /**
   * Send the conversation history and return a single assistant reply.
   * Per the Step 7 spec, callers pass the FULL message history; the
   * service trims to the last 8 turns server-side input via slice(-8).
   */
  async sendMessage(messages: ChatMessage[]): Promise<ChatReply> {
    if (USE_MOCK) {
      await sleep(600 + Math.random() * 400);
      const lastUser =
        [...messages].reverse().find((m) => m.role === "user")?.content ?? "";
      return { reply: pickMockReply(lastUser), references: [] };
    }
    try {
      // Override the default 15s axios timeout: LLM calls can take
      // 5-15s with ChatGPT, and the backend's fallback chain (OpenAI
      // -> Ollama -> rule) can take up to ~60s if both LLMs are slow
      // or unreachable. 90s gives the chain plenty of headroom before
      // the user sees a generic "something went wrong" message.
      const res = await apiClient.post<
        ApiResponse<{ reply: string; references: { label: string; href?: string | null }[] }>
      >("/chat", { messages: messages.slice(-8) }, { timeout: 90_000 });
      return unwrap(res);
    } catch (err) {
      console.error("[chatService] sendMessage failed", err);
      throw err;
    }
  },

  /** Quick-prompt buttons surfaced above the composer. */
  async suggestions(): Promise<QuickPrompt[]> {
    if (USE_MOCK) {
      await sleep(80);
      return FALLBACK_PROMPTS;
    }
    try {
      const res = await apiClient.get<ApiResponse<QuickPrompt[]>>("/chat/suggestions");
      return unwrap(res);
    } catch (err) {
      console.error("[chatService] suggestions failed", err);
      return FALLBACK_PROMPTS;
    }
  },

  /**
   * Streaming variant — backend SSE is future work (report §8.4 D). For
   * now this just chunks the non-streaming reply word-by-word so the
   * existing UI's typing animation keeps working.
   */
  async *sendMessageStream(messages: ChatMessage[]): AsyncGenerator<string> {
    const { reply } = await chatService.sendMessage(messages);
    const words = reply.split(" ");
    for (let i = 0; i < words.length; i++) {
      await sleep(20);
      yield (i === 0 ? "" : " ") + words[i];
    }
  },

  quickPrompts: FALLBACK_PROMPTS,
};

export const QUICK_PROMPTS = FALLBACK_PROMPTS;
