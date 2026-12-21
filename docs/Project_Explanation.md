# Kairos project explanation and reasoning

[Current engineering results](WS78_Automated_Review.md) cover the subsequent README bias correction, comparative live runs, local checks and remaining event dependencies. The original pilot is preserved below.

**What does a score of 3 mean?** In the original pilot it was the midpoint between two incompatible judgments. In the revised pilot both models identified enough evidence for level 3. In both cases the number alone would have hidden information a judge needs.

[Operator workflow](Workflow.md) · [Implementation concepts](Scoring_Concepts.md) · [Detailed technical report](WS7_WS8.md)

## 1. Purpose and scope

Kairos helps a hackathon panel trace an assessment back to the team’s own material, independent observations and a common rubric. The panel retains the final decision. The supplied *Hackathon Evaluation Engine Plan* defines the workstreams on pages 4–5 and the validation objectives on pages 6–8. The local code implements a pilot. Its proposed anchors, models and example weights still require event approval.

**WS7** examines the idea, its relationship to existing work and the evidence in the pitch. A judge evaluates live delivery separately. **WS8** checks repeatability, combines reviewed results, records decisions and provides a way to compare AI judgments with a human panel.

The boundary matters. A good pitch can describe an untested product. A working product can have a weak pitch. Counting the same claim as proof of technical performance, idea impact and delivery would inflate its influence. Kairos therefore separates the sources, areas and decisions.

## 2. How the parts fit together

```text
Frozen blind submission                 Reviewed project archive
          |                                        |
  Slides + transcript + README              Similarity search
          |                                        |
  Exact claims + independent checks          Comparison leads
          |                                        |
  Two model readers → rubric levels → evidence review
                                           |
Other reviewed modules ────────────→ seven-area matrix
                                           |
Independent judge ballots ─────────→ gap review and aggregation
                                           |
                                  Advisory result → panel
```

A separate calibration exercise compares original AI scores with blind judge ballots before any blending. Every scored run should remain traceable through its inputs, model versions, readings, citations and audit record.

| Plan task | Implemented responsibility | Why it matters |
|---|---|---|
| T7.1 | [Idea and pitch anchors](../src/engine/rubric.py) and [evidence mapping](../src/engine/evaluator.py) | A judge can inspect which facts qualified an entry for a level. |
| T7.2 | [Reference retrieval](../src/engine/content.py) | Prior work gives reviewers concrete features to compare. |
| T7.3 | [Submission preparation](../src/cli/prepare_submission.py) | Timed speech, numbered slide lines and linked checks make claims traceable. |
| T7.4 | [Live judge form](../forms/Judge_Form.html) | Judges record what they witnessed before seeing the AI comparison. |
| T8.1 | [Scoring harness](../src/engine/scorer.py) | Six recorded runs expose instability and model disagreement. |
| T8.2 | [Normalization](../src/engine/aggregation.py) | Each area contributes under the same published weighting scheme. |
| T8.3 | [Event aggregation](../src/engine/event.py) | Individual large discrepancies require explanations before blending. |
| T8.4 | [Run manifest](../archive/reports/pilot.lock.json) and [audit trail](../archive/reports/audit.jsonl) | A reviewer can reconstruct the conditions and inspect changes. |
| T8.5 | [Calibration form](../forms/Calibration_Form.html) and [panel analysis](../src/cli/panel.py) | The implementation can measure judge alignment once genuine ballots exist. |

WS1 supplies event policy. WS2 freezes and anonymizes entries. WS3 provides isolation, WS4 identifies claims and WS5 handles injection screening. WS6 supplies performance and design assessments. WS9 handles the protected interface and persistence. Running these notebooks does not perform those separate workstreams.

## 3. Investigation of the original 5 versus 1

The [original audit](../archive/diagnostics/original-audit.jsonl) recorded Qwen3 giving 5 and SmolLM2 giving 1 for both areas. To isolate the failure, the [diagnostic script](../src/cli/probe_original.py) repeated two models × two areas × three input conditions. The four original-condition calls matched the corresponding first saved responses exactly.

