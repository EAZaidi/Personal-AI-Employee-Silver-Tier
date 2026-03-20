---
name: generate-briefing
description: |
  Generate a Monday Morning CEO Briefing that summarizes business performance,
  activity metrics, goal progress, bottlenecks, and proactive recommendations.
  Reads Business_Goals.md, vault activity logs, Done items, and pending queues
  to produce an executive summary. Use weekly (Mondays) or on-demand for review.
user_invocable: true
---

# Generate CEO Briefing

Produce a comprehensive business performance briefing for the reporting period.

## Instructions

### Step 1: Determine Reporting Period

- **Default:** last 7 days (from today minus 7 days to today)
- **If an argument is provided** (e.g., "last 30 days" or "2026-01-01 to 2026-01-14"), parse and use that range
- Note the period start and end dates — they will appear in every section

### Step 2: Read Business Context

1. **`AI_Employee_Vault/Business_Goals.md`** — extract:
   - Monthly revenue target and current MTD amount (if present)
   - Active projects with names, due dates, and budgets
   - Key metrics table (target values and alert thresholds)
   - Subscription audit rules

2. **`AI_Employee_Vault/Company_Handbook.md`** — extract:
   - Any KPIs or SLA rules (e.g., "respond to clients within 24 hours")

3. **`AI_Employee_Vault/Briefings/`** — read the most recent previous briefing to compare metrics (for trend arrows ↑↓→)

### Step 3: Collect Activity Data

4. **Scan `AI_Employee_Vault/Logs/`** for all `.json` files in the reporting period:
   - Read each file (JSON-lines format)
   - Count by `action_type`:
     - `email_sent` → emails sent count
     - `linkedin_post_published` → LinkedIn posts count
     - `plan_created` → plans created count
     - `item_processed` → items processed count
     - `approval_executed` → approvals executed count
   - Note any entries with `"result": "failed"` → error count

5. **Scan `AI_Employee_Vault/Done/`** for files created in the reporting period:
   - List each with its type (from frontmatter) and a brief description
   - Identify completed project milestones

6. **Scan `AI_Employee_Vault/Plans/`** for active plans:
   - Count active plans (status: active)
   - Flag any plans older than 7 days with status still "active" as potential bottlenecks

### Step 4: Check Pending Queues

7. Count items in:
   - `AI_Employee_Vault/Needs_Action/` — items awaiting processing
   - `AI_Employee_Vault/Pending_Approval/` — items awaiting human decision
   - Check `Pending_Approval/` for items past their `expires` timestamp → overdue count

### Step 5: Analyze Against Goals

8. **Revenue progress** — if Business_Goals.md has a monthly target and current MTD, calculate:
   - `% of target achieved = (current MTD / monthly target) * 100`
   - Flag if below expected pace (expected = target * days_elapsed / days_in_month)

9. **Project status** — for each active project in Business_Goals.md:
   - Check if its due date falls within or before the reporting period
   - Check Done/ for evidence of milestone completion
   - Flag as ⚠️ AT RISK if due within 7 days with no recent activity

10. **KPI performance** — compare any logged metrics against thresholds in Business_Goals.md

11. **Subscription audit** — look for recurring transaction patterns in logs or Done items:
    - Flag subscriptions with no associated activity in 30+ days
    - Flag any cost increase entries

### Step 6: Generate Proactive Suggestions

Based on the data collected, produce 3–5 specific, actionable suggestions:
- Slow task areas: if the same type of item keeps appearing in Needs_Action, suggest automation
- Upcoming deadlines: list projects due in the next 14 days
- Cost optimization: flag unused subscriptions or redundant tools
- Workflow improvements: if approval queue is consistently backlogged, suggest threshold adjustment
- Quick wins: tasks in Plans/ that are simple and can be completed immediately

### Step 7: Write the Briefing

Save to `AI_Employee_Vault/Briefings/<YYYY-MM-DD>_CEO_Briefing.md`:

```markdown
---
generated: <ISO timestamp>
period_start: <YYYY-MM-DD>
period_end: <YYYY-MM-DD>
tier: silver
---

# Monday Morning CEO Briefing
**Period:** <start date> – <end date>

## Executive Summary
<2–3 sentences: overall performance, key highlight, one area of concern>

## Activity Metrics
| Metric | This Period | Last Period | Trend |
|--------|-------------|-------------|-------|
| Emails Sent | X | X | ↑/↓/→ |
| LinkedIn Posts | X | X | ↑/↓/→ |
| Tasks Completed | X | X | ↑/↓/→ |
| Plans Created | X | X | ↑/↓/→ |
| Approvals Processed | X | X | ↑/↓/→ |
| Errors | X | X | ↑/↓/→ |

## Goal Progress
<Bullet points comparing actual vs. target from Business_Goals.md.
Show revenue %, project status, KPI performance.>

## Completed This Period
<Bullet list of Done items from the period — each with type and brief description>

## Bottlenecks
| Issue | Age | Impact | Recommended Action |
|-------|-----|--------|--------------------|
| <stale plan or overdue item> | X days | H/M/L | <specific suggestion> |

## Pending Items Requiring Attention
- **Needs Action:** X items
- **Pending Approval:** X items (X overdue ⚠️)
- **Active Plans:** X plans

## Proactive Suggestions
1. <specific actionable recommendation>
2. <specific actionable recommendation>
3. <specific actionable recommendation>

## Upcoming Deadlines (Next 14 Days)
| Project/Task | Due Date | Days Left | Status |
|-------------|----------|-----------|--------|
| <item> | <date> | X | On Track / At Risk |

---
*Generated by AI Employee v0.1 | Silver Tier*
```

### Step 8: Finalize

12. **Update `AI_Employee_Vault/Dashboard.md`** — add link to new briefing in Recent Activity

13. **Log** the briefing generation:
    ```json
    {"timestamp": "<ISO>", "action_type": "briefing_generated", "actor": "claude_code", "period": "<start>_to_<end>", "file": "<briefing filename>", "result": "success"}
    ```

14. **Notify** user:
    > "CEO Briefing generated for <period>. Saved to `Briefings/<filename>`."

---

## Rules

- **Read-only** — never modify Business_Goals.md, Logs, or any source files during briefing
- **Honest about gaps** — if data is insufficient for a metric, show `N/A — insufficient data` instead of guessing
- **Subscription audit** — always flag: subscriptions with >30 days no activity, cost increases >20%, or duplicates
- **Specific suggestions only** — avoid generic advice ("work harder"); every suggestion must reference a specific vault item
- **Generate even if vault is sparse** — produce the briefing with available data and note clearly what data was missing
- **Trend arrows** — only show ↑↓ if you have a previous briefing to compare against; otherwise show → (no data)
