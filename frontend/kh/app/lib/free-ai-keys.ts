// KH: where free AI keys come from (D39), shown under the AI providers. Checked on the providers' own pages on the
// date below; free tiers change often, so the date shows with the list.

/** The day the list was checked. */
export const FREE_AI_KEYS_DATE = "2026-11-29";

export interface FreeAiKey {
  name: string;
  keyUrl: string; // where the key is made
  baseUrl: string; // what goes into the provider's address field
  note: { de: string; en: string };
  trial?: true; // only credits to try it out, not a lasting free tier
}

/** Gemini's free models for the setup guide: the first is the main provider, the second the reserve (README, step 7). */
export const GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"] as const;
const GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/";

/** What the guide's button fills into the new provider window, so only the key is left to paste; the reserve is a
 * second provider with the same key, made in the same step unless its tick is taken away. */
export const GEMINI_PRESET = {
  name: "Gemini",
  model: GEMINI_MODELS[0],
  baseUrl: GEMINI_URL,
  reserve: { name: "Gemini Reserve", model: GEMINI_MODELS[1] },
};
export type ProviderPreset = typeof GEMINI_PRESET;

export const FREE_AI_KEYS: FreeAiKey[] = [
  {
    name: "Google AI Studio (Gemini)",
    keyUrl: "https://aistudio.google.com/apikey",
    baseUrl: GEMINI_URL,
    note: {
      de: "Liest Fotos; in der EU (EWR), der Schweiz und Großbritannien nutzt Google die Daten nicht zur Verbesserung, anderswo im Gratis-Angebot schon.",
      en: "Reads photos; in the EU (EEA), Switzerland and the UK Google does not use the data to improve its products, elsewhere on the free tier it may.",
    },
  },
  {
    name: "Groq",
    keyUrl: "https://console.groq.com/keys",
    baseUrl: "https://api.groq.com/openai/v1",
    note: {
      de: "Sehr schnell; die feste Antwortform können nur neuere Modelle, Fotos nur das Vorschau-Modell qwen3.8-27b.",
      en: "Very fast; only newer models give the fixed answer form, photos only the preview model qwen3.8-27b.",
    },
  },
  {
    name: "OpenRouter",
    keyUrl: "https://openrouter.ai/settings/keys",
    baseUrl: "https://openrouter.ai/api/v1",
    note: {
      de: "Nur Modelle, deren Name auf „:free“ endet; 50 Anfragen am Tag, 20 pro Minute.",
      en: "Only models whose name ends in \":free\"; 50 requests a day, 20 a minute.",
    },
  },
  {
    name: "SambaNova",
    keyUrl: "https://cloud.sambanova.ai",
    baseUrl: "https://api.sambanova.ai/v1",
    note: {
      de: "Ohne Zahlungsmittel nur gpt-oss-120b und Gemma 4, je 20 Anfragen am Tag.",
      en: "Without a payment method only gpt-oss-120b and Gemma 4, 20 requests a day each.",
    },
  },
  {
    name: "Cloudflare Workers AI",
    keyUrl: "https://dash.cloudflare.com/profile/api-tokens",
    baseUrl: "https://api.cloudflare.com/client/v4/accounts/<ACCOUNT_ID>/ai/v1",
    note: {
      de: "API-Token mit „Workers AI“; statt <ACCOUNT_ID> kommt die Konto-ID in die Adresse; 10.000 „Neurons“ am Tag; die feste Antwortform nur bei einigen Textmodellen.",
      en: "API token with \"Workers AI\"; the account ID replaces <ACCOUNT_ID> in the address; 10,000 \"neurons\" a day; the fixed answer form only with some text models.",
    },
  },
  {
    name: "Z.ai (GLM)",
    keyUrl: "https://z.ai/manage-apikey/apikey-list",
    baseUrl: "https://api.z.ai/api/paas/v4/",
    note: {
      de: "Die Flash-Modelle sind kostenlos, GLM-4.6V-Flash liest auch Fotos; Firma in Singapur, die Daten werden dort verarbeitet.",
      en: "The Flash models are free, GLM-4.6V-Flash also reads photos; a company in Singapore, the data is processed there.",
    },
  },
  {
    name: "Vercel AI Gateway",
    keyUrl: "https://vercel.com/d?to=%2F%5Bteam%5D%2F%7E%2Fai-gateway&title=Go+to+AI+Gateway",
    baseUrl: "https://ai-gateway.vercel.sh/v1",
    note: {
      de: "Monatliches Gratis-Guthaben für ausgewählte Modelle; wer Guthaben kauft, bekommt es nicht mehr.",
      en: "Monthly free credit for selected models; buying credits ends it.",
    },
  },
  {
    name: "Cohere",
    keyUrl: "https://dashboard.cohere.com/api-keys",
    baseUrl: "https://api.cohere.ai/compatibility/v1",
    note: {
      de: "Test-Schlüssel mit 1.000 Anfragen im Monat und 20 pro Minute, zum Ausprobieren gedacht.",
      en: "Trial key with 1,000 requests a month and 20 a minute, meant for trying it out.",
    },
    trial: true,
  },
  {
    name: "NVIDIA",
    keyUrl: "https://build.nvidia.com",
    baseUrl: "https://integrate.api.nvidia.com/v1",
    note: {
      de: "Mit dem kostenlosen NVIDIA-Entwicklerkonto zum Ausprobieren; die Grenzen stehen je Modell auf der Seite.",
      en: "With the free NVIDIA developer account, to try it out; the limits are shown per model on the page.",
    },
    trial: true,
  },
];

/** The places whose address one of the group's providers uses, by name; compared by address without case and last
 * slash, so a provider counts however the address was typed. Lets the list tick off what is already set up. */
export function setUpPlaces(baseUrls: (string | null)[]): Set<string> {
  return new Set(baseUrls.map(freePlace).filter(place => !!place).map(place => place!.name));
}

/** The free place a provider's address belongs to, compared without case and last slash; none for other addresses. */
export function freePlace(baseUrl: string | null): FreeAiKey | undefined {
  const plain = (url: string) => url.trim().toLowerCase().replace(/\/+$/, "");
  return baseUrl ? FREE_AI_KEYS.find(place => plain(place.baseUrl) === plain(baseUrl)) : undefined;
}