| Controlled change | Qwen3 / SmolLM2 in each area | What the test showed |
|---|---|---|
| Preserve the original submission | 5 / 1 | The discrepancy was reproducible. |
| Replace every passage with a placeholder and remove claim checks | 5 / 1 | The models kept their extreme ratings even without substantive evidence. |
| Restore the facts and reverse the citation lists | 5 / 1 | Both first citations moved from S1L3 to T7. The order affected source selection. |

The [probe results](../archive/diagnostics/probe-run.json) identify a failure in the scoring design. The old prompt asked for evidence first, while the output grammar forced a rating first. Selecting a digit fixed the stock explanation. A model could then choose a permitted source, including another project’s description, without demonstrating that the source supported the explanation. The old validator accepted the format and identifiers.

The tests establish why the workflow allowed unsupported extremes. They cannot establish why the individual model weights favored those particular digits. Repetition at temperature zero preserved the behavior.

### What changed

The same two models now read individual passages. They identify possible problems, actions, outcomes and slogans. Independent observations supply proof. Code applies the scoring rules and builds the explanation from the evidence used. Validation reconstructs the result. Empty evidence triggers an insufficient-evidence outcome. Disagreements remain visible for human review.

## 4. Walkthrough of the recorded school-meal example

The synthetic team proposes connecting kitchens with spare meals to shelters. Volunteers reserve pickups. The [deck](../data/pilot_fixture/deck.pdf) and [recording](../data/pilot_fixture/pitch.wav) produced 12 non-empty slide lines and seven timed speech segments over 24.091 seconds.

1. **Identify the need.** Both readers located the shelter need at 3–6 seconds.
2. **Find an action.** Qwen3 identified the volunteer reservation at 9–12 seconds for idea. SmolLM2 found the equivalent action on slide 1, line 4. Different passages can support the same conclusion.
3. **Check the booking claim.** The [demo log](../archive/reports/demo.log) shows one accepted reservation followed by a rejected attempt for the same job. This establishes the observed sequential behavior. Concurrent behavior remains unknown.
4. **Check scale and impact.** The [claims ledger](../archive/reports/claims.json) contains no load result for one million simultaneous requests. The team names meals received as an intended measure without reporting observed impact.
5. **Check transcription.** The [media report](../archive/reports/media.json) retains “as shelter” where the [script](../data/pilot_fixture/scenario.json) says “a shelter.” A reviewer can listen to the original before relying on the line.
6. **Compare prior work.** [Pantry Share](../archive/reports/similar-projects.json) ranked first among six references at 0.6617 cosine similarity. Reviewers should compare the pickup flow and safeguards directly. This limited collection cannot settle originality.

| Area | Original three runs per model | Revised three runs per model | Reason for the revised level |
|---|---|---|---|
| Idea | 5, 5, 5 vs 1, 1, 1 | 3, 3, 3 vs 3, 3, 3 | A need, action and supported example exist. No comparative trial establishes an advantage. |
| Pitch | 5, 5, 5 vs 1, 1, 1 | 3, 3, 3 vs 3, 3, 3 | The booking sequence is understandable. The scale claim remains unsupported. |

The [score records](../archive/reports/scores.json) show low confidence and no eligible score for either area. The corrected process explains the median while keeping the case open.

## 5. What the wider test established

The [synthetic validation](../archive/quality/quality.json) covers 30 projects × two areas. Model medians agreed in 51 of 60 comparisons, or 85%. Nine differed across five projects. Two gaps were one point, four were two points and three were three points. All 60 comparisons met the within-model variability target. The five matched edits to one project produced zero median shifts across ten area comparisons.

Agreement and correctness are separate questions. On Team #129 both readers produced level 2 despite comparative evidence. A missing role triggered review. A system that checks only model disagreement would miss that case. The matched edits also cover a narrow set of wording changes. They cannot establish fairness across real languages, teams or technology stacks.

## 6. Release decision

**The recorded evidence supports a controlled demonstration. Official judging remains pending.** The [calibration record](../archive/reports/calibration.json) has no genuine judge correlations. Ten frozen projects with 3–5 independent judges each are required to measure alignment, investigate errors and compare a revised candidate.

Organizers also need to approve scoring rules and thresholds, supply a representative archive, verify upstream evidence handling, run the remaining quality and operational tests, protect the audit trail and sign off after a dry run. See the [workflow](Workflow.md) for the handoff and [technical report](WS7_WS8.md) for release conditions.

