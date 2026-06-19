import { motion } from "framer-motion";
import { Bot, ExternalLink, FileText, User } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types";
import { Markdown } from "./Markdown";
import { TypingIndicator } from "./TypingIndicator";

interface Props {
  message: ChatMessage;
}

export function Message({ message }: Props) {
  const isUser = message.role === "user";
  const refs = message.references ?? [];

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className={cn("flex gap-3", isUser && "flex-row-reverse")}
    >
      <div
        className={cn(
          "shrink-0 grid place-items-center h-8 w-8 rounded-lg text-sm font-medium",
          isUser
            ? "bg-secondary text-secondary-foreground"
            : "bg-gradient-to-br from-primary/30 to-accent/30 text-primary"
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>
      <div
        className={cn(
          "max-w-[680px] rounded-2xl px-4 py-3 border",
          isUser
            ? "bg-primary text-primary-foreground border-primary"
            : "bg-card/70 border-border/60 backdrop-blur"
        )}
      >
        {message.isStreaming && message.content.length === 0 ? (
          <TypingIndicator />
        ) : isUser ? (
          <p className="text-sm leading-relaxed whitespace-pre-wrap">
            {message.content}
          </p>
        ) : (
          <Markdown source={message.content} />
        )}

        {!isUser && refs.length > 0 && (
          <div className="mt-3 pt-3 border-t border-border/40 flex flex-wrap gap-1.5">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground mr-1 self-center">
              Sources
            </span>
            {refs.map((r, i) => {
              const inner = (
                <>
                  {r.href ? (
                    <ExternalLink className="h-2.5 w-2.5" />
                  ) : (
                    <FileText className="h-2.5 w-2.5" />
                  )}
                  <span className="truncate max-w-[180px]">{r.label}</span>
                </>
              );
              return r.href ? (
                <a
                  key={`${r.label}-${i}`}
                  href={r.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 rounded-md border border-border/60 bg-muted/40 px-1.5 py-0.5 text-[10px] hover:bg-muted hover:border-primary/40 transition-colors"
                >
                  {inner}
                </a>
              ) : (
                <span
                  key={`${r.label}-${i}`}
                  className="inline-flex items-center gap-1 rounded-md border border-border/60 bg-muted/40 px-1.5 py-0.5 text-[10px]"
                >
                  {inner}
                </span>
              );
            })}
          </div>
        )}
      </div>
    </motion.div>
  );
}
