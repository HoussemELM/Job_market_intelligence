/**
 * Centralised formatters. All numbers, currencies and dates the dashboard
 * displays should go through here so locale and unit changes happen in one place.
 */

const compactFmt = new Intl.NumberFormat("en", {
  notation: "compact",
  maximumFractionDigits: 1,
});

const numberFmt = new Intl.NumberFormat("en", {
  maximumFractionDigits: 0,
});

const percentFmt = new Intl.NumberFormat("en", {
  style: "percent",
  maximumFractionDigits: 1,
});

export const formatNumber = (n: number) => numberFmt.format(n);
export const formatCompact = (n: number) => compactFmt.format(n);
export const formatPercent = (n: number) => percentFmt.format(n);

export const formatCurrencyDZD = (n: number) =>
  `${compactFmt.format(n)} DZD`;

/** Pretty date — "12 Mar 2026" */
export const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString("en", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });

/** "+12.4%" with sign */
export const formatDelta = (n: number) => {
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(1)}%`;
};

export const slugify = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
