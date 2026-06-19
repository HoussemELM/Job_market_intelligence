import { NavLink } from "react-router-dom";
import { motion } from "framer-motion";
import { ChevronLeft, ChevronRight, Sparkles } from "lucide-react";
import { NAV_ITEMS, type NavItem } from "@/routes/nav";
import { cn } from "@/lib/utils";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

const GROUPS: NavItem["group"][] = ["Overview", "Explore", "Storytelling", "More"];

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
  mobile?: boolean;
}

export function Sidebar({ collapsed, onToggle, mobile }: SidebarProps) {
  return (
    <TooltipProvider delayDuration={120}>
      <motion.aside
        initial={false}
        animate={{ width: collapsed ? 76 : 256 }}
        transition={{ duration: 0.25, ease: "easeOut" }}
        className={cn(
          "relative flex flex-col h-full border-r border-border/60 bg-card/40 backdrop-blur-xl",
          mobile && "border-0"
        )}
      >
        <BrandHeader collapsed={collapsed} />

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6 scrollbar-thin">
          {GROUPS.map((group) => {
            const items = NAV_ITEMS.filter((i) => i.group === group);
            if (!items.length) return null;
            return (
              <div key={group} className="space-y-1">
                {!collapsed && (
                  <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-muted-foreground/70">
                    {group}
                  </p>
                )}
                {items.map((item) => (
                  <NavRow key={item.to} item={item} collapsed={collapsed} />
                ))}
              </div>
            );
          })}
        </nav>

        <FooterPanel collapsed={collapsed} />

        {!mobile && (
          <button
            onClick={onToggle}
            className="absolute -right-3 top-20 z-10 grid h-6 w-6 place-items-center rounded-full border border-border bg-card text-muted-foreground shadow-sm hover:text-foreground hover:bg-secondary transition"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
          </button>
        )}
      </motion.aside>
    </TooltipProvider>
  );
}

function BrandHeader({ collapsed }: { collapsed: boolean }) {
  return (
    <NavLink
      to="/"
      className={cn(
        "flex items-center gap-3 h-16 border-b border-border/60 px-4",
        collapsed && "justify-center px-0"
      )}
    >
      <div className="relative">
        <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-primary via-primary to-accent grid place-items-center text-primary-foreground font-bold shadow-lg shadow-primary/20">
          DZ
        </div>
        <span className="absolute -bottom-0.5 -right-0.5 h-2 w-2 rounded-full bg-accent ring-2 ring-card animate-pulse-soft" />
      </div>
      {!collapsed && (
        <div className="leading-tight">
          <p className="text-sm font-semibold tracking-tight">DZ.IT Intelligence</p>
          <p className="text-[10px] font-medium uppercase tracking-[0.16em] text-accent">
            Algeria Jobs · EDA
          </p>
        </div>
      )}
    </NavLink>
  );
}

function NavRow({ item, collapsed }: { item: NavItem; collapsed: boolean }) {
  const Icon = item.icon;
  const link = (
    <NavLink
      to={item.to}
      end={item.to === "/"}
      className={({ isActive }) =>
        cn(
          "group relative flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
          isActive ? "bg-primary/10 text-foreground" : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground",
          collapsed && "justify-center px-0"
        )
      }
    >
      {({ isActive }) => (
        <>
          {isActive && (
            <motion.span
              layoutId="nav-active"
              className="absolute inset-y-1 left-0 w-1 rounded-r-full bg-primary"
            />
          )}
          <Icon
            className={cn(
              "h-[18px] w-[18px] shrink-0",
              isActive ? "text-primary" : "text-muted-foreground group-hover:text-foreground"
            )}
          />
          {!collapsed && <span className="flex-1 truncate">{item.label}</span>}
          {!collapsed && item.badge && (
            <span className="rounded-md bg-accent/15 px-1.5 py-0.5 text-[10px] font-semibold text-accent">
              {item.badge}
            </span>
          )}
        </>
      )}
    </NavLink>
  );

  if (collapsed) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>{link}</TooltipTrigger>
        <TooltipContent side="right">{item.label}</TooltipContent>
      </Tooltip>
    );
  }
  return link;
}

function FooterPanel({ collapsed }: { collapsed: boolean }) {
  if (collapsed) {
    return (
      <div className="border-t border-border/60 p-3 text-center">
        <Sparkles className="mx-auto h-4 w-4 text-accent" />
      </div>
    );
  }
  return (
    <div className="m-3 rounded-xl border border-border/60 bg-gradient-to-br from-primary/10 via-card to-accent/10 p-4">
      <div className="flex items-center gap-2 mb-2">
        <div className="h-7 w-7 grid place-items-center rounded-lg bg-primary/20 text-primary">
          <Sparkles className="h-3.5 w-3.5" />
        </div>
        <p className="text-xs font-semibold">Insight of the week</p>
      </div>
      <p className="text-[11px] leading-relaxed text-muted-foreground">
        Data & AI roles are growing <span className="text-accent font-semibold">+48% YoY</span>, the
        fastest-moving segment in the Algerian market.
      </p>
    </div>
  );
}
