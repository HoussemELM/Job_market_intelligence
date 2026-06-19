/**
 * Download the all-wilayas.geojson from fr33dz/Algeria-geojson into public/.
 *
 *   npm run download-geo
 *
 * The file is pinned to the master branch and is ~200 KB.
 *
 * Why we do this once at install time rather than fetching at runtime:
 *   - Works offline at the defense (no internet required)
 *   - Loads instantly (no network round-trip)
 *   - Versioned with the project (deterministic between teammates)
 */
import { writeFile, mkdir } from "node:fs/promises";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const OUT = resolve(__dirname, "..", "public", "algeria-wilayas.geojson");

const SOURCES = [
  // Primary — fr33dz/Algeria-geojson, 58 wilayas, MIT
  "https://raw.githubusercontent.com/fr33dz/Algeria-geojson/master/all-wilayas.geojson",
  // Mirror via jsDelivr in case GitHub raw is blocked
  "https://cdn.jsdelivr.net/gh/fr33dz/Algeria-geojson@master/all-wilayas.geojson",
];

async function tryFetch(url) {
  process.stdout.write(`  trying ${url} ... `);
  try {
    const r = await fetch(url);
    if (!r.ok) {
      console.log(`HTTP ${r.status}`);
      return null;
    }
    const text = await r.text();
    JSON.parse(text); // validate
    console.log(`ok (${(text.length / 1024).toFixed(0)} KB)`);
    return text;
  } catch (e) {
    console.log(`failed: ${e.message}`);
    return null;
  }
}

let data = null;
for (const url of SOURCES) {
  data = await tryFetch(url);
  if (data) break;
}

if (!data) {
  console.error("\n[download-geo] All sources failed. Options:");
  console.error("  1. Download the file manually from:");
  console.error("       https://github.com/fr33dz/Algeria-geojson/blob/master/all-wilayas.geojson");
  console.error("     and save it to: frontend/public/algeria-wilayas.geojson");
  console.error("  2. Or use a VPN if your network blocks GitHub.");
  process.exit(1);
}

await mkdir(dirname(OUT), { recursive: true });
await writeFile(OUT, data, "utf-8");
console.log(`\nSaved -> ${OUT}`);
