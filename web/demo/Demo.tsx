// Interactive demo of the deterministic engine. Drives evaluateExemption directly
// from a plain form (no Tally form needed yet); in production the ExemptionChecker
// widget feeds the same engine from a Tally submission.
import { useMemo, useState } from "react";
import {
  evaluateExemption,
  type EntityType,
  type FtlStatus,
  type SalesChannel,
  type SurveyAnswers,
  type Verdict,
} from "../src/exemption";
import scenarioData from "../../shared/exemption-scenarios.json";

const ENTITY_TYPES: EntityType[] = [
  "produce_farm",
  "other_farm",
  "rfe",
  "restaurant",
  "fishing_vessel",
  "manufacturer_processor",
  "distributor",
];

const CHANNELS: SalesChannel[] = [
  "direct_consumer",
  "direct_to_rfe_restaurant",
  "wholesale_distribution",
];

const VERDICT_TONE: Record<Verdict, string> = {
  exempt: "#16794a",
  partially_exempt: "#9a6700",
  not_exempt: "#b42318",
  needs_review: "#475467",
};

const VERDICT_LABEL: Record<Verdict, string> = {
  exempt: "Likely exempt",
  partially_exempt: "Partially exempt",
  not_exempt: "Likely subject to the rule",
  needs_review: "Needs review",
};

const EMPTY: SurveyAnswers = {
  entityType: "produce_farm",
  handlesFtlFood: "yes",
  ftlCategories: [],
  produce3yrAvgUsd: null,
  salesChannels: [],
  rfeFullTimeEquivEmployees: null,
  downstreamKillStep: false,
  rarelyConsumedRawVariety: false,
  shellfishUnderNssp: false,
  farmToSchoolProgram: false,
};

const scenarios = scenarioData.scenarios as Array<{
  id: string;
  description: string;
  answers: SurveyAnswers;
}>;

const card: React.CSSProperties = {
  background: "#fff",
  borderRadius: 10,
  padding: "1.25rem 1.5rem",
  boxShadow: "0 1px 3px rgba(16,24,40,0.1)",
};
const row: React.CSSProperties = { margin: "0.6rem 0", display: "block" };
const num = (v: string): number | null => (v === "" ? null : Number(v));

export function Demo() {
  const [a, setA] = useState<SurveyAnswers>({ ...EMPTY });
  const set = (patch: Partial<SurveyAnswers>) => setA((prev) => ({ ...prev, ...patch }));
  const result = useMemo(() => evaluateExemption(a), [a]);

  const toggleChannel = (c: SalesChannel) =>
    set({
      salesChannels: a.salesChannels?.includes(c)
        ? a.salesChannels.filter((x) => x !== c)
        : [...(a.salesChannels ?? []), c],
    });

  return (
    <main style={{ maxWidth: 920, margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ marginBottom: 0 }}>FSMA 204 exemption checker</h1>
      <p style={{ color: "#667085", marginTop: 4 }}>
        Deterministic verdict from the dependency-free engine. Same inputs → same result.
      </p>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.25rem" }}>
        <section style={card}>
          <h2 style={{ marginTop: 0, fontSize: "1rem" }}>Your operation</h2>

          <label style={row}>
            Entity type
            <br />
            <select
              value={a.entityType}
              onChange={(e) => set({ entityType: e.target.value as EntityType })}
            >
              {ENTITY_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>

          <label style={row}>
            Do you handle any food on the Food Traceability List?
            <br />
            <select
              value={a.handlesFtlFood}
              onChange={(e) => set({ handlesFtlFood: e.target.value as FtlStatus })}
            >
              <option value="yes">yes</option>
              <option value="no">no</option>
              <option value="unsure">unsure</option>
            </select>
          </label>

          <label style={row}>
            3-year average produce value (USD)
            <br />
            <input
              type="number"
              value={a.produce3yrAvgUsd ?? ""}
              onChange={(e) => set({ produce3yrAvgUsd: num(e.target.value) })}
            />
          </label>

          <fieldset style={{ ...row, border: "1px solid #eaecf0", borderRadius: 6 }}>
            <legend>Sales channels</legend>
            {CHANNELS.map((c) => (
              <label key={c} style={{ display: "block" }}>
                <input
                  type="checkbox"
                  checked={a.salesChannels?.includes(c) ?? false}
                  onChange={() => toggleChannel(c)}
                />{" "}
                {c}
              </label>
            ))}
          </fieldset>

          <label style={row}>
            RFE full-time-equivalent employees
            <br />
            <input
              type="number"
              value={a.rfeFullTimeEquivEmployees ?? ""}
              onChange={(e) => set({ rfeFullTimeEquivEmployees: num(e.target.value) })}
            />
          </label>

          {(
            [
              ["downstreamKillStep", "Food undergoes a downstream kill step"],
              ["rarelyConsumedRawVariety", "Variety is rarely consumed raw"],
              ["shellfishUnderNssp", "Raw bivalve molluscan shellfish under NSSP"],
              ["farmToSchoolProgram", "Sold/donated to a farm-to-school program"],
            ] as const
          ).map(([key, label]) => (
            <label key={key} style={{ display: "block", margin: "0.3rem 0" }}>
              <input
                type="checkbox"
                checked={Boolean(a[key])}
                onChange={(e) => set({ [key]: e.target.checked } as Partial<SurveyAnswers>)}
              />{" "}
              {label}
            </label>
          ))}

          <button type="button" onClick={() => setA({ ...EMPTY })} style={{ marginTop: 8 }}>
            Reset
          </button>
        </section>

        <section style={card}>
          <h2 style={{ marginTop: 0, fontSize: "1rem" }}>Result</h2>
          <div
            style={{
              fontSize: "1.3rem",
              fontWeight: 700,
              color: VERDICT_TONE[result.verdict],
            }}
          >
            {VERDICT_LABEL[result.verdict]}
          </div>

          {result.matchedRules.map((r) => (
            <div key={r.ruleId} style={{ margin: "0.75rem 0" }}>
              <strong>{r.label}</strong> ({r.subsection}, {r.scope})
              <div style={{ color: "#475467", fontSize: "0.9rem" }}>{r.rationale}</div>
              <a href={r.citation.sourceUrl} target="_blank" rel="noopener noreferrer">
                FDA source
              </a>
            </div>
          ))}

          {result.nextSteps.length > 0 && (
            <>
              <p style={{ fontWeight: 600, marginBottom: 4 }}>Next steps</p>
              <ul style={{ marginTop: 0 }}>
                {result.nextSteps.map((s, i) => (
                  <li key={i} style={{ fontSize: "0.9rem" }}>
                    {s}
                  </li>
                ))}
              </ul>
            </>
          )}

          <p style={{ fontSize: "0.75rem", color: "#98a2b3" }}>{result.disclaimer}</p>
        </section>
      </div>

      <section style={{ ...card, marginTop: "1.25rem" }}>
        <h2 style={{ marginTop: 0, fontSize: "1rem" }}>Load a canonical scenario</h2>
        <p style={{ color: "#667085", fontSize: "0.85rem", marginTop: 0 }}>
          These are the same fixtures the TS and Python test suites assert against.
        </p>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          {scenarios.map((s) => (
            <button
              key={s.id}
              type="button"
              title={s.description}
              onClick={() => setA({ ...EMPTY, ...s.answers })}
            >
              {s.id}
            </button>
          ))}
        </div>
      </section>
    </main>
  );
}
