// @farmersfront/fsma204-exemption — public package entry.
//
// Two import surfaces:
//   - the engine (pure, dependency-free, server- or browser-usable)
//   - the React widget (Tally embed + verdict UI)
export * from "./exemption";
export { ExemptionChecker, type ExemptionCheckerProps } from "./widget/ExemptionChecker";
export {
  loadTallyEmbeds,
  mapTallyFields,
  parseTallyMessage,
  type TallyField,
  type TallySubmissionPayload,
} from "./widget/tally";
