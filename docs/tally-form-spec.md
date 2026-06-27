# Tally Form Specification — FarmersFront FSMA 204 Lead Gen

> **Form:** <https://tally.so/forms/kdk0dj> | **ID:** `kdk0dj`  
> **Extracted:** 2026-06-25 via `__NEXT_DATA__` from the respondent page  
> **Method:** Direct extraction of the full form definition (156 blocks, 6 pages, all fields and options)  
> **Last mapper sync:** 2026-06-25

---

## Form Structure Summary

| Page | Heading | # Fields | Field types |
|------|---------|----------|-------------|
| 0 (welcome) | "Check in 5 Minutes!"  | 4 | INPUT_TEXT × 3, INPUT_EMAIL × 1 |
| 1 | "Farm Profile" | 6 | DROPDOWN × 4, MULTIPLE_CHOICE × 1, DROPDOWN × 1 |
| 2 | "Crop Categories" | 4 | MULTI_SELECT × 1, MULTIPLE_CHOICE × 3 |
| 3 | "Current Practices" | 4 | MULTI_SELECT × 2, INPUT_TEXT × 1, MULTI_SELECT × 1 |
| 4 | "Help Us Understand Your Farm" | 2 | TEXTAREA × 1, DROPDOWN × 1 |
| 5 | *(Thank you page)* | 0 | — |
| **Total** | | **~22 fields** | |

---

## Complete Field Listing

### Page 0 — Welcome

