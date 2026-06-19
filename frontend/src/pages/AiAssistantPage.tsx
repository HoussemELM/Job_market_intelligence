import { useCallback, useEffect, useRef, useState } from "react";
import { Bot, RotateCcw, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChatInput } from "@/components/chatbot/ChatInput";
import { Message } from "@/components/chatbot/Message";
import { QuickPrompts } from "@/components/chatbot/QuickPrompts";
import { useChatStore } from "@/store/chatStore";
import { chatService } from "@/services/chatService";
import { USE_MOCK } from "@/services/api";
import type { ChatMessage, QuickPrompt } from "@/types";

const TYPING_DELAY_MS = 18;

export default function AiAssistantPage() {
  const { messages, isStreaming, append, updateLast, setStreaming, reset } =
    useChatStore();
  const [suggestions, setSuggestions] = useState<QuickPrompt[]>([]);
  const stopFlagRef = useRef(false);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  // Fetch live quick-prompts from the backend on mount. Falls back to
  // bundled defaults silently if /api/chat/suggestions is unreachable
  // (chatService.suggestions handles the network failure for us).
  useEffect(() => {
    let cancelled = false;
    chatService.suggestions().then((prompts) => {
      if (!cancelled) setSuggestions(prompts);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  // Auto-scroll on new messages.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [messages]);

  const send = useCallback(
    async (text: string) => {
      const userMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: "user",
        content: text,
        createdAt: new Date().toISOString(),
      };
      append(userMsg);

      // assistant placeholder
      const placeholder: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: "",
        createdAt: new Date().toISOString(),
        isStreaming: true,
      };
      append(placeholder);
      setStreaming(true);
      stopFlagRef.current = false;

      try {
        // One round-trip to /api/chat — returns reply + references.
        const { reply, references } = await chatService.sendMessage([
          ...messages,
          userMsg,
        ]);

        // Local typing animation by chunking the reply word-by-word so
        // the UX matches the streaming variant even though the wire is
        // a single POST. References are revealed once the typing
        // animation finishes.
        const words = reply.split(" ");
        let buffer = "";
        for (let i = 0; i < words.length; i++) {
          if (stopFlagRef.current) break;
          buffer += (i === 0 ? "" : " ") + words[i];
          updateLast({ content: buffer });
          // Tiny delay — keep it short or the user perceives lag.
          await new Promise((r) => setTimeout(r, TYPING_DELAY_MS));
        }
        // Attach references to the assistant message.
        const normalisedRefs = references.map((r) => ({
          label: r.label,
          href: r.href ?? undefined,
        }));
        updateLast({ content: buffer || reply, references: normalisedRefs });
      } catch (e) {
        updateLast({
          content:
            "Sorry — something went wrong reaching the assistant. Please try again.",
        });
      } finally {
        updateLast({ isStreaming: false });
        setStreaming(false);
      }
    },
    [append, updateLast, setStreaming, messages]
  );

  return (
    <div className="flex flex-col h-[calc(100vh-9rem)]">
      <header className="flex items-start justify-between mb-4">
        <div>
          <Badge variant="secondary" className="mb-2">
            <Bot className="h-3 w-3" /> AI Assistant
            <span className="ml-1.5 rounded bg-accent/15 px-1 py-px text-[9px] font-semibold text-accent">
              Beta
            </span>
          </Badge>
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
            Ask the Algerian IT market
          </h1>
          <p className="text-sm text-muted-foreground">
            Free-form questions about skills, companies, hiring trends,
            wilayas — answered from the indexed dataset.
          </p>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => reset()}
          className="shrink-0"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          New chat
        </Button>
      </header>

      <Card variant="glass" className="flex flex-1 flex-col overflow-hidden">
        <div
          ref={scrollRef}
          className="flex-1 overflow-y-auto px-4 md:px-8 py-6 space-y-5 scrollbar-thin"
        >
          {messages.map((m) => (
            <Message key={m.id} message={m} />
          ))}

          {messages.length === 1 && (
            <div className="pt-2">
              <div className="flex items-center gap-2 mb-3 text-xs uppercase tracking-wider text-muted-foreground">
                <Sparkles className="h-3 w-3" /> Suggested prompts
              </div>
              <QuickPrompts onPick={(t) => send(t)} prompts={suggestions} />
            </div>
          )}
        </div>

        <div className="border-t border-border/60 p-3 md:p-4">
          <ChatInput
            onSend={send}
            isStreaming={isStreaming}
            onStop={() => {
              stopFlagRef.current = true;
            }}
          />
          <p className="mt-2 text-[10px] text-center text-muted-foreground">
            {USE_MOCK
              ? "Responses are served from the local mock layer (VITE_USE_MOCK=true)."
              : "Responses are grounded in the RAG index over the enriched corpus and answered by the local LLM."}
          </p>
        </div>
      </Card>
    </div>
  );
}
