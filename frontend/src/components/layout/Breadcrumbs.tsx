import { Link, useLocation } from "react-router-dom";
import { ChevronRight, Home } from "lucide-react";
import { NAV_ITEMS } from "@/routes/nav";

export function Breadcrumbs() {
  const { pathname } = useLocation();
  const active = NAV_ITEMS.find(
    (n) => n.to === pathname || (n.to !== "/" && pathname.startsWith(n.to))
  );

  return (
    <nav
      aria-label="Breadcrumb"
      className="flex items-center gap-1 text-[11px] text-muted-foreground"
    >
      <Link
        to="/"
        className="flex items-center gap-1 hover:text-foreground transition-colors"
      >
        <Home className="h-3 w-3" />
        <span>Home</span>
      </Link>
      {active && active.to !== "/" && (
        <>
          <ChevronRight className="h-3 w-3" />
          <span className="text-muted-foreground/80">{active.group}</span>
          <ChevronRight className="h-3 w-3" />
          <span className="text-foreground/80">{active.label}</span>
        </>
      )}
    </nav>
  );
}
