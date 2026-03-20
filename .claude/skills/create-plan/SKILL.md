---
name: create-plan
description: |
  Create a detailed Plan.md for a task or inbox item using a structured reasoning loop.
  Analyzes the item deeply, breaks it into actionable steps, identifies dependencies
  and approval requirements, and writes a structured plan file. Use when processing
  complex inbox items that need a clear execution roadmap before action is taken.
user_invocable: true
---

# Create Plan

Generate a detailed execution plan for a task or inbox item.

## Instructions

### Step 1: Identify the Item to Plan

- If invoked with an argument (e.g., `create-plan EMAIL_client_a.md`), plan that specific file
- Otherwise, read all `.md` files in `AI_Employee_Vault/Needs_Action/` (skip `.gitkeep`) and select the **highest-priority unplanned item** (check `AI_Employee_Vault/Plans/` to avoid re-planning)

If no items exist to plan, report "Nothing to plan — Needs_Action is empty" and stop.

### Step 2: Read All Context

1. The item's full `.md` file content including frontmatter
2. Any associated non-`.md` files with the same base name
3. `AI_Employee_Vault/Company_Handbook.md` — rules, approval thresholds, constraints
4. `AI_Employee_Vault/Business_Goals.md` — strategic context and priorities
5. Similar past plans from `AI_Employee_Vault/Plans/` (last 3 most relevant) for reference patterns
6. Relevant `Done/` files for context on how similar tasks were handled

### Step 3: Reason Through the Task

Work through these questions systematically:

- **Objective:** What does success look like in one sentence?
- **Known facts:** What information is clearly provided?
- **Unknowns:** What information is missing and how to get it?
- **External actions needed:** Does this require email, browser, API call, or social post?
- **Approval gates:** Per Company_Handbook.md, which steps need human approval?
- **Dependencies:** What must happen before each step?
- **Risks:** What could go wrong and how serious is it?
- **Complexity:** Is this a 2-step task or a 10-step workflow?

### Step 4: Write the Plan

Save to `AI_Employee_Vault/Plans/PLAN_<source_basename>_<YYYYMMDD>.md`:

```markdown
---
created: <ISO timestamp>
source: <original filename>
status: active
priority: <high|medium|low>
estimated_steps: <number>
requires_approval: <true|false>
---

## Objective
<One sentence: what success looks like when this task is fully complete>

## Context
- **Source:** <type of item — email, file_drop, whatsapp, etc.>
- **Priority:** <reasoning for the priority level assigned>
- **Key facts:** <bullet list of important details from the item>
- **Business context:** <how this relates to current goals from Business_Goals.md>

## Reasoning
<Step-by-step analysis of what needs to happen and why. Explain the logic.
Reference specific rules from Company_Handbook.md where relevant.
Note any assumptions being made.>

## Execution Steps
- [ ] Step 1: <action> — <which skill or tool to use>
- [ ] Step 2: <action> — <which skill or tool to use>
- [ ] Step 3: <action> — <which skill or tool to use> ⚠️ REQUIRES APPROVAL
- [ ] Step 4: <action> — <which skill or tool to use>

## Approval Requirements
| Step | Reason for Approval | Threshold from Handbook |
|------|---------------------|------------------------|
| Step 3 | <why approval needed> | <rule reference> |

## Risks & Mitigations
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| <risk description> | H/M/L | H/M/L | <how to handle it> |

## Success Criteria
- [ ] <measurable outcome 1>
- [ ] <measurable outcome 2>

## Notes
<Any additional constraints, open questions, or context that doesn't fit above>
```

### Step 5: Log and Update

5. **Update Dashboard** — add to Recent Activity: `Plan created for <source>`

6. **Log** the plan creation:
   ```json
   {"timestamp": "<ISO>", "action_type": "plan_created", "actor": "claude_code", "source": "<source filename>", "plan": "<plan filename>", "steps": <number>, "requires_approval": <true|false>, "result": "success"}
   ```

7. **Report** to user:
   > "Plan created: `Plans/<plan_filename>` — <N> steps, approval required: <yes/no>"

---

## Rules

- **Read Company_Handbook.md first** — never plan actions that violate handbook rules
- **Mark approval steps clearly** — use ⚠️ REQUIRES APPROVAL on any step that triggers a handbook threshold
- **Plans are read-only for Needs_Action** — do not move or modify the source item
- **Do not execute** — this skill only plans; execution is handled by `process-inbox` or `review-approvals`
- **Honest about unknowns** — if context is insufficient to plan a step, mark it `Step X: [NEEDS CLARIFICATION] <question>` rather than guessing
- **One plan per item** — check Plans/ before creating to avoid duplicates
