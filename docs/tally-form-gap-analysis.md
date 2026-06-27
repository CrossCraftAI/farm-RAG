# Tally Form — FSMA 204 Exemption Coverage Gap Analysis

> **Form:** <https://tally.so/forms/kdk0dj> | **ID:** `kdk0dj`
> **Last assessed:** 2026-06-25 (post-update)  
> **Original assessment:** 2026-06-25 (pre-update)  
> **Scope:** What the form asks vs. what the FSMA 204 exemption engine actually needs to produce accurate verdicts.

---

## 1. Architecture: How form answers reach the exemption engine

```
Tally form submission
  → Tally webhook POST to n8n
    → n8n forwards JSON to POST /webhooks/tally (Python service)
      → tally_mapping.py translates form fields → SurveyAnswers
        → exemption.py evaluates 9 rules → verdict
```

The Python code never interacts with Tally directly. It passively receives webhook payloads. The mapper (`service/tally_mapping.py`) locates fields by **label substring matching** (e.g., `"annual produce sales" in label.lower()`), resolves option IDs to human-readable text, and maps them into the 10 `SurveyAnswers` inputs the engine expects.

---

## 2. SurveyAnswers: 10 inputs — what the form provides vs. what's missing

| # | Engine input | Type | Form source | Status |
|---|---|---|---|---|
| 1 | `entityType` | enum | Hardcoded `"produce_farm"` | ✅ Farm-only form |
| 2 | `handlesFtlFood` | `yes \| no \| unsure` | Derived from crop question via FTL keyword matching | ✅ 13 of 16 FTL categories covered; "Other" free-text catches edge cases |
| 3 | `ftlCategories` | `string[]` | Derived from crop question | ⚠️ "Fruits" is too generic; tropical/fresh-cut keywords lost |
| 4 | `produce3yrAvgUsd` | `number \| null` | "Annual Produce Sales" dropdown | ✅ **FIXED** — now asks produce-specific revenue with $25k threshold band |
| 5 | `salesChannels` | `string[]` | "Distribution Channel" multi-select | ✅ **FIXED** — all 7 options now mapped |
| 6 | `rfeFullTimeEquivEmployees` | `number \| null` | Not asked (→ `None`) | ✅ Irrelevant for farms |
| 7 | `downstreamKillStep` | `boolean` | "Does the food...undergo a kill step?" | ✅ **FIXED** — new question; conservative (only True when documented) |
| 8 | `rarelyConsumedRawVariety` | `boolean` | "Do you grow...rarely or never consumed raw?" | ✅ **FIXED** — new question |
| 9 | `shellfishUnderNssp` | `boolean` | Auto-derived (`"molluscan_shellfish" in ftlCategories`) | ✅ Shellfish option added to crop list |
| 10 | `farmToSchoolProgram` | `boolean` | "Do you sell or donate...to school meal programs?" | ✅ **FIXED** — new question |

**Before:** 4 of 10 inputs broken or missing. **After:** 2 of 10 have minor gaps (entity type hardcoded, crop keyword coverage).

---

## 3. ✅ RESOLVED — Revenue question now measures the right thing

### Before
The form asked **"Annual Farm Revenue"** (total gross farm income) with bands starting at "Under $250k". The mapper passed this into `produce3yrAvgUsd`, treating all farm revenue as produce revenue. Every diversified farm was misclassified.

### After
The form now asks **"Annual Produce Sales"** with bands: `Under $25,000 / $25,001–$100,000 / $100,001–$500,000 / $500,001–$1,000,000 / More than $1,000,000`. The $25k threshold band is present. The mapper correctly handles bands:
- `≤ $25,000` → small-farm exemption may apply
- `> $25,000` → clearly above threshold
- `$5M+` (open-ended) → treated as too large, no exemption

The total farm revenue question was removed entirely — the form focuses on what the engine needs.

---

## 4. ✅ RESOLVED — Distribution channels all mapped

All 7 channel options now have mapper entries:

| Form option | Engine channel | Before | After |
|---|---|---|---|
| Direct to consumers | `direct_consumer` | ✅ Mapped | ✅ |
| Wholesalers or distributors | `wholesale_distribution` | ✅ Mapped | ✅ |
| National or regional grocery stores | `wholesale_distribution` | ✅ Mapped | ✅ |
| Local grocery stores | `wholesale_distribution` | ❌ Dropped | ✅ |
| Foodservice or institutions | `direct_to_rfe_restaurant` | ❌ Dropped | ✅ |
| Food processors or manufacturers | `wholesale_distribution` | ❌ Dropped | ✅ |
| Other | *(not mapped)* | ❌ Dropped | ❌ Still dropped |

"Other" remains unmapped — no engine channel to assign to an unknown category.

---

## 5. ✅ RESOLVED — Three missing yes/no questions added

| Question | Engine field | Rule unlocked |
|----------|-------------|---------------|
| "Do you grow any varieties...rarely or never consumed raw?" | `rarelyConsumedRawVariety` | §1.1305(e) Full exemption |
| "Do you sell or donate...to school meal programs?" | `farmToSchoolProgram` | §1.1305(l) Partial exemption |
| "Does the food...undergo a kill step...?" | `downstreamKillStep` | §1.1305(d) Partial exemption |

