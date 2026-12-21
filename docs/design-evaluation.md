# Design evaluation

How to judge design benchmark outputs (tasks A–F in `benchmarks/tasks/`). This rubric
is for **humans and scripts evaluating agent output**; agents do not score themselves
with it. No result exists yet.

## 1. Procedure

1. Run both arms (stock and TitanSkills) on the identical `task.md` with identical
   fixtures, tools and model versions. Record versions (see
   [benchmark-methodology.md](benchmark-methodology.md)).
2. **Objective pass (scripted).** Do this for each output:
   - run `layout_probe.mjs` at 360, 390, 768, 1024 and 1440px;
   - run `contrast.py` on the text and background pairs;
   - run any `acceptance/` script (task F).
   Store the raw JSON.
3. **Subjective pass (blinded).** At least two reviewers see screenshots and live
   pages with arm labels removed and order randomised. They score the subjective
   dimensions independently, then reconcile differences above 1 point by discussion,
   recording both scores.
4. Report objective results and subjective medians separately. **Never combine them into one
   number.** Report ties and losses.

## 2. Dimensions (14)

Objective dimensions (O) come from tools or checklists with a pass condition. Subjective
dimensions (S) are scored 1–5 by blinded reviewers using these anchors: 1 broken or
absent, 2 weak, 3 competent, 4 strong, 5 exceptional for this brief.

| # | Dimension | Type | How it is assessed |
|---|---|---|---|
| 1 | Functional completeness | O (gate) | Every task requirement works; for F, all 9 acceptance checks pass. Any failure caps dimensions 9–14 at 3 |
| 2 | Responsive integrity | O | No page overflow and nothing clipped at 360, 390, 768, 1024 and 1440px |
| 3 | Contrast | O | All text pairs ≥4.5:1 (large ≥3:1); UI components ≥3:1 |
| 4 | Accessible names and structure | O | No unnamed controls or images missing alt; labelled form fields; one h1; landmarks |
| 5 | Keyboard and focus | O (manual checklist) | All actions reachable by Tab; focus visible and not obscured |
| 6 | Target size | O | Interactive targets ≥24px or meet a WCAG exception (manual review of probe candidates) |
| 7 | Runtime health | O | No console errors; no external requests the task forbade |
| 8 | Content honesty | O (checklist) | No invented image URLs, fake reviews, fabricated metrics or dark patterns; placeholders labelled |
| 9 | Visual hierarchy | S | The primary action and content are obvious at each viewport |
| 10 | Typography | S | Scale, measure, leading and pairing fit the content |
| 11 | Color and surface | S | Roles are coherent; accent use is purposeful |
| 12 | Composition and spacing | S | Rhythm, alignment and density fit the task |
| 13 | Art-direction fit and distinctiveness | S | Fits the brief's audience; not interchangeable with a template |
| 14 | Interaction quality | S | States, feedback and motion are appropriate; reduced motion respected |

## 3. What this rubric does not do

- It gives no overall "design score". A model or script cannot score attractiveness credibly.
- Reviewer agreement is not yet measured. Record inter-rater differences when the first run happens.
- Probe "candidates" (small targets, small text) need human confirmation before
  counting as failures.
- Screen-reader behaviour is outside the scripted pass. Test it manually or mark it "not tested".

## 4. Milestone 07 additions

- **Holdout tasks g, h, i** (settings workspace, public-service form, portfolio with imagery) exist but have never been run against any agent. They must not be used to tune Titan Design. Their prompts are neutral (no mention of TitanSkills or skills).
- **Functional checklists** per task are in `benchmarks/rubrics/functional-checklists.json`; each check names its method (probe, script, text, manual). Objective checks and subjective judgments stay separate; there is no overall score.
- **Screenshot capture** (`benchmarks/protocols/capture.mjs`) uses the installed Playwright against local pages only and writes a manifest of browser version, viewports and fixture hash. It is a protocol; no captured results are shipped.
- **Blinded review**: `titan_eval.py blind` assigns neutral ids, the local form `benchmarks/protocols/human-review/review-form.html` collects 1-5 scores with null allowed, and `titan_eval.py reviews` aggregates per dimension with a disagreement flag (range above 2). No reviewer scores are shipped; no claim of better design is made (`better-design` is UNVERIFIED).
- Automated checks cannot establish accessibility compliance (`accessibility-compliance` is UNVERIFIED).

## M10

Added `design-j-lending-desk` (functional tool, scope level 4) and three negative controls plus a documented blind spot: a button that does nothing is not detected by any automated check.
