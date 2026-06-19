import { Search, SlidersHorizontal, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { MultiSelectFilter } from "./MultiSelectFilter";
import { useFiltersStore } from "@/store/filtersStore";
import { locationsMock } from "@/data/locations";
import { companiesMock } from "@/data/companies";
import { skillsMock } from "@/data/skills";

const CONTRACT_OPTIONS = [
  { value: "CDI", label: "CDI" },
  { value: "CDD", label: "CDD" },
  { value: "Stage", label: "Stage" },
  { value: "Freelance", label: "Freelance" },
  { value: "Alternance", label: "Alternance" },
];
const MODE_OPTIONS = [
  { value: "onsite", label: "On-site" },
  { value: "remote", label: "Remote" },
  { value: "hybrid", label: "Hybrid" },
];
const EXP_OPTIONS = [
  { value: "Junior", label: "Junior" },
  { value: "Mid", label: "Mid-level" },
  { value: "Senior", label: "Senior" },
  { value: "Lead", label: "Lead" },
];
const CATEGORY_OPTIONS = [
  "Software Engineering",
  "Web Development",
  "Mobile Development",
  "Data & AI",
  "DevOps & Cloud",
  "Cybersecurity",
  "Product & Design",
  "QA & Testing",
  "IT Support",
  "Embedded & Hardware",
].map((c) => ({ value: c, label: c }));

export function FilterBar() {
  const { cities, companies, contracts, workModes, experience, categories, skills, search, set, reset, count } =
    useFiltersStore();
  const total = count();

  return (
    <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:flex-wrap">
      <div className="relative flex-1 min-w-[220px] max-w-md">
        <Search className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input
          value={search}
          onChange={(e) => set("search", e.target.value)}
          placeholder="Search title, company, description…"
          className="pl-8"
        />
      </div>
      <div className="flex flex-wrap gap-2">
        <MultiSelectFilter
          label="City"
          options={locationsMock.map((l) => ({ value: l.wilaya, label: l.wilaya, count: l.count }))}
          selected={cities}
          onChange={(v) => set("cities", v)}
        />
        <MultiSelectFilter
          label="Company"
          options={companiesMock.map((c) => ({ value: c.company, label: c.company, count: c.openings }))}
          selected={companies}
          onChange={(v) => set("companies", v)}
        />
        <MultiSelectFilter
          label="Category"
          options={CATEGORY_OPTIONS}
          selected={categories as string[]}
          onChange={(v) => set("categories", v as never)}
        />
        <MultiSelectFilter
          label="Contract"
          options={CONTRACT_OPTIONS}
          selected={contracts as string[]}
          onChange={(v) => set("contracts", v as never)}
        />
        <MultiSelectFilter
          label="Mode"
          options={MODE_OPTIONS}
          selected={workModes as string[]}
          onChange={(v) => set("workModes", v as never)}
        />
        <MultiSelectFilter
          label="Experience"
          options={EXP_OPTIONS}
          selected={experience as string[]}
          onChange={(v) => set("experience", v as never)}
        />
        <MultiSelectFilter
          label="Skills"
          options={skillsMock.slice(0, 30).map((s) => ({ value: s.skill, label: s.skill, count: s.count }))}
          selected={skills}
          onChange={(v) => set("skills", v)}
        />
      </div>
      <div className="flex items-center gap-2 ml-auto">
        <span className="text-xs text-muted-foreground hidden sm:inline-flex items-center gap-1">
          <SlidersHorizontal className="h-3 w-3" />
          {total} active filter{total === 1 ? "" : "s"}
        </span>
        {total > 0 && (
          <Button size="sm" variant="ghost" onClick={reset} className="text-xs">
            <X className="h-3.5 w-3.5" />
            Clear
          </Button>
        )}
      </div>
    </div>
  );
}
