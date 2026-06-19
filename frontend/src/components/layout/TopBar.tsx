import { useMemo } from "react";
import { useLocation } from "react-router-dom";
import { Bell, Menu, Moon, Search, Sun, User } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { NAV_ITEMS } from "@/routes/nav";
import { useTheme } from "@/hooks/useTheme";
import { Breadcrumbs } from "./Breadcrumbs";
import { cn } from "@/lib/utils";

interface TopBarProps {
  onOpenMobileNav: () => void;
}

export function TopBar({ onOpenMobileNav }: TopBarProps) {
  const { pathname } = useLocation();
  const { isDark, toggle } = useTheme();

  const active = useMemo(
    () => NAV_ITEMS.find((n) => n.to === pathname || (n.to !== "/" && pathname.startsWith(n.to))),
    [pathname]
  );

  return (
    <header className={cn("sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border/60", "bg-background/70 backdrop-blur-xl px-4 md:px-6")}>
      <Button variant="ghost" size="icon" className="md:hidden" onClick={onOpenMobileNav} aria-label="Open navigation">
        <Menu className="h-5 w-5" />
      </Button>

      <div className="min-w-0 flex-1">
        <Breadcrumbs />
        <h1 className="truncate text-base font-semibold tracking-tight">{active?.label ?? "Dashboard"}</h1>
      </div>

      <div className="hidden lg:flex relative w-72">
        <Search className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input placeholder="Search jobs, skills, companies…" className="pl-8 bg-card/40" aria-label="Search" />
        <kbd className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-[10px] text-muted-foreground border border-border rounded px-1.5 py-0.5 hidden xl:inline-block">
          ⌘K
        </kbd>
      </div>

      <Button variant="ghost" size="icon" onClick={toggle} aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}>
        {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
      </Button>


      <div className="ml-1 flex items-center gap-2 pl-2 border-l border-border/60">
        <div className="hidden md:block text-right leading-tight">
          <p className="text-xs font-semibold">Analyst</p>
          <p className="text-[10px] text-muted-foreground">DZ.IT Workspace</p>
        </div>
        <div className="grid place-items-center h-9 w-9 rounded-full bg-gradient-to-br from-primary to-accent text-primary-foreground shadow-md shadow-primary/20">
          <User className="h-4 w-4" />
        </div>
      </div>
    </header>
  );
}
