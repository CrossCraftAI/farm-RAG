import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { evaluateExemption } from "./evaluate";
import type { SurveyAnswers } from "./types";

const here = dirname(fileURLToPath(import.meta.url));
const scenariosPath = resolve(here, "../../../shared/exemption-scenarios.json");

interface Scenario {
  id: string;
  description: string;
  answers: SurveyAnswers;
  expected: { verdict: string; ruleIds: string[] };
}

const fixture = JSON.parse(readFileSync(scenariosPath, "utf-8")) as {
  thresholds: Record<string, unknown>;
  scenarios: Scenario[];
};

describe("evaluateExemption — shared canonical scenarios", () => {
  it("has scenarios to run", () => {
    expect(fixture.scenarios.length).toBeGreaterThan(0);
  });

  for (const scenario of fixture.scenarios) {
    it(`${scenario.id}: ${scenario.description}`, () => {
      const result = evaluateExemption(scenario.answers);
      expect(result.verdict).toBe(scenario.expected.verdict);
      expect(result.matchedRules.map((r) => r.ruleId).sort()).toEqual(
        [...scenario.expected.ruleIds].sort(),
      );
    });
  }
});

describe("evaluateExemption — determinism & shape", () => {
  it("is deterministic for identical input", () => {
    const answers: SurveyAnswers = {
      entityType: "produce_farm",
      handlesFtlFood: "yes",
      produce3yrAvgUsd: 20000,
      salesChannels: ["wholesale_distribution"],
    };
    expect(evaluateExemption(answers)).toEqual(evaluateExemption(answers));
  });

  it("always returns a disclaimer", () => {
    const result = evaluateExemption({ entityType: "distributor", handlesFtlFood: "yes" });
    expect(result.disclaimer).toMatch(/not legal advice/i);
  });
});
