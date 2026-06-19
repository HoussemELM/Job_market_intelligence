import {
  Brain,
  Building2,
  Globe,
  MapPin,
  Sparkles,
  Wallet,
  type LucideIcon,
} from "lucide-react";
import { motion } from "framer-motion";
import { Card } from "@/components/ui/card";
import { QUICK_PROMPTS } from "@/services/chatService";
import type { QuickPrompt } from "@/types";

const ICONS: Record<string, LucideIcon> = {
  Sparkles,
  MapPin,
  Brain,
  Globe,
  Building2,
  Wallet,
};

interface Props {
  onPick: (text: string) => void;
  /**
   * Optional dynamic prompts list (resolved at runtime from
   * `chatService.suggestions()` against `GET /api/chat/suggestions`).
   * When omitted or empty, falls back to the bundled QUICK_PROMPTS so
   * the panel still renders if the backend is unreachable.
   */
  prompts?: QuickPrompt[];
}

export function QuickPrompts({ onPick, prompts }: Props) {
  const list = prompts && prompts.length > 0 ? prompts : QUICK_PROMPTS;
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
      {list.map((p, i) => {
        const Icon = (p.icon && ICONS[p.icon]) || Sparkles;
        return (
          <motion.button
            key={p.label}
            onClick={() => onPick(p.prompt)}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05, duration: 0.3 }}
            className="text-left"
          >
            <Card
              variant="glass"
              className="p-3 hover-lift group cursor-pointer hover:border-primary/40 transition-colors"
            >
              <div className="flex items-start gap-3">
                <span className="grid place-items-center h-8 w-8 rounded-md bg-primary/10 text-primary shrink-0">
                  <Icon className="h-3.5 w-3.5" />
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-semibold truncate">{p.label}</p>
                  <p className="text-[11px] text-muted-foreground line-clamp-2">
                    {p.prompt}
                  </p>
                </div>
              </div>
            </Card>
          </motion.button>
        );
      })}
    </div>
  );
}
