# Chapter 12: Improving LLM Agents

## Core Idea
Use the failure evidence from error analysis, evaluators, CI and monitoring to change the agent, and re-measure every change with that same machinery; without it you cannot tell help from harm [B12-001]. Fix accuracy first in order of effort (prompt, then architecture, then model-level), cut cost only once accuracy meets requirements, and keep the Analyze-Measure-Improve loop running because each fix can move the failure distribution [B12-031, B12-056].

## Frameworks Introduced
- **Effort-tiered accuracy optimization (Low / Medium / High)**
  - When to use: an agent fails evals or annoys users.
  - How:
    1. *Low: prompt refinement.* Fix Gulf of Specification failures first (the prompt never said what was wanted, so the model guessed reasonably and wrongly); they need only a prompt edit, not better generalization [B12-002]. Do this before building evaluators, since measuring generalization on an undefined task is pointless [B12-003]. Give ambiguous user terms an explicit default meaning [B12-005]. Add 2-3 few-shot pairs aimed at observed failures [B12-006]. Optional: a persona for tone on open-ended tasks [B12-009]; step-by-step reasoning for logic or multi-step tasks [B12-010]. Validate edits against the CI golden sets [B12-012].
    2. *Medium: change how the agent works* (when prompt edits fall short). Split one monolithic call into focused, separately evaluable steps so a failure maps to one step [B12-013]. Tune retrieval: query rewriting, chunking, chunk count, a light reranker [B12-014]. Optionally summarize raw context into a structured form before the model sees it [B12-015]; fix tool descriptions (e.g. state the argument format) [B12-017]; add self-consistency (sample one prompt several times at temperature > 0, take the majority), best kept for high-stakes calls [B12-018]; a second verifier call, usually only on the most important outputs [B12-019]; cheap synchronous guardrails such as a regex or a SQL parser [B12-020].
    3. *High: model-level changes,* only after prompt and architecture changes have failed [B12-021].
  - Why it works: prompt edits are quick to try. The authors find prompt optimization and fine-tuning harder to debug and maintain [B12-030].

- **Model-level options (High effort)**
  - Fine-tuning is an option when you have hundreds of good labeled examples and prompting cannot fix the issue [B12-022]. Start with PEFT (LoRA/QLoRA: small low-rank adapters, QLoRA on a 4-bit base) rather than full fine-tuning [B12-023]; 50-200 good examples often suffice on a narrow task [B12-024]. Preference tuning (DPO, KTO) helps when the failure is style or quality, not correctness [B12-025].
  - Economics gate: savings from a smaller tuned model must exceed training, serving and upkeep cost [B12-026]; serving (own GPUs via vLLM/TGI, or a host) is its own line item [B12-067].
  - Human review: for high-stakes or hard-to-detect failures you may have reviewers annotate a small regular sample; labels feed datasets and surface modes automated evaluators miss [B12-027].
  - Prompt as tunable artifact: for prompts reused at volume you may test variants on held-out golden sets and keep winners [B12-028]. Automated optimizers (DSPy, TextGrad, OPRO) need a well-defined evaluation function plus enough labels to measure gains [B12-029].

- **Table 12-1 decision framework**: work down the table, using up cheap rows before heavy ones [B12-059], and match the row to the observed failure type [B12-063].

- **Cost optimization** (only once accuracy meets requirements [B12-031]): find the largest cost drivers, change them, confirm quality with evaluators [B12-032]. Levers in Reference Tables.

- **Model cascade (proxy / oracle)**
  - When to use: an expensive step (e.g. an LLM judge) runs at volume and you want the same accuracy for less.
  - Set a target for **overall cascade agreement**. Its denominator is all queries, including escalations answered by the oracle [B12-043]. The cascade needs a verdict and a usable confidence score to accept a proxy answer. An open-ended proxy needs structured output [B12-044].
  - Calibrate on held-out examples. For each candidate cutoff, measure **proxy agreement on accepted queries**: count oracle matches among queries with confidence at or above the cutoff and divide by the number of those queries. Choose the lowest cutoff whose accepted subset meets the target [B12-050, B12-060]. In production, use the proxy for that subset and the oracle for everything else [B12-051]. Each additional proxy can have its own calibrated cutoff [B12-054].
  - Why it works / failure mode: the threshold comes from how proxy confidence tracks agreement with the oracle on held-out data, not from validating confidence against human labels [B12-046]. If no threshold reaches the target, route everything to the oracle: no savings, nothing broken [B12-052]. The oracle is the team's best available system. The cascade aims to match its answers at lower cost [B12-064].

