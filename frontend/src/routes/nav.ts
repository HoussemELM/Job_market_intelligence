import {
  Bot,
  Building2,
  Compass,
  Database,
  LayoutDashboard,
  MapPin,
  Sparkles,
  Telescope,
  TrendingUp,
  Wallet,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  description?: string;
  group: "Overview" | "Explore" | "Storytelling" | "More";
  badge?: string;
}

export const NAV_ITEMS: NavItem[] = [
  { to: "/",                 label: "Dashboard",         icon: LayoutDashboard, group: "Overview",     description: "Executive snapshot" },
  { to: "/market",           label: "Market Overview",   icon: Compass,         group: "Explore",       description: "Interactive exploration" },
  { to: "/skills",           label: "Skills Analysis",   icon: Sparkles,        group: "Explore",       description: "Technology demand" },
  { to: "/companies",        label: "Companies",         icon: Building2,       group: "Explore",       description: "Top hiring employers" },
  { to: "/locations",        label: "Locations",         icon: MapPin,          group: "Explore",       description: "Regional hiring map" },
  { to: "/salaries",         label: "Salary Insights",   icon: Wallet,          group: "Explore",       description: "Pay distribution" },
  { to: "/trends",           label: "Hiring Trends",     icon: TrendingUp,      group: "Explore",       description: "Time-series analysis" },
  { to: "/storytelling",     label: "Storytelling",      icon: Telescope,       group: "Storytelling",  description: "Guided narrative" },
  { to: "/assistant",        label: "AI Assistant",      icon: Bot,             group: "Storytelling",  description: "Ask the market", badge: "Beta" },
  { to: "/dataset",          label: "About Dataset",     icon: Database,        group: "More",          description: "Sources & methodology" },
];
