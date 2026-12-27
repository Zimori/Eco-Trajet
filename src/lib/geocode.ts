export interface Suggestion {
  label: string;
  x: number;
  y: number;
}

const MAX_SUGGESTIONS = 5;
// Nominatim allows 1 request per second at most, and no search-as-you-type:
// https://operations.osmfoundation.org/policies/nominatim/
const REQUEST_GAP_MS = 1100;

const cache = new Map<string, Promise<Suggestion[]>>();
let nextRequestAt = 0;

// shortcut: cache and limit are per browser tab, move them behind the API before a public demo
export function searchPlaces(text: string): Promise<Suggestion[]> {
  const query = text.trim().toLowerCase();
  let places = cache.get(query);
  if (!places) {
    places = askNominatim(query);
    cache.set(query, places);
    places.catch(() => cache.delete(query)); // a failed search can be tried again
  }
  return places;
}

async function askNominatim(query: string): Promise<Suggestion[]> {
  const startAt = Math.max(Date.now(), nextRequestAt);
  nextRequestAt = startAt + REQUEST_GAP_MS;
  await new Promise((resolve) => setTimeout(resolve, startAt - Date.now()));
  // leaflet-geosearch needs the browser, so it can't be imported while Next.js renders on the server.
  const { OpenStreetMapProvider } = await import("leaflet-geosearch");
  const provider = new OpenStreetMapProvider({
    params: { "accept-language": "en", countrycodes: "fr,be,ch" },
  });
  const results = await provider.search({ query });
  // Nominatim returns one place several times (city, district, boundary) under the same label.
  const byLabel = new Map<string, Suggestion>();
  for (const { label, x, y } of results) {
    if (!byLabel.has(label)) byLabel.set(label, { label, x, y });
  }
  return [...byLabel.values()].slice(0, MAX_SUGGESTIONS);
}