| # | Label | Type | Required | Notes |
|---|-------|------|----------|-------|
| 1 | **First Name** | INPUT_TEXT | ✅ | |
| 2 | **Last Name** | INPUT_TEXT | 🔲 | |
| 3 | **Email (We'll send your results to this address)** | INPUT_EMAIL | ✅ | Sub-label in italic |
| 4 | **Phone number** | INPUT_TEXT | 🔲 | |

### Page 1 — Farm Profile

| # | Label | Type | Required | Options |
|---|-------|------|----------|---------|
| 5 | **State of your main farm** | DROPDOWN | ✅ | All 50 US states |
| 6 | **Farm Size** | DROPDOWN | ✅ | Under 50 acres / 50–250 acres / 250–1,000 acres / **Over 1,000 acres** / Not sure |
| 7 | **Annual Produce Sales** | DROPDOWN | ✅ | Under $25,000 / $25,001–$100,000 / $100,001–$500,000 / $500,001–$1,000,000 / More than $1,000,000 |
| 8 | **Annual Shipping Volume (Preferred Unit)** | MULTIPLE_CHOICE | ✅ | lbs / bushels |
| 9 | **Total Annual Shipping Volume (lbs)** | DROPDOWN | ✅ | Under 50,000 lbs / 50,001–250,000 lbs / 250,001–1,000,000 lbs / More than 1,000,000 lbs |
| 10 | **Total Annual Shipping Volume (bushels)** | DROPDOWN | ✅ | Under 1,000 bushels / 1,001–5,000 bushels / 5,001–20,000 bushels / More than 20,000 bushels |

### Page 2 — Crop Categories

| # | Label | Type | Required | Options |
|---|-------|------|----------|---------|
| 11 | **Main Crop Type (Select all that apply)** | MULTI_SELECT | ✅ | Cucumbers / Herbs / Leafy greens / Melons / Peppers / Sprouts / Tomatoes / Fruits / Soft cheeses / Shell eggs / Nut butters / Finfish / Crustaceans (Shrimp, crab, lobster, crawfish) / Molluscan shellfish (Oysters) / Other |
| 12 | **Do you grow any varieties of the crops listed above that are rarely or never consumed raw?** (e.g., certain squash varieties, potatoes destined for processing) | MULTIPLE_CHOICE | ✅ | Yes / No / Maybe |
| 13 | **Do you sell or donate any produce to school meal programs or child nutrition programs?** | MULTIPLE_CHOICE | ✅ | Yes / No |
| 14 | **Does the food you produce undergo a kill step (cooking, pasteurization, or similar pathogen-reduction process) after it leaves your operation?** | MULTIPLE_CHOICE | ✅ | Yes, and the kill step is documented / Yes, but I'm not sure about documentation / No |

### Page 3 — Current Practices

| # | Label | Type | Required | Options |
|---|-------|------|----------|---------|
| 15 | **Which steps do you handle on your farm? (Select all that apply)** | MULTI_SELECT | ✅ | Harvesting / Cooling before packing / Initial packing / Shipping produce |
| 16 | **Current Recordkeeping Method (Select all that apply)** | MULTI_SELECT | ✅ | Pen and paper / Basic digital spreadsheet (Google Sheets, Excel, etc.) / Already using farm management software / Nothing formal yet |
| 17 | **Which farm management software are you using?** | INPUT_TEXT | ✅ | *(conditional: shown if "farm management software" selected above)* |
| 18 | **Distribution Channel (Select all that apply)** | MULTI_SELECT | ✅ | Direct to consumers / Wholesalers or distributors / National or regional grocery stores / Local grocery stores / Foodservice or institutions / Food processors or manufacturers / Other |

### Page 4 — Help Us Understand Your Farm

| # | Label | Type | Required | Options |
|---|-------|------|----------|---------|
| 19 | **What's your #1 headache right now?** | TEXTAREA | ✅ | *(placeholder: Time it takes • Paperwork burden • Understanding the rules • Creating the farm map • Dealing with buyers • Technology/tools • Cost)* |
| 20 | **For a tool that manages produce records in your supply chain, what price feels fair to you?** | DROPDOWN | ✅ | $0 / $1–$49/mo / $50–$99/mo / $100–$199/mo / $200+/mo |

### Page 5 — Thank You

No fields. Displays: *"Thank you for filling out the form. Your results have been sent to your email inbox."*

---

## Changes from 2026-06-21 Version

### Form changes (by the form owner)
| Change | Before | After | Impact |
|--------|--------|-------|--------|
| Revenue question | "Annual Farm Revenue" (total farm) | "Annual Produce Sales" (produce-specific) | **P0 fixed** — now asks what the engine needs |
| Revenue bands | Under $250k / $250k-$1M / $1M-$5M / $5M+ | Under $25k / $25k-$100k / $100k-$500k / $500k-$1M / $1M+ | $25k threshold band present |
| Rarely consumed raw | Not asked | Asked (Yes/No/Maybe) | **P2 fixed** |
| Farm-to-school | Not asked | Asked (Yes/No) | **P2 fixed** |
| Kill step | Not asked | Asked (3 options) | **P3 fixed** |
| Non-produce FTL foods | Not in crop list | Soft cheeses, Shell eggs, Nut butters, Finfish, Crustaceans, Molluscan shellfish added | **P3 fixed** — 13 of 16 FTL categories covered |
| Crop options removed | Tropical tree fruits, Fruits (fresh-cut), Vegetables other than leafy greens (fresh-cut), Leafy greens (fresh-cut) | Simplified to "Fruits" and "Leafy greens" | ⚠️ Some FTL keywords no longer match; "Other" free-text provides a fallback |
| Email label | "Email (We'll send your results to this email address.)" | "Email (We'll send your results to this address)" | Minor |
| Headache question | "...with FSMA compliance?" | "...right now?" | Simplified |
| Willingness to pay label | "...what monthly price range feels fair to you?" | "...what price feels fair to you?" | Simplified; options restructured |
| Willingness to pay options | $0-$29 / $30-$59 / $60-$99 / $100+ | $0 / $1-$49/mo / $50-$99/mo / $100-$199/mo / $200+/mo | More granular |
| Farm size options | Under 10ac / 10-50ac / 50-250ac / 250-1,000ac / 1,000ac+ | Under 50ac / 50-250ac / 250-1,000ac / Over 1,000ac / Not sure | Merged bottom bands |
| Recordkeeping: "Paper" | "Paper" | "Pen and paper" | Clearer |
| Required fields | Most optional | Many now required | Better data completeness |
| Form title | "Finish this Quick Compliance Check..." | "Not sure if your farm falls under FSMA 204?" | New headline |

### Code fixes (applied 2026-06-25 to `service/tally_mapping.py`)
| Fix | Lines changed | Status |
|-----|-------------|--------|
| Email label: `"best email"` → `"email"` | 1 | ✅ Applied |
| Revenue label: `"annual farm revenue"` → `"annual produce sales"` | 1 | ✅ Applied |
| Willingness-to-pay label: `"willing to pay"` → `"price feels fair"` | 1 | ✅ Applied |
| Channel map: +7 missing entries (local grocery, foodservice, restaurant, school, hospital, food processor, manufacturer) | 7 | ✅ Applied |
| New question labels: rarely_consumed_raw, farm_to_school, kill_step | 3 | ✅ Applied |
| Wire new questions into engine booleans | 10 | ✅ Applied |
| "Other" crop free-text merged into crops list | 5 | ✅ Applied |
| Test fixtures updated to match live form | ~60 | ✅ Applied |

---

## Mapper Label Reference

The mapper (`service/tally_mapping.py`) locates fields by **case-insensitive substring match** against the field label:

| Mapper key | Needle (must appear in Tally label) | Form label |
|-----------|-------------------------------------|------------|
| `first_name` | `first name` | "First Name" |
| `last_name` | `last name` | "Last Name" |
| `email` | `email` | "Email (We'll send your results to this address)" |
| `phone` | `phone number` | "Phone number" |
| `state` | `state of your main farm` | "State of your main farm" |
| `farm_size` | `farm size` | "Farm Size" |
| `revenue` | `annual produce sales` | "Annual Produce Sales" |
| `crops` | `main crop type` | "Main Crop Type (Select all that apply)" |
| `volume_unit` | `preferred unit` | "Annual Shipping Volume (Preferred Unit)" |
| `volume_lbs` | `shipping volume (lbs)` | "Total Annual Shipping Volume (lbs)" |
| `volume_bushels` | `shipping volume (bushels)` | "Total Annual Shipping Volume (bushels)" |
| `steps` | `which steps do you handle` | "Which steps do you handle on your farm?" |
| `recordkeeping` | `current recordkeeping method` | "Current Recordkeeping Method" |
| `software` | `farm management software` | "Which farm management software are you using?" |
| `channels` | `distribution channel` | "Distribution Channel" |
| `headache` | `headache` | "What's your #1 headache right now?" |
| `willingness_to_pay` | `price feels fair` | "For a tool that manages produce records..." |
| `rarely_consumed_raw` | `rarely or never consumed raw` | "Do you grow any varieties...rarely or never consumed raw?" |
| `farm_to_school` | `school meal` | "Do you sell or donate...school meal programs?" |
| `kill_step` | `kill step` | "Does the food you produce undergo a kill step...?" |
| `other_crop` | `other` | "Other" (free-text field when "Other" selected in crop multi-select) |

**Important:** If any of these field labels are edited in Tally, the corresponding needle in `_LABELS` must be updated to match, or the field will silently return `None`.

---

## Channel Mapping

| Form option | Maps to |
|------------|---------|
| Direct to consumers (farmers markets, CSA, farm stand, online) | `direct_consumer` |
| Wholesalers or distributors | `wholesale_distribution` |
| National or regional grocery stores (Walmart, Kroger, etc.) | `wholesale_distribution` |
| Local grocery stores | `wholesale_distribution` |
| Foodservice or institutions (restaurants, schools, hospitals) | `direct_to_rfe_restaurant` |
| Food processors or manufacturers | `wholesale_distribution` |
| Other | *(not mapped)* |

---

## Exemption Rules Reachable

| Rule | Subsection | Scope | Reachable? |
|------|-----------|-------|------------|
| `not_on_ftl` | §1.1305 | Full | ✅ |
| `small_produce_farm` | §1.1305(a)(1)(ii) | Full | ✅ (fixed — produce-specific question with $25k band) |
| `direct_to_consumer` | §1.1305(b) | Full | ✅ (fixed — all 7 channels mapped) |
| `rarely_consumed_raw` | §1.1305(e) | Full | ✅ (new question) |
| `nssp_shellfish` | §1.1305(f) | Full | ✅ (shellfish in crop options, auto-derived) |
| `farm_to_school` | §1.1305(l) | Partial | ✅ (new question) |
| `downstream_kill_step` | §1.1305(d) | Partial | ✅ (new question, conservative: only True when documented) |
| `fishing_vessel` | §1.1305(m) | Full | ❌ (entity type hardcoded to produce_farm) |
| `small_rfe` | §1.1305(i) | Full | ❌ (entity type hardcoded to produce_farm) |

**7 of 9 rules now reachable** (was 2 of 9 before the form+mapper update).

---

## Known Gaps

1. **"Fruits" crop option is too generic** — won't match tropical_tree_fruits or fresh_cut_produce FTL keywords. Mitigated by the "Other" free-text field.
2. **Fresh-cut variants removed** — no detection of fresh-cut leafy greens, fruits, or vegetables. Mitigated by "Other" free-text.
3. **RTE deli salads** not in the crop list (unlikely for farm respondents).
4. **"Other" crop free-text ordering assumption** — the mapper assumes Tally sends fields in page order so the crop "Other" appears before the channel "Other". If Tally changes ordering, the wrong free-text could be merged into crops (low risk — non-crop text won't match FTL keywords).
5. **Entity type is hardcoded** — `fishing_vessel` and `small_rfe` rules unreachable without a form change.

---

## Webhook Payload Example

```json
{
  "submissionId": "abc123",
  "respondentId": "xyz789",
  "fields": [
    {"key": "...", "label": "First Name", "type": "INPUT_TEXT", "value": "Oscar"},
    {"key": "...", "label": "Last Name", "type": "INPUT_TEXT", "value": "Kwan"},
    {"key": "...", "label": "Email (We'll send your results to this address)", "type": "INPUT_EMAIL", "value": "oscar@example.com"},
    {"key": "...", "label": "Phone number", "type": "INPUT_TEXT", "value": "96998921"},
    {"key": "...", "label": "State of your main farm", "type": "DROPDOWN", "value": "opt_ca", "options": [{"id": "opt_ca", "text": "California"}]},
    {"key": "...", "label": "Farm Size", "type": "DROPDOWN", "value": "opt_over1000", "options": [{"id": "opt_over1000", "text": "Over 1,000 acres"}]},
    {"key": "...", "label": "Annual Produce Sales", "type": "DROPDOWN", "value": "opt_1m5m", "options": [{"id": "opt_1m5m", "text": "$1M – $5M"}]},
    {"key": "...", "label": "Annual Shipping Volume (Preferred Unit)", "type": "MULTIPLE_CHOICE", "value": "opt_lbs", "options": [{"id": "opt_lbs", "text": "lbs"}]},
    {"key": "...", "label": "Total Annual Shipping Volume (lbs)", "type": "DROPDOWN", "value": "opt_250k", "options": [{"id": "opt_250k", "text": "250,001 – 1,000,000 lbs"}]},
    {"key": "...", "label": "Main Crop Type (Select all that apply)", "type": "MULTI_SELECT", "value": ["opt_lg", "opt_herbs"], "options": [{"id": "opt_lg", "text": "Leafy greens"}, {"id": "opt_herbs", "text": "Herbs"}]},
    {"key": "...", "label": "Do you grow any varieties of the crops listed above that are rarely or never consumed raw?", "type": "MULTIPLE_CHOICE", "value": "opt_no", "options": [{"id": "opt_no", "text": "No"}]},
    {"key": "...", "label": "Do you sell or donate any produce to school meal programs or child nutrition programs?", "type": "MULTIPLE_CHOICE", "value": "opt_no", "options": [{"id": "opt_no", "text": "No"}]},
    {"key": "...", "label": "Does the food you produce undergo a kill step (cooking, pasteurization, or similar pathogen-reduction process) after it leaves your operation?", "type": "MULTIPLE_CHOICE", "value": "opt_no", "options": [{"id": "opt_no", "text": "No"}]},
    {"key": "...", "label": "Which steps do you handle on your farm? (Select all that apply)", "type": "MULTI_SELECT", "value": ["opt_cool", "opt_pack"], "options": [{"id": "opt_cool", "text": "Cooling before packing"}, {"id": "opt_pack", "text": "Initial packing"}]},
    {"key": "...", "label": "Current Recordkeeping Method (Select all that apply)", "type": "MULTI_SELECT", "value": ["opt_paper"], "options": [{"id": "opt_paper", "text": "Pen and paper"}]},
    {"key": "...", "label": "Distribution Channel (Select all that apply)", "type": "MULTI_SELECT", "value": ["opt_direct", "opt_wholesale"], "options": [{"id": "opt_direct", "text": "Direct to consumers (farmers markets, CSA, farm stand, online)"}, {"id": "opt_wholesale", "text": "Wholesalers or distributors"}]},
    {"key": "...", "label": "What's your #1 headache right now?", "type": "TEXTAREA", "value": "Paperwork burden"},
    {"key": "...", "label": "For a tool that manages produce records in your supply chain, what price feels fair to you?", "type": "DROPDOWN", "value": "opt_50_99", "options": [{"id": "opt_50_99", "text": "$50 – $99/mo"}]}
  ]
}
```

---

## Service Response

`POST /webhooks/tally` returns:

```json
{
  "ok": true,
  "verdict": "not_exempt",
  "mappedAnswers": { "...": "..." },
  "result": { "verdict": "...", "matchedRules": [...], "nextSteps": [...], "disclaimer": "..." },
  "customerEmail": { "subject": "...", "body": "..." },
  "leadRow": { "submissionId": "...", "firstName": "Oscar", "...": "..." },
  "slackText": "*New FSMA 204 lead* — Oscar Kwan (...)"
}
```

---

## Related Documents

- **Gap analysis:** [`tally-form-gap-analysis.md`](./tally-form-gap-analysis.md)
- **Mapper code:** [`../service/tally_mapping.py`](../service/tally_mapping.py)
- **Exemption engine:** [`../src/fda_traceability_rag/exemption.py`](../src/fda_traceability_rag/exemption.py)
- **FTL categories:** [`../shared/ftl-categories.json`](../shared/ftl-categories.json)
- **Tests:** [`../tests/test_tally_webhook.py`](../tests/test_tally_webhook.py), [`../tests/test_tricky_exemptions.py`](../tests/test_tricky_exemptions.py)
