import { create } from "zustand";
import type { ChatMessage } from "@/types";
import { chatService } from "@/services/chatService";

/**
 * Chat conversation store.
 *
 * Step 7 spec (locked):
 *   send(content) — append user message, call chatService.sendMessage with
 *   the last 8 messages, append the assistant reply with its references.
 *   On error: keep the user message intact, surface `error` for inline
 *   banner; never crash the page.
 */
interface ChatState {
  messages: ChatMessage[];
  isLoading: boolean;
  isStreaming: boolean;
  error: string | null;
  send: (content: string) => Promise<void>;
  append: (msg: ChatMessage) => void;
  updateLast: (delta: Partial<ChatMessage>) => void;
  setStreaming: (v: boolean) => void;
  clear: () => void;
  reset: () => void;
}

const welcome: ChatMessage = {
  id: "welcome",
  role: "assistant",
  createdAt: new Date().toISOString(),
  content:
    "Salam! I'm your Algerian IT Market Intelligence assistant.\n\n" +
    "Ask me about hiring trends, top skills, leading employers, salary ranges, " +
    "or anything else you'd like to know about the local tech ecosystem.",
};

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [welcome],
  isLoading: false,
  isStreaming: false,
  error: null,

  append: (msg) => set((s) => ({ messages: [...s.messages, msg] })),

  updateLast: (delta) =>
    set((s) => {
      if (s.messages.length === 0) return s;
      const next = [...s.messages];
      next[next.length - 1] = { ...next[next.length - 1], ...delta };
      return { messages: next };
    }),

  setStreaming: (v) => set({ isStreaming: v }),

  send: async (content) => {
    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content,
      createdAt: new Date().toISOString(),
    };
    set((s) => ({
      messages: [...s.messages, userMsg],
      isLoading: true,
      error: null,
    }));
    try {
      // Trim to the last 8 turns per Step 7 spec.
      const history = get().messages.slice(-8);
      const { reply, references } = await chatService.sendMessage(history);
      const assistantMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: reply,
        createdAt: new Date().toISOString(),
        references: references.map((r) => ({
          label: r.label,
          href: r.href ?? undefined,
        })),
      };
      set((s) => ({ messages: [...s.messages, assistantMsg] }));
    } catch (e: unknown) {
      // Keep the user message; just surface the error.
      set({ error: e instanceof Error ? e.message : "Failed to reach the assistant." });
    } finally {
      set({ isLoading: false });
    }
  },

  clear: () => set({ messages: [welcome], isLoading: false, isStreaming: false, error: null }),
  reset: () => set({ messages: [welcome], isLoading: false, isStreaming: false, error: null }),
}));