## Key Concepts
- **Distillation**: fine-tune a small student on a large teacher's outputs; the student will not exceed the teacher [B12-041].
- **Logprob**: natural log of a token probability, always <= 0 [B12-047].
- **Verbalized confidence**: a self-reported score (e.g. 0-10) in a separate structured field [B12-062].
- **KV-cache prefix reuse**: providers reuse cached key/value states only for an exactly matching prompt prefix [B12-037].
- **Routing**: a classifier picks the model up front, with no cheap first try [B12-055].

## Mental Models
- Improvement is a ladder: climb a rung only when the one below is used up [B12-059, B12-021].
- Model confidence is just another noisy model output; never read it as correctness [B12-045].
- A fix may change which errors occur most often. Fresh error analysis can reveal that shift [B12-056].
- Escalated queries take two calls, but average latency can fall when the proxy handles roughly 70%–80% of queries on its own [B12-053]. A router gets one model choice per query, so it needs a reliable classifier. Some teams reserve a cascade for cases their router finds ambiguous [B12-055].

## Anti-patterns
- **Reusing CI cases as few-shot examples**: scores rise without better behavior on new inputs [B12-007].
- **Free-form proxy output in a cascade**: nothing to threshold, and string matching misjudges agreement between differently worded valid answers [B12-044, B12-049].
- **Top-token logprobs as confidence for multi-token answers**: no whole-response probability; use a structured verbalized field instead [B12-062].
- **Trusting verbalized confidence**: fair on classification, much weaker on open-ended output; instruction-tuned or fine-tuned models tend to calibrate worse than base models [B12-048].
- **Variable content before static instructions**: kills prefix caching; even whitespace drift breaks it [B12-037, B12-038].
- **Shipping a distilled student without comparing its error profile to the teacher's**: it inherits teacher mistakes and tends to be worse calibrated on rare inputs [B12-041].
- **Jumping to fine-tuning or prompt optimization early**: harder to debug and maintain [B12-030].

## Code Examples
This example derives binary confidence from two observed logprobs. It evaluates each cutoff on the entire group that would be accepted in production [B12-047, B12-061, B12-050, B12-060, B12-052].
```python
import math
from collections import defaultdict

def binary_confidence(top_logprobs, labels=("true", "false")):
    first, second = labels
    a, b = top_logprobs.get(first), top_logprobs.get(second)
    if a is None or b is None or max(a, b) == -math.inf:
        return None, None
    # Normalize the larger probability using the ratio of the smaller to it.
    label = first if a >= b else second
    return label, 1 / (1 + math.exp(-abs(a - b)))

def calibrate_threshold(rows, r=0.95):
    """Rows contain (confidence, agrees_with_oracle)."""
    by_confidence = defaultdict(list)
    for confidence, agrees in rows:
        if confidence is not None:
            by_confidence[confidence].append(agrees)
    accepted = matches = 0
    threshold = None
    for confidence in sorted(by_confidence, reverse=True):
        group = by_confidence[confidence]
        accepted += len(group)
        matches += sum(group)
        if matches / accepted >= r:
            threshold = confidence
    return threshold

def answer(query, proxy, oracle, t):
    if t is None:
        return oracle(query)
    verdict, conf = proxy(query)
    if conf is None or conf < t:
        return oracle(query)
    return verdict
```

## Reference Tables
**Table 12-1 (paraphrased)** [B12-059, B12-063]

| Strategy | Effort | Data needed | Fits |
|---|---|---|---|
| Prompt refinement | Low | a few failing cases | unclear spec, format slips, missing constraints |
| Architecture (decomposition, retrieval, tools) | Medium | grasp of failure patterns | multi-step errors, missing info, complex flows |
| Automated prompt optimization | Medium | 50+ labels + eval function | manual iteration has plateaued |
| PEFT (LoRA/QLoRA) | High | 50-200+ labels | narrow tasks prompting cannot fix |
| Full fine-tune / preference tuning | High | 500+ labels or preference pairs | recurring style, tone or format issues across tasks after PEFT falls short |
| Distillation + cascade | High | large labeled set + oracle | cost on high-volume, well-understood tasks |

**Cost levers**

| Lever | Key point | Ids |
|---|---|---|
| Right-size models | smallest model meeting each step's bar; big ones for hard or high-stakes steps | [B12-033] |
| Fewer tokens | concise instructions; tune retrieved-doc count | [B12-034] |
| Summarize once | cheaper model condenses a long shared document | [B12-035] |
| Compact output | request brevity when appropriate. For a known output structure, a compact format such as YAML can save tokens | [B12-036] |
| Cache-friendly prompts | static prefix first, variable data last, stable formatting; check cached-token pricing | [B12-037, B12-038, B12-039] |
| Batching | offline work (evals over traces, CI scoring), not real-time | [B12-040] |
| Distillation | mainly high volume; else a cascade may fit better | [B12-042] |

