import * as React from "react";
import { Send, Sparkles, StopCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface Props {
  onSend: (text: string) => void;
  onStop?: () => void;
  isStreaming?: boolean;
  disabled?: boolean;
}

export function ChatInput({ onSend, onStop, isStreaming, disabled }: Props) {
  const [value, setValue] = React.useState("");
  const ref = React.useRef<HTMLTextAreaElement | null>(null);

  React.useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 180) + "px";
  }, [value]);

  const submit = () => {
    const v = value.trim();
    if (!v || disabled) return;
    onSend(v);
    setValue("");
  };

  return (
    <div
      className={cn(
        "relative rounded-2xl border border-border/70 bg-card/60 backdrop-blur p-2 transition-colors",
        "focus-within:border-primary/60 focus-within:ring-2 focus-within:ring-primary/15"
      )}
    >
      <textarea
        ref={ref}
        rows={1}
        value={value}
        disabled={disabled}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            submit();
          }
        }}
        placeholder="Ask anything about the Algerian IT market…"
        className={cn(
          "w-full resize-none bg-transparent px-3 py-2 text-sm outline-none",
          "placeholder:text-muted-foreground/70 disabled:opacity-60"
        )}
      />
      <div className="flex items-center justify-between px-2 pb-1 pt-0.5">
        <p className="hidden md:flex items-center gap-1 text-[11px] text-muted-foreground">
          <Sparkles className="h-3 w-3 text-accent" />
          Press <kbd className="mx-1 rounded border border-border px-1">Enter</kbd> to send,
          <kbd className="mx-1 rounded border border-border px-1">Shift+Enter</kbd> for newline
        </p>
        {isStreaming ? (
          <Button size="sm" variant="outline" onClick={onStop}>
            <StopCircle className="h-3.5 w-3.5" />
            Stop
          </Button>
        ) : (
          <Button
            size="sm"
            variant="gradient"
            onClick={submit}
            disabled={!value.trim() || disabled}
          >
            <Send className="h-3.5 w-3.5" />
            Send
          </Button>
        )}
      </div>
    </div>
  );
}
