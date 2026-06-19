import { create } from "zustand";
import type { JobFilters } from "@/types";

/**
 * Single source of truth for /market page filter state.
 *
 * Constraint (Step 6 spec, locked):
 *   - setFilter(key, value) MUST reset page to 1.
 *   - reset() MUST also reset page=1 and pageSize=20.
 *   - Components consume the store snapshot directly; they never duplicate
 *     filter state in local useState.
 */
interface FiltersState extends JobFilters {
  page: number;
  pageSize: number;
  // generic typed setter — used by FilterBar checkbox lists
  setFilter: <K extends keyof JobFilters>(key: K, value: JobFilters[K]) => void;
  // legacy name kept for components that still import `set`/`toggleIn`
  set: <K extends keyof JobFilters>(key: K, value: JobFilters[K]) => void;
  toggleIn: <
    K extends "cities" | "companies" | "contracts" | "workModes" | "experience" | "categories" | "skills"
  >(
    key: K,
    value: JobFilters[K][number]
  ) => void;
  setPage: (page: number) => void;
  setPageSize: (size: number) => void;
  reset: () => void;
  resetFilters: () => void;
  count: () => number;
}

const empty: JobFilters = {
  cities: [],
  companies: [],
  contracts: [],
  workModes: [],
  experience: [],
  categories: [],
  skills: [],
  search: "",
  dateRange: { from: null, to: null },
};

const initialPagination = { page: 1, pageSize: 20 };

export const useFiltersStore = create<FiltersState>((set, get) => ({
  ...empty,
  ...initialPagination,

  setFilter: (key, value) =>
    set({ [key]: value, page: 1 } as Partial<FiltersState>),

  set: (key, value) =>
    set({ [key]: value, page: 1 } as Partial<FiltersState>),

  toggleIn: (key, value) =>
    set((s) => {
      const list = s[key] as unknown as Array<typeof value>;
      const exists = list.includes(value);
      const next = exists ? list.filter((x) => x !== value) : [...list, value];
      return { [key]: next, page: 1 } as Partial<FiltersState>;
    }),

  setPage: (page) => set({ page }),
  setPageSize: (pageSize) => set({ pageSize, page: 1 }),

  reset: () => set({ ...empty, ...initialPagination }),
  resetFilters: () => set({ ...empty, ...initialPagination }),

  count: () => {
    const s = get();
    return (
      s.cities.length +
      s.companies.length +
      s.contracts.length +
      s.workModes.length +
      s.experience.length +
      s.categories.length +
      s.skills.length +
      (s.search ? 1 : 0) +
      (s.dateRange.from || s.dateRange.to ? 1 : 0)
    );
  },
}));