Numbers stated: Anthropic-reported cache hits at 10% of base input price and up to 85% lower latency on long prompts; OpenAI Batch API at half price within 24 hours [B12-039, B12-040]. Figures: [not in extracted text].

## Worked Example
An analytics team already trusts its judge for deciding whether SQL answers use the requested time grain. It tests a cheaper proxy to reduce the cost of reviewing production traces [B12-031, B12-032].

1. The team wants the cascade to match the oracle on at least 95% of all traces [B12-043]. Its binary proxy uses the two label logprobs. For free-form answers, a proxy could return a separate confidence field and the team could assess agreement offline with a trusted judge or human labels [B12-061, B12-049, B12-062].
2. On 100 held-out traces, suppose the lowest qualifying cutoff admits 80 cases, of which 76 match the oracle. Proxy agreement in the admitted group is 76/80 = 95%. The other 20 receive the oracle's answer, so overall cascade agreement is (76 + 20)/100 = 96% on this set [B12-050, B12-060].
3. At runtime, low-confidence requests incur an extra call. If no cutoff qualifies, the oracle handles every request. A proxy whose confidence better predicts agreement may save more calls [B12-051, B12-052, B12-053, B12-065]. Recheck the mix of failures after deployment [B12-056].

## Key Takeaways
1. Before building an evaluator, try comparing the ten poorest outputs with the instructions the model received. The authors traced roughly half of their early failures to requirements the prompt left unclear [B12-004].
2. Keep few-shot examples disjoint from CI cases; with a big library you may retrieve the nearest examples per query by embedding similarity [B12-007, B12-008].
3. For reasoning models, adjusting the thinking budget (if exposed) is preferred, since an explicit step-by-step instruction can interfere and may hurt [B12-011].
4. Check each change with evaluators and CI; you may also test at scale with LLM-simulated conversations that measure the target failure rate (DoorDash measured hallucination rate this way after its context-summarization fix) [B12-001, B12-016, B12-015].
5. Never take confidence at face value; derive cascade thresholds from proxy-oracle agreement [B12-045, B12-046].
6. Keep the loop alive: refresh datasets and taxonomies, add evaluators for new modes, push fixes through CI; even a weekly informal pass compounds, and the lifecycle is a way of thinking, not a frozen recipe [B12-057, B12-058, B12-066].

## Connects To
Ch 1 (lifecycle, token probabilities), Ch 3 (error analysis), Ch 5 (binary LLM judges as proxy/agreement scorer), Ch 7/8 (retrieval and tool-calling evaluation), Ch 9 (CI golden sets, guardrails, monitoring), Ch 10 (annotation interface), Ch 11 (data analysis). External: FrugalGPT, RouteLLM, DSPy/TextGrad/OPRO.

## Data-agent lens (ADAPTATION)
- Resolve gaps in the specification first [B12-002]. Spell out the ambiguity policy [B01-026, B02-032], including any default definition [B12-005]. **ADAPTATION** — For a term such as “active user,” state the applicable default. If a missing definition could change the answer, mark Metric definition FAIL and ask which definition to apply.
- A SQL parser can check a query before execution [B12-020]. Mode A can use a parser result or an authorized dry-run in the trace as tool-call evidence. **ADAPTATION** — Compare row counts and units with the request and accept a zero when the trace shows that no records qualify.
- ADAPTATION, Mode A: cite trace evidence for each PASS and show the reader every unresolved FAIL. The agent’s confidence cannot establish a PASS. For a headline number, a second independent query that re-derives it plays the verifier role [B12-045, B12-019, B12-010].
- ADAPTATION, Mode B: decompose the harness by stage (question parsing, schema linking, SQL generation, execution, narrative) and score each; tune schema/table retrieval like RAG retrieval [B12-013, B12-014].
- ADAPTATION, Mode B: keep few-shot NL-to-SQL pairs disjoint from the golden set, deduplicated by normalized SQL or question fingerprint [B12-007].
- ADAPTATION, Mode B: for a cheap SQL-judge cascade, define proxy-oracle agreement by result-set equality on executed queries, not SQL string match [B12-049, B12-043].
- ADAPTATION, Mode B: keep schema docs and rules as a static prompt prefix with the user question last, so bulk eval runs benefit from caching and can be batched [B12-037, B12-040].
- ADAPTATION, both modes: after any prompt or model swap, rerun the golden set and a fresh trace review before trusting prior pass rates [B12-056, B12-012].
