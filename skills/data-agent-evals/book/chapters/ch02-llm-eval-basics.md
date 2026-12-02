# Chapter 2: LLMs and Evaluation Basics

Strength tags: **must / should / may / heuristic**, as the book states them (critic-corrected). Rule ids are in brackets.

## Core Idea
An "agent" is any system that calls an LLM at least once. Systems sit on a ladder (single call, conversation, retrieval, tools, agent loop, multiagent); each rung adds capability, failure modes and evaluation surface, so autonomy is an early design decision. Every evaluation answers one of two questions: "good enough to ship?" (**absolute**: reference-based or reference-free) or "which option wins?" (**comparative**: pairwise, ranking/leaderboard, A/B). The book concentrates on reference-free absolute evaluation.

## Frameworks Introduced
- **Component ladder**: Single LLM Call → Conversations → Retrieval → Tools → Agent Loops (→ multiagent). Treat each added component as a new source of failure modes (heuristic) [B02-003]. What each rung adds:
  - conversation: history kept, context-length handling, consistency across turns (heuristic) [B02-006]
  - retrieval: answer quality depends on the passages fetched and the model’s use of them (heuristic) [B02-008]
  - tools: call correctness, scope, schema drift (see Anti-patterns)
  - loop: step choice and termination
  - multiagent: each agent plus their interactions (right information passed, coherent overall result) (must) [B02-015]
- **Autonomy spectrum**: from a fixed step sequence to an agent that picks its tools and stopping point. Decide early, from the task and the cost of an error, because the choice sets the evaluation scope (should) [B02-001]. Each extra decision the agent may take widens the behavior space to cover (heuristic) [B02-002].
- **Two evaluation setups**: classify the question before choosing a method (heuristic) [B02-033].
  - *Absolute*: first define "good enough", then test outputs against that bar (should) [B02-034].
    - *Reference-based*: compare to ground truth (exact match, overlap, semantic similarity). Weigh two costs: labels are expensive, and many tasks admit several valid outputs (heuristic) [B02-049]. Use it only where exactly one answer is right, e.g. a correctly extracted field (should) [B02-035].
    - *Reference-free*: check against criteria you define (format, completeness, factuality) with rules or an LLM judge; one practical option when you lack labels (may) [B02-037].
  - *Comparative*: pairwise (A vs B on one input), or ranking ≥3 options aggregated into a leaderboard (e.g. LMArena, internal leaderboards). It becomes useful once one configuration works reliably, which is most teams' first bottleneck (heuristic) [B02-042].
- **Message roles**: `system` (optional; helps consistency across requests (heuristic) [B02-051]), `user` (the task), `assistant` (prior replies), `tool` (results, linked to the call by id).
- **Typical elements of a first prompt**: Role, Objective (incl. what success looks like), Instructions, Context, Reasoning, Output format, Examples (optional), Delimiters (heuristic) [B02-017].
- **ReAct (Yao et al. 2023)**: Thought → Action → Observation, repeated until a final answer; tool-calling APIs run the same cycle internally.
- **Specification vs generalization failure (Ch. 3 preview)**: unclear or incomplete prompt vs inconsistent behavior despite clear instructions. Keep them apart when diagnosing (heuristic) [B02-047].

## Key Concepts
- **Temperature**: sampling setting; the default (usually >0) makes outputs nondeterministic.
- **RAG**: retrieve passages from a store and put them in the prompt beside the query.
- **BM25 / embeddings / cosine similarity**: keyword-overlap ranking / meaning vectors / similarity in [-1, 1].
- **Hybrid search + RRF**: merge keyword and dense rankings by reciprocal rank fusion (Cormack et al. 2009).
- **Tool**: a function the model can request, described by name, description and JSON-schema arguments; the runtime executes it. Retrieval can be viewed as a tool that returns documents for a query (heuristic) [B02-054].
- **MCP**: a standard for tool servers to publish functions and for clients to discover and call them.

## Mental Models
- **Autonomy is evaluation debt.** Each freedom granted (pick a tool, decide to stop, guess intent) widens what tests need to cover (heuristic) [B02-001, B02-002].
- **Use tools where exactness matters.** Arithmetic, system-of-record lookups and canonical formatting go to code, not model generation (should) [B02-009].
- **Two influences on a retrieval-assisted answer.** The passages the retriever finds and the model’s handling of those passages both shape the answer [B02-008].
- **Explicit policies buy predictability.** Writing "ask to clarify" or "infer the likely intent and continue" into the prompt makes behavior easier to judge (should) [B02-032].

