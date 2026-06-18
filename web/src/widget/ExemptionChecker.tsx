// Embeddable FSMA 204 exemption checker.
//
// Mounts a Tally form, listens for its submission, computes the verdict with the
// dependency-free engine, and renders the result inline. No backend, no API keys.

import { useEffect, useMemo, useState } from "react";
import { evaluateExemption } from "../exemption/evaluate";
import type { ExemptionResult, SurveyAnswers, Verdict } from "../exemption/types";
import {
  loadTallyEmbeds,
  mapTallyFields,
  parseTallyMessage,
  type TallySubmissionPayload,
} from "./tally";

export interface ExemptionCheckerProps {
  /** Tally form id, e.g. "wAbCdE". */
  tallyFormId: string;
  /** Override the default Tally-field → SurveyAnswers mapping. */
  mapAnswers?: (payload: TallySubmissionPayload) => SurveyAnswers;
  /** Optional callback when a verdict is computed (e.g. analytics / lead capture). */
  onResult?: (result: ExemptionResult, answers: SurveyAnswers) => void;
  /** Primary CTA shown after the verdict. */
  cta?: { label: string; href: string };
  className?: string;
}

const VERDICT_COPY: Record<Verdict, { title: string; tone: string }> = {
  exempt: { title: "Likely exempt", tone: "#16794a" },
  partially_exempt: { title: "Partially exempt", tone: "#9a6700" },
  not_exempt: { title: "Likely subject to the rule", tone: "#b42318" },
  needs_review: { title: "Needs review", tone: "#475467" },
};

export function ExemptionChecker({
  tallyFormId,
  mapAnswers = mapTallyFields,
  onResult,
  cta,
  className,
}: ExemptionCheckerProps) {
  const [result, setResult] = useState<ExemptionResult | null>(null);

  useEffect(() => {
    loadTallyEmbeds();
  }, [tallyFormId]);

  useEffect(() => {
    function onMessage(event: MessageEvent) {
      const payload = parseTallyMessage(event.data);
      if (!payload) return;
      const answers = mapAnswers(payload);
      const computed = evaluateExemption(answers);
      setResult(computed);
      onResult?.(computed, answers);
    }
    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, [mapAnswers, onResult]);

  const verdictCopy = useMemo(() => (result ? VERDICT_COPY[result.verdict] : null), [result]);

  return (
    <section
      className={className}
      aria-label="FSMA 204 exemption checker"
      style={{ maxWidth: 640 }}
    >
      {!result && (
        <iframe
          data-tally-src={`https://tally.so/embed/${tallyFormId}?alignLeft=1&transparentBackground=1`}
          loading="lazy"
          width="100%"
          height={500}
          frameBorder={0}
          title="FSMA 204 exemption questionnaire"
        />
      )}

      {result && verdictCopy && (
        <div role="status" aria-live="polite" style={{ lineHeight: 1.5 }}>
          <h3 style={{ color: verdictCopy.tone, margin: "0 0 0.5rem" }}>{verdictCopy.title}</h3>

          {result.matchedRules.length > 0 && (
            <ul style={{ paddingLeft: "1.1rem" }}>
              {result.matchedRules.map((rule) => (
                <li key={rule.ruleId} style={{ marginBottom: "0.5rem" }}>
                  <strong>{rule.label}</strong> ({rule.subsection})
                  <div>{rule.rationale}</div>
                  <a href={rule.citation.sourceUrl} target="_blank" rel="noopener noreferrer">
                    FDA source
                  </a>
                </li>
              ))}
            </ul>
          )}

          {result.nextSteps.length > 0 && (
            <>
              <p style={{ fontWeight: 600, marginBottom: "0.25rem" }}>Next steps</p>
              <ul style={{ paddingLeft: "1.1rem" }}>
                {result.nextSteps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ul>
            </>
          )}

          {cta && (
            <p>
              <a
                href={cta.href}
                style={{
                  display: "inline-block",
                  padding: "0.5rem 1rem",
                  background: verdictCopy.tone,
                  color: "#fff",
                  borderRadius: 6,
                  textDecoration: "none",
                }}
              >
                {cta.label}
              </a>
            </p>
          )}

          <p style={{ fontSize: "0.8rem", color: "#667085", marginTop: "1rem" }}>
            {result.disclaimer}
          </p>
          <button type="button" onClick={() => setResult(null)} style={{ fontSize: "0.8rem" }}>
            Start over
          </button>
        </div>
      )}
    </section>
  );
}
