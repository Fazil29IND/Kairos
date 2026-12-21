# Why Kairos uses these implementation concepts

**Operational update.** The current reader checks both idea and pitch against independently linked demo evidence. It keeps scope limits, verified exceptions and comparisons separate from the core problem and action. [See the controlled comparison](WS78_Automated_Review.md) and [current runbook](WS78_Runbook.md).

**Engineering guide · WS7 and WS8**  
[Operator workflow](Workflow.md) · [Project explanation](Project_Explanation.md) · [Technical report](WS7_WS8.md)

This guide explains the decisions behind the pilot. The plan specifies tasks and evaluation goals. The chosen models, example passages, detailed mapping rules and percentile convention are implementation choices. Their suitability for an event must be tested against independent judgments.

## 1. Keep statements, observations and decisions separate

A submission can contain an accurate description, a prediction and an unsupported performance claim in the same paragraph. Scoring the paragraph as a unit can transfer credibility from a demonstrated feature to an unrelated assertion.

Kairos records three layers.

| Layer | Example | Question a reviewer should ask |
|---|---|---|
| Primary source | Slide S2L4 says only one driver can reserve a pickup. | Does the quote match the original slide exactly? |
| Independent observation | D1 records a successful booking followed by a rejected attempt. | What conditions did the demonstration actually exercise? |
| Rubric decision | The observed example contributes to the supported workflow. | Does the selected anchor require a stronger test? |

The [content utilities](../src/engine/content.py) preserve links between each exact quote and its checks. A check can support, contradict or be inconclusive. No checks leave the claim unverified. Opposing observations require review. Two sequential attempts cannot establish how concurrent requests behave.

Slides and transcript passages can describe either area. A README can also describe the idea. Code, tests or demonstrations can support idea findings. Pitch proof requires a demonstration. External comparison projects cannot prove the team’s own results.

## 2. Use timed transcription and stable source IDs

Whisper converts speech into timestamped text. Slide extraction assigns page and line locations. These addresses let a reviewer jump back to the original statement, investigate a transcription error and inspect whether the problem preceded the action.

Timing matters because a speaker may qualify a claim later. A slide number and an audio timestamp use different scales. Where sequence cannot be established reliably, the reviewer must inspect the original presentation. Text extraction also misses image-only content and visual demonstrations. Human judges assess live delivery separately.

Blind IDs reduce direct identity cues. The model reader receives selected passages without a team identifier, judge label or the other reader’s result. Embedded names still need upstream anonymization. Input screening and trusted prompt boundaries reduce exposure to instructions embedded in submissions. These controls require separate adversarial testing.

## 3. Retrieve related work with embeddings

A keyword search can miss related phrases such as “collect surplus meals” and “reserve donated food.” The pilot uses MiniLM to represent the reviewed query and reference summaries as 384-number vectors.

1. Tokenize the text within the pilot’s 256-token limit. Edit oversized summaries under review.
2. Average token representations while excluding padding via the attention mask.
3. Divide each vector by its length. For these unit vectors, the dot product equals cosine similarity.
4. Sort descending by similarity and use the reference ID to break ties.

```text
cosine(a, b) = dot(a, b) / (length(a) × length(b))
```

The [recorded search](../archive/reports/similar-projects.json) returned Pantry Share at 0.6617. This is a similarity value. Reading it as “66.17% copied” would be incorrect. A low result can also reflect gaps in the archive. Reviewers should compare the actual user group, mechanism, baseline and measured differences. The six English references in the pilot cover one topic.

## 4. Ask models to identify meaning before assigning points

The [old diagnostic](../archive/diagnostics/probe-run.json) showed that allowing a model to choose a digit first could produce a confident explanation even with empty evidence. The revised [reader](../src/engine/reader.py) uses Qwen3-0.6B Q4_0 and SmolLM2-360M-Instruct Q4_K_M as separate passage classifiers. Both run locally. Each identifies one of four roles.

| Role | Illustrative passage | Contribution |
|---|---|---|
| Problem | Shelters need advance notice of available meals. | Identifies the need. |
| Action | A driver reserves an available pickup. | Identifies the mechanism. |
| Outcome | We intend to count meals received. | Describes a possible measure. A measured result requires evidence. |
| Slogan | Our revolutionary platform changes everything. | Supplies no demonstrated capability. |

### How the classifier works

A language model produces a vector of next-token scores called **logits**. These scores describe how the model responds to the prompt and passage before selecting a token. The reader compares that pattern with examples for each role.

For each model and area, six examples per role produce 24 vectors. Subtracting their overall mean reduces the response shared across examples. Normalizing keeps vector magnitude from dominating the comparison. The normalized average for each role becomes its reference direction.

```text
unit(v)          = v / length(v)
center           = mean(all 24 example vectors)
example feature  = unit(example logits − center)
role reference   = unit(mean(features for that role))
passage feature  = unit(passage logits − center)
role similarity  = dot(passage feature, role reference)
```

The unique highest positive similarity selects a role. A tie or nonpositive best match leaves the passage unassigned. Each model uses its own reference vectors. The role similarities are recorded for inspection. They are neither probabilities of correctness nor independent proof of a claim.

The 1,024-token context includes the prompt and suffix. Oversized passages require review. Example selection, wording, language, model quantization and library changes can affect classification. The examples are engineering inputs. Real judge ballots are still needed to evaluate the method.

## 5. Translate evidence into anchored levels

