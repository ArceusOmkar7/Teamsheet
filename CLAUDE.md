# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

---

## Design Rules: Events, Waits, Lookups

### 1. Wait on signals, not guesses
- Never add `sleep(n)`, `setTimeout`, or "wait 5s" and hope the work is done.
  Wait on the real signal: event, callback, promise, queue message, webhook,
  state change.
- Register the listener BEFORE you trigger the action. Else you can miss the event.
- No signal available? Poll the real condition (not a fixed delay), with
  backoff and a hard deadline.
- Every wait needs a deadline. A deadline means "give up and raise a clear
  error". It never means "assume done". No unbounded waits.
- Fixed delays are OK only for real time logic: debounce, throttle, TTL,
  rate limit, retry backoff. Add a one-line comment saying why.
- Prefer push over pull. Use webhooks or subscriptions. If the source can
  drop events, add a slow reconciliation poll as a safety net.

### 2. Make event handling safe
- Assume at-least-once delivery. Handlers must be idempotent. Dedupe by event ID.
- Ack fast (2xx), then queue the work. No heavy work in the handler.
- Retry transient errors with exponential backoff and jitter. Cap retries.
  Send the rest to a dead-letter queue.
- Don't assume event order unless it is guaranteed. Use version or
  sequence numbers.

### 3. Lookups: O(1) by design
- Repeated search over a collection: build a Map/Set/dict once, keyed on
  the field you query by.
- No `find` / `filter` / `includes` / `in list` inside a loop.
- No nested loops over two collections joined on a key. Index one side.
- Sort once, outside the loop. Use binary search on sorted data.
- No N+1. Batch or join DB and API calls.
- No `await` in a loop for independent work. Run in parallel with a
  concurrency cap.
- Stream big inputs. Don't load everything into memory.
- No string concat in loops. Use join or a builder.
- Keep every index in sync. Update it on every write path, or rebuild it
  from one place. A stale index is a bug.

### 4. Judgment
- Small, fixed n (under ~100) with clear code beats a clever index.
  Don't build a map for a 5-item list.
- Real 2D/grid work needs nested loops. That's fine.
- Hash lookup is O(1) on average, not guaranteed, and costs memory.
  Say so when the trade-off matters.
- If you break a rule on purpose, leave a one-line comment why.

---

<!-- >>> projectmem bridge >>> -->
## projectmem (MANDATORY)

This project uses projectmem for persistent memory + workflow rules.

SESSION START — call these three MCP tools, in this order, BEFORE
answering ANY question about this project:

  1. `get_instructions()` — loads the project's mandatory workflow
     rules. Without this you will not know how to log work
     correctly, when to use `add_note` vs `add_decision`, or how
     the event log is structured.
  2. `get_summary()` — loads project content. Do NOT answer from
     conversation history or by re-reading package.json / README /
     source files.
  3. `get_project_map()` — loads structural layout when relevant.

BEFORE modifying ANY file:
  - Call `precheck_file(path)` — check failure history first.

DURING work — use MCP write tools, NEVER edit `.projectmem/`
files directly via filesystem write:
  - On a bug discovery → `log_issue(summary, location)`.
  - After each fix attempt → `record_attempt(summary, outcome)`.
  - After confirmation → `record_fix(summary)`.
  - On a design choice → `add_decision(summary)`.
  - On a gotcha / setup detail → `add_note(summary)`.

Editing `.projectmem/summary.md` or `.projectmem/PROJECT_MAP.md`
directly bypasses event logging and breaks audit replay. The
summary file regenerates from `events.jsonl` automatically — write
via the MCP tools and the summary will follow.

Do not re-scan source files when MCP tools can give you the same
answer in ~500 tokens instead of ~5000. This is not optional.
<!-- <<< projectmem bridge <<< -->
