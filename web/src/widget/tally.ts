// Helpers for embedding a Tally form and turning a submission into typed
// SurveyAnswers. The field mapping is intentionally a seam: the default maps by
// Tally field `key`, but a host app can pass its own mapper to ExemptionChecker.

import type {
  EntityType,
  FtlStatus,
  SalesChannel,
  SurveyAnswers,
} from "../exemption/types";

const TALLY_EMBED_SRC = "https://tally.so/widgets/embed.js";

/** A single answered field as delivered in a Tally submission payload. */
export interface TallyField {
  key: string;
  label?: string;
  type?: string;
  value: unknown;
}

export interface TallySubmissionPayload {
  fields: TallyField[];
}

/** Loads the Tally embed script once and (re)hydrates any iframe embeds. */
export function loadTallyEmbeds(): void {
  if (typeof document === "undefined") return;
  const w = window as unknown as { Tally?: { loadEmbeds: () => void } };
  if (w.Tally) {
    w.Tally.loadEmbeds();
    return;
  }
  if (document.querySelector(`script[src="${TALLY_EMBED_SRC}"]`)) return;
  const script = document.createElement("script");
  script.src = TALLY_EMBED_SRC;
  script.async = true;
  document.body.appendChild(script);
}

/** Parses a window `message` event into a Tally submission payload, or null. */
export function parseTallyMessage(data: unknown): TallySubmissionPayload | null {
  if (typeof data !== "string" || !data.includes("Tally.FormSubmitted")) return null;
  try {
    const parsed = JSON.parse(data) as { event?: string; payload?: TallySubmissionPayload };
    if (parsed.event === "Tally.FormSubmitted" && parsed.payload?.fields) {
      return parsed.payload;
    }
  } catch {
    return null;
  }
  return null;
}

const toNumber = (v: unknown): number | null => {
  if (v == null || v === "") return null;
  const n = typeof v === "number" ? v : Number(String(v).replace(/[^0-9.]/g, ""));
  return Number.isFinite(n) ? n : null;
};

const toBool = (v: unknown): boolean => v === true || v === "yes" || v === "Yes" || v === 1;

const asArray = (v: unknown): string[] =>
  Array.isArray(v) ? v.map(String) : v == null || v === "" ? [] : [String(v)];

/**
 * Default mapping: expects the Tally form to use these field keys. Override by
 * passing a custom mapper to ExemptionChecker if your form uses different keys.
 */
export function mapTallyFields(payload: TallySubmissionPayload): SurveyAnswers {
  const byKey = new Map(payload.fields.map((f) => [f.key, f.value]));
  const get = (k: string) => byKey.get(k);

  return {
    entityType: (get("entityType") as EntityType) ?? "distributor",
    handlesFtlFood: (get("handlesFtlFood") as FtlStatus) ?? "unsure",
    ftlCategories: asArray(get("ftlCategories")),
    produce3yrAvgUsd: toNumber(get("produce3yrAvgUsd")),
    salesChannels: asArray(get("salesChannels")) as SalesChannel[],
    rfeFullTimeEquivEmployees: toNumber(get("rfeFullTimeEquivEmployees")),
    downstreamKillStep: toBool(get("downstreamKillStep")),
    rarelyConsumedRawVariety: toBool(get("rarelyConsumedRawVariety")),
    shellfishUnderNssp: toBool(get("shellfishUnderNssp")),
    farmToSchoolProgram: toBool(get("farmToSchoolProgram")),
  };
}