Mapper behavior for kill step is **conservative**: only True when the respondent selects "Yes, and the kill step is documented". "Yes, but I'm not sure about documentation" → False (engine won't grant the exemption without confirmed documentation).

---

## 6. Food Traceability List (FTL) — Category coverage

### Covered (13 of 16 categories)

| FTL category | Form option | Keyword match |
|---|---|---|
| Cucumbers (fresh) | `Cucumbers` | `"cucumber"` |
| Herbs (fresh) | `Herbs` | `"herb"`, `"basil"`, `"cilantro"`, `"parsley"` |
| Leafy greens (fresh & fresh-cut) | `Leafy greens` | `"leafy green"`, `"lettuce"`, `"spinach"`, etc. |
| Melons (fresh) | `Melons` | `"melon"`, `"cantaloupe"`, etc. |
| Peppers (fresh) | `Peppers` | `"pepper"`, `"bell pepper"`, etc. |
| Sprouts (fresh) | `Sprouts` | `"sprout"` |
| Tomatoes (fresh) | `Tomatoes` | `"tomato"` |
| Soft cheeses | `Soft cheeses` | `"soft cheese"`, `"queso fresco"`, etc. |
| Shell eggs | `Shell eggs` | `"shell egg"`, `"eggs"` |
| Nut butters | `Nut butters` | `"nut butter"`, `"peanut butter"`, etc. |
| Finfish | `Finfish` | `"finfish"`, `"tuna"`, `"cod"`, etc. |
| Crustaceans | `Crustaceans (Shrimp, crab, lobster, crawfish)` | `"crustacean"`, `"shrimp"`, etc. |
| Molluscan shellfish | `Molluscan shellfish (Oysters)` | `"molluscan"`, `"shellfish"`, `"oyster"`, etc. |

### Not directly covered (3 categories)

| FTL category | Why | Mitigation |
|---|---|---|
| **Tropical tree fruits** | "Tropical tree fruits" option removed; "Fruits" doesn't match keywords | "Other" free-text: user can type "mango", "papaya", etc. |
| **Fruits & vegetables (fresh-cut)** | "Fruits (fresh-cut)" and "Vegetables other than leafy greens (fresh-cut)" options removed | "Other" free-text if user types "fresh-cut" |
| **RTE deli salads** | Not in crop list | Unlikely for farm respondents |

---

## 7. The 9 exemption rules — reachability status

| Rule | Subsection | Scope | Before | After |
|------|-----------|-------|--------|-------|
| `not_on_ftl` | §1.1305 | Full | ✅ | ✅ |
| `small_produce_farm` | §1.1305(a)(1)(ii) | Full | 🚨 Broken | ✅ Fixed |
| `direct_to_consumer` | §1.1305(b) | Full | ⚠️ Buggy | ✅ Fixed |
| `rarely_consumed_raw` | §1.1305(e) | Full | ❌ | ✅ New question |
| `nssp_shellfish` | §1.1305(f) | Full | ❌ | ✅ Auto-derived |
| `farm_to_school` | §1.1305(l) | Partial | ❌ | ✅ New question |
| `downstream_kill_step` | §1.1305(d) | Partial | ❌ | ✅ New question |
| `fishing_vessel` | §1.1305(m) | Full | ❌ | ❌ Entity type hardcoded |
| `small_rfe` | §1.1305(i) | Full | ❌ | ❌ Entity type hardcoded |

**Before:** 2 of 9 rules reachable (one broken, one buggy).  
**After:** 7 of 9 rules reachable. Remaining 2 require entity type support (non-farm form).

---

## 8. Remaining gaps

| Priority | Issue | Impact | Mitigation |
|----------|-------|--------|------------|
| **Low** | "Fruits" crop option too generic | Won't match FTL keywords for tropical tree fruits or fresh-cut produce | "Other" free-text field catches typed crop names |
| **Low** | Fresh-cut FTL categories have no direct form option | No detection of fresh-cut fruits/veg unless user types "fresh-cut" in "Other" | Acceptable — few farm respondents; "Other" fallback |
| **Low** | "Other" channel not mapped | If someone ONLY selects "Other" as channel, no channels mapped | Near-zero probability |
| **Future** | Entity type hardcoded to `produce_farm` | fishing_vessel + small_rfe rules unreachable | Would need a separate form or entity type question |
| **Future** | RTE deli salads not in form | One FTL category uncovered | Unlikely for farm audience |

---

## 9. Terminology constraints for future form edits

The mapper locates fields by **case-insensitive substring match**. If any of these phrases are removed from a field label, the mapper will silently return `None` for that field:

| Must appear in label | Field |
|----------------------|-------|
| `first name` | First Name |
| `last name` | Last Name |
| `email` | Email |
| `phone number` | Phone |
| `state of your main farm` | State |
| `farm size` | Farm Size |
| `annual produce sales` | Revenue (produce-specific) |
| `main crop type` | Crops |
| `preferred unit` | Volume unit |
| `shipping volume (lbs)` | Volume (lbs) |
| `shipping volume (bushels)` | Volume (bushels) |
| `which steps do you handle` | Farm steps |
| `current recordkeeping method` | Recordkeeping |
| `farm management software` | Software name |
| `distribution channel` | Channels |
| `headache` | Pain point |
| `price feels fair` | Willingness to pay |
| `rarely or never consumed raw` | Rarely consumed raw |
| `school meal` | Farm-to-school |
| `kill step` | Kill step |
| `other` | Other crop free-text |

**Revenue/currency option text requirements** — must match regex `\$?\s*([\d,.]+)\s*([kmb])?`:
- ✅ `Under $25,000`, `$25,001 – $100,000`, `$1M – $5M`, `$200+/mo`
- ❌ `Less than twenty-five thousand` (no number pattern)

---

## 10. Related documents

- **Form spec (field-by-field, current):** [`tally-form-spec.md`](./tally-form-spec.md)
- **Mapper code:** [`../service/tally_mapping.py`](../service/tally_mapping.py)
- **FSMA 204 exemption rules:** [`../shared/fsma204-rules.md`](../shared/fsma204-rules.md)
- **FTL categories:** [`../shared/ftl-categories.json`](../shared/ftl-categories.json)
- **Tests:** [`../tests/test_tally_webhook.py`](../tests/test_tally_webhook.py)