An anchor describes what must be observable at a given level. The [rubric](../src/engine/rubric.py) describes the intended interpretation and the [evaluator](../src/engine/evaluator.py) applies the programmed conditions. Higher levels build on the earlier requirements.

| Level | Idea, innovation and impact | Pitch content |
|---|---|---|
| 1 | Usable material exists, but no need, action or supported claim is identified. | The same minimum case applies to pitch evidence. |
| 2 | Some relevant elements exist, with an incomplete chain. | A goal or action is present without the complete supported sequence. |
| 3 | Problem, action and independently supported claim. | Problem, action and a demo-supported claim. |
| 4 | Level 3 plus a verified comparative baseline test. | Level 3 plus demo support for all supplied claims and a stated limit. |
| 5 | Level 4 plus a distinct replication and stated limit. | Level 4 plus an observed exception and a separate supporting demo. |

**Missing evidence is distinct from level 1.** Without usable primary and independent evidence, the system can abstain. Unverified claims cannot earn positive credit. A missing or ambiguous presentation sequence can still raise a hold. A human must verify that claim coverage is complete and that each trusted finding has the stated meaning.

The [score schema](../templates/score.schema.json) checks structure. The evaluator also reconstructs the basis, level, explanation and citations from recorded readings. This catches a well-formatted score paired with unrelated evidence. It cannot detect every inaccurate observation supplied by an operator.

## 6. Measure stability and disagreement separately

The [scorer](../src/engine/scorer.py) runs each model three times per area at temperature zero. A retry replaces a failed attempt in the same slot. The default permits three attempts with one- and two-second waits for retryable failures. An incomplete set cannot produce a partial median.

| Measure | Calculation | What it detects |
|---|---|---|
| Within-model spread | Population standard deviation of one model’s three scores | Variation between repeated calls. The plan’s target is at most 0.5. |
| Model gap | Absolute difference between the two model medians | Systematic disagreement even when both models repeat perfectly. |
| Pooled median | Average of the third and fourth sorted values across six runs | A central estimate that should be read alongside both medians. |

For `[1, 1, 1, 5, 5, 5]`, both standard deviations are zero, the model gap is four and the median is three. For six threes, both standard deviations and the gap are zero, with the same median. This is why the original issue survived a stability check.

Every unequal median remains visible. An organizer must approve the model disagreement threshold. The separate **judge gap** compares each individual judge’s raw score with the reviewed AI score for that area. A difference strictly above the approved judge limit requires a written reason. If the limit were 1, a gap of 1 would be at the boundary and a gap of 2 would require an explanation.

## 7. Normalize before weighting

Some modules produce many high scores while others use the full scale. The [aggregation code](../src/engine/aggregation.py) uses the plan’s percentile option to compare relative position inside each module. It ranks from low to high, starting at one. Ties share the average of their positions.

```text
percentile = 100 × (average rank − 0.5) / number of teams
total      = sum(area percentile × area weight in percent) / 100
```

### Worked example with two teams

Suppose two teams tie everywhere except idea. The suggested weights are 20% codebase, 15% architecture, 15% security, 10% performance, 10% design, 20% idea and 10% pitch. The six tied areas together weigh 80%.

| Contribution | Lower idea rank | Higher idea rank |
|---|---:|---:|
| Idea percentile | 25 | 75 |
| Idea contribution at 20% | 5 | 15 |
| Remaining areas at percentile 50 × 80% | 40 | 40 |
| Weighted total | **45** | **55** |

A one-team roster or completely tied column gives 50. A missing module blocks aggregation. Percentiles lose information about the size of raw differences and change when teams enter or leave. Freeze the roster and retain the raw scores.

Compute human medians by area, then normalize the AI and human matrices separately using identical rosters and weights. As a separate illustration, the plan’s suggested 40% AI and 60% human split gives `0.40 × 25 + 0.60 × 75 = 55`. Event configuration remains subject to approval.

## 8. Test alignment before blending

[Panel analysis](../src/cli/panel.py) uses ten matched projects and 3–5 independent judges per project. It compares the original AI scores with the median judge scores. Blending first would introduce human scores into the quantity being tested and could inflate apparent agreement.

- **Mean absolute error** measures average distance in score units. Predictions of 2, 3 and 4 against 3, 4 and 5 have an average error of one point.
- **Spearman correlation** measures agreement in ordering using average ranks for ties. The same example has perfect rank agreement despite the one-point bias. A constant vector makes the correlation undefined.
- **Decision rule** — The plan’s suggested targets are at least 0.70 overall and at least 0.50 in every area. The overall calculation uses weighted raw pre-blend totals. An undefined result cannot pass.

Keep evidence, judges, weights and roster fixed across candidate comparisons. Inspect the largest errors before changing prompts or anchors. Reusing the same cases for tuning can overstate performance, so disclose reuse and assess independent cases where available. [Real calibration remains pending](../archive/reports/calibration.json).

## 9. Preserve an audit trail

A manifest records the frozen inputs and settings. A SHA-256 digest identifies file contents. Chaining log records makes a change detectable when checked against an independently retained trusted final digest. A party able to replace both the log and its expected digest could replace the entire history. Protected retention and access controls therefore remain necessary.

Use [the notebook](../notebooks/WS7_WS8.ipynb) for the worked case, [validation](../notebooks/Validation.ipynb) for the cohort and [the workflow](Workflow.md) for replay and fresh inference. Replay checks saved decisions. Fresh inference tests the installed model path. Agreement with human judges requires the separate panel exercise.

