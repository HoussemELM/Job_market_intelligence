import * as React from "react";
import * as PopoverPrimitive from "@radix-ui/react-popover";
import { Check, ChevronDown, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

interface MultiSelectFilterProps {
  label: string;
  options: { value: string; label: string; count?: number }[];
  selected: string[];
  onChange: (next: string[]) => void;
  searchable?: boolean;
  placeholder?: string;
}

export function MultiSelectFilter({
  label,
  options,
  selected,
  onChange,
  searchable = true,
  placeholder = "Search…",
}: MultiSelectFilterProps) {
  const [open, setOpen] = React.useState(false);
  const [query, setQuery] = React.useState("");

  const filtered = React.useMemo(() => {
    if (!query) return options;
    const q = query.toLowerCase();
    return options.filter((o) => o.label.toLowerCase().includes(q));
  }, [options, query]);

  const toggle = (v: string) =>
    onChange(selected.includes(v) ? selected.filter((x) => x !== v) : [...selected, v]);

  return (
    <PopoverPrimitive.Root open={open} onOpenChange={setOpen}>
      <PopoverPrimitive.Trigger asChild>
        <Button
          variant="outline"
          size="sm"
          className={cn(
            "h-9 gap-2 font-normal text-foreground/90",
            selected.length > 0 && "border-primary/60 bg-primary/5"
          )}
        >
          <span className="text-muted-foreground text-xs">{label}</span>
          {selected.length > 0 && (
            <span className="rounded-md bg-primary/20 px-1.5 py-0.5 text-[10px] font-semibold text-primary">
              {selected.length}
            </span>
          )}
          <ChevronDown className="h-3.5 w-3.5 opacity-60" />
        </Button>
      </PopoverPrimitive.Trigger>
      <PopoverPrimitive.Content
        align="start"
        sideOffset={6}
        className={cn(
          "z-50 w-72 rounded-lg border border-border bg-popover p-2 shadow-md",
          "data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=open]:fade-in-0"
        )}
      >
        {searchable && (
          <div className="relative mb-2">
            <Search className="pointer-events-none absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
            <Input
              autoFocus
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={placeholder}
              className="h-8 pl-7"
            />
          </div>
        )}
        <ScrollArea className="h-60">
          <div className="space-y-0.5">
            {filtered.length === 0 && (
              <p className="px-3 py-6 text-center text-xs text-muted-foreground">
                No matches
              </p>
            )}
            {filtered.map((opt) => {
              const checked = selected.includes(opt.value);
              return (
                <button
                  key={opt.value}
                  onClick={() => toggle(opt.value)}
                  className={cn(
                    "flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-sm text-left transition",
                    "hover:bg-secondary",
                    checked && "bg-primary/10 text-foreground"
                  )}
                >
                  <span
                    className={cn(
                      "grid h-4 w-4 place-items-center rounded border border-border",
                      checked && "border-primary bg-primary text-primary-foreground"
                    )}
                  >
                    {checked && <Check className="h-3 w-3" />}
                  </span>
                  <span className="flex-1 truncate">{opt.label}</span>
                  {opt.count != null && (
                    <span className="text-[10px] text-muted-foreground">
                      {opt.count}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </ScrollArea>
        {selected.length > 0 && (
          <button
            onClick={() => onChange([])}
            className="mt-2 w-full rounded-md py-1.5 text-xs text-muted-foreground hover:bg-secondary"
          >
            Clear selection
          </button>
        )}
      </PopoverPrimitive.Content>
    </PopoverPrimitive.Root>
  );
}