## Anti-patterns
- **One sample at default temperature**: the next run may differ. For evaluation, report confidence intervals from repeated samples or use temperature=0 for reproducibility (Ch. 5) (must) [B02-005].
- **Mismatched roles in multi-turn input**: a common source of errors; check that user/assistant turns alternate when debugging conversations (should) [B02-004].
- **Side-effecting tools without guards**: validate tool inputs and review security before an LLM may call anything that changes data or external systems (must) [B02-010].
- **Tool-scope creep**: an MCP server offers 50 tools, the agent should use 3. Verify it stays in its authorized set (must) [B02-012]. Server schemas can change between calls, breaking a previously working agent (heuristic) [B02-011].
- **Unbounded loops**: always cap the step count (book's sketch: 10) (must) [B02-013]. Consider timeouts in production (may) [B02-014].
- **Vague tool specs**: say what the function does, type each argument, state edge cases and scope limits, e.g. "assume US when no country code" (should) [B02-030].
- **"Think step by step" on reasoning models**: asking for reasoning is an option for hard tasks (may); the explicit instruction helps older models and can hurt models that reason internally (heuristic) [B02-020].
- **Ad hoc prompt patching**: fix a failure in the matching template section (new instruction line or format field), not with notes piled into one blob (should) [B02-024].
- **Hardcoded, unversioned prompts**: keep templates in files or config under version control, tagged or hashed (should) [B02-025]. Log prompt version, model version and input with each trace, so a shift can be blamed on a prompt edit, model update or data shift (should) [B02-026].
- **Single-reference scoring of open-ended output**: penalizes valid alternatives (should) [B02-036].

## Code Examples
Own minimal code (not from the book): reference-free checks for an email summary, plus a bounded loop.

```python
import re

def check_summary(summary: str, email: str) -> dict:
    bullets = [l for l in summary.splitlines() if l.startswith("- ")]
    names = set(re.findall(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", summary))
    return {
        "has_sender": bool(re.search(r"^Sender:\s*\S", summary, re.M)),
        "bullets_ok": 1 <= len(bullets) <= 3,
        "no_quoted_thread": not re.search(r"^\s*>", summary, re.M),
        "no_unseen_names": all(n in email for n in names),  # crude invention probe
    }

def run_bounded(step_fn, max_steps=10):
    for i in range(max_steps):
        done, out = step_fn(i)
        if done:
            return {"status": "final", "steps": i + 1, "output": out}
    return {"status": "hit_step_cap", "steps": max_steps, "output": None}
```
- **Demonstrates**: correctness as a rule-checkable criteria set [B02-037, B02-038]; a step cap whose overflow is reported, not hidden [B02-013].

## Reference Tables

| Question | Setup | Method | Use when |
|---|---|---|---|
| Good enough to ship? | Absolute | Reference-based | one genuinely correct answer [B02-035] |
| Good enough to ship? | Absolute | Reference-free (rules / LLM judge) | several valid outputs, no labels [B02-037] |
| Which is better? | Comparative | Pairwise | cheap early dev decisions (may) [B02-043] |
| Which is better? | Comparative | Rigorous A/B test | production change with measurable user impact (should) [B02-044] |

| Retrieval option | Strength | Weakness |
|---|---|---|
| Keyword (BM25) | fast, interpretable, strong with stable vocabulary | misses paraphrases [B02-007] |
| Embedding | matches meaning across wording | harder to see why a doc matched |
| Hybrid (RRF) | each covers the other's misses; a common production default (heuristic) [B02-029] | more moving parts |

Start with a keyword baseline such as BM25 (should) [B02-027]; if it misses relevant cases, you may move to embeddings or hybrid (may) [B02-028]. Formula: `cos(a,b) = a·b / (‖a‖‖b‖)`. Phone target format: E.164.

## Worked Example
**Evaluating the running email summarizer** (reconstructed; names from the book).

1. *System*: a support email from Alice Johnson asks for a password reset and a check of her email on file. Output: a Sender line plus up to three request bullets. The prompt uses the sectioned template [B02-017]; states counts and exclusions, e.g. "no quoted prior-thread text" (should) [B02-018]; puts the email in Context so the model is not guessing (should) [B02-019]; fixes the output structure (should) [B02-021]; separates sections with headers or tags (should) [B02-022]; and is a reusable template with a runtime placeholder (heuristic) [B02-023]. An optional input/output example shows format and detail level (may) [B02-050]. Aim: precise enough to steer, stable enough to predict (heuristic) [B02-016].
2. *Reference-based attempt*: one human summary as reference marks an equally correct, differently worded summary wrong [B02-036, B02-049].
3. *Reference-free instead*: binary checks: Sender field present; request bullet count right (the book's eval text says exactly three, its template up to three); no quoted thread text; optionally, no details beyond the email (may) [B02-038]. Automate with rules or a judge [B02-037].
4. *Golden set when feasible*: a small set of human-labeled outputs (e.g., 50–100) can help validate the judge, catch regressions and track progress (heuristic) [B02-039]. Ch. 3 error analysis yields these labels as a byproduct (heuristic) [B02-040]. For long multi-step agents, curating labeled datasets may be worth it as the product matures, since judges struggle with complex multi-step output (may) [B02-041].
5. *Adding tools*: a `normalize_phone` tool converts a callback number to E.164 [B02-009]. A first tool prompt can reuse the base template plus a "tools and when to use them" section (may) [B02-031]. The ReAct-style agent states an ambiguity policy [B02-032]; its Thought line is optional, mainly a development aid (may) [B02-052].
6. *Pairwise comparison*: once the summarizer works reliably, compare A and B on a specific criterion (which captures the requests without adding anything?) (heuristic) [B02-045].
7. *Run on real data*: inconsistent instruction-following, irrelevant retrieval and uneven quality are where evaluation starts (heuristic) [B02-046]. Analyze them systematically: gather representative cases, group failure types, split specification from generalization failures (heuristic) [B02-053, B02-047].

## Key Takeaways
1. Place the system on the ladder and set autonomy deliberately; together they define the eval surface [B02-001, B02-003].
2. Must-level: reproducible eval runs, validated side-effecting tools, authorized-tool scoping, capped loops, evaluating multiagent interactions [B02-005, B02-010, B02-012, B02-013, B02-015].
3. Without labels, reference-free criteria are one practical option and the book's focus; use reference-based scoring only where exactly one answer is right [B02-035, B02-037].
4. Absolute before comparative; pairwise for cheap decisions, A/B for production changes [B02-042, B02-043, B02-044].
5. The book's code pins a dated model string; swap in your provider's current version. Ch. 9 covers why pinning matters (heuristic) [B02-048].

## Connects To
**Ch 3** error analysis · **Ch 5** CIs for multi-sample runs · **Ch 7 / 8** RAG and tool-use evaluation · **Ch 9** model pinning, comparative evaluation in CI/CD.

## Data-agent lens (ADAPTATION)
- **ADAPTATION**: Mode A (selfcheck) is absolute, reference-free evaluation of one answer before it is reported. Mode B can use absolute evaluation for a single configuration. Once it works reliably, comparisons can help choose between alternatives [B02-033, B02-042].
- **ADAPTATION**: a well-posed SQL metric question usually has one correct value, so reference-based checks fit. A Mode B golden set (e.g., 50–100 question → expected result pairs) can be used to compare values or result sets [B02-035, B02-039]. Narrative parts (explanations, caveats, chart choice) stay reference-free [B02-036, B02-037].
- **ADAPTATION, evidence for Mode A checks**. Each of the 23 checks should receive its own PASS or FAIL verdict [B05-052, B04-029]. If the trace leaves a check unresolved, Mode A records FAIL for that check and names the missing evidence. The checks span four dimensions.
  - **Metric definition** — Follow the agreed ambiguity policy for a metric or time window. If the choice changes the answer, ask the user when reachable or state the assumption alongside the value [B02-032].
  - **Tool-call stages** — Check that the operation and data scope were authorized. Within that scope, apply argument validation and the configured confirmation policy [B02-010, B02-012, B08-059].
  - **Result sanity** — For a calculation made by a tool [B02-009], you can check whether its result is plausible (may) [B05-010].
  - **Answer faithfulness** — You can check reported numbers against tool results or calculations (may) [B02-009, B02-038]. Check that the answer addresses the request in the required format [B02-021].
- **ADAPTATION**: schema and semantic-layer lookup is the retrieval rung; score "right tables/definitions fetched" apart from "used correctly" [B02-008, B02-054]. Query execution is a tool. Hitting the step cap is its own failure category [B02-013].
- **ADAPTATION**: Mode B runs use temperature=0 or multi-sample CIs [B02-005]. Traces log prompt version, model version, input and a warehouse snapshot id, the "data shift" axis for SQL agents [B02-026].
- **ADAPTATION**: multi-step SQL pipelines are where judges struggle; Mode B may lean on labeled ground truth there as the product matures (may) [B02-041].
- **ADAPTATION**: to choose between report-prompt variants, run pairwise with a pointed criterion, e.g. "which states the drivers without unsupported claims?" [B02-043, B02-045].
