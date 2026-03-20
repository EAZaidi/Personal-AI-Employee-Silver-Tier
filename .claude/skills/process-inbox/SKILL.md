---
name: process-inbox
description: |
  Process all pending items in the AI Employee vault's Needs_Action folder.
  Reads each item, analyzes it, creates a plan, updates the Dashboard, and
  moves completed items to Done. Use when new files have been detected by
  the watcher or when you want to process the inbox queue.
user_invocable: true
---

# Process Inbox

Process all pending action items in the AI Employee vault.

## Instructions

1. **Read** all `.md` files in `AI_Employee_Vault/Needs_Action/` (skip `.gitkeep`)
2. For each item:
   a. Read the frontmatter to understand the type and priority
   b. Read any associated files (non-.md files with matching names)
   c. **Analyze** the content and determine what action is needed
   d. Create a plan file in `AI_Employee_Vault/Plans/` with the format:
      ```
      ---
      created: <ISO timestamp>
      source: <original filename>
      status: completed
      ---
      ## Objective
      <what needs to be done>

      ## Analysis
      <your analysis of the item>

      ## Actions Taken
      - [x] <action 1>
      - [x] <action 2>
      ```
   e. Move the processed `.md` file and any associated files to `AI_Employee_Vault/Done/`
3. **Update** `AI_Employee_Vault/Dashboard.md`:
   - Update the "Recent Activity" table with what was processed
   - Update the "Quick Stats" counts
   - Update the `last_updated` timestamp in frontmatter
4. **Log** each action by appending to `AI_Employee_Vault/Logs/<today>.json` (JSON-lines format):
   ```json
   {"timestamp": "<ISO>", "action_type": "item_processed", "actor": "claude_code", "source": "<filename>", "result": "success"}
   ```

## Rules
- Follow `AI_Employee_Vault/Company_Handbook.md` for approval thresholds
- If an item requires human approval (per handbook rules), create an approval file in `AI_Employee_Vault/Pending_Approval/` instead of acting directly
- Never delete original files - always move to Done
- If Needs_Action is empty, report "No pending items" and update Dashboard

## Example Output
After processing, the user should see:
- Plan files created in `/Plans`
- Items moved to `/Done`
- Dashboard updated with activity log
- Audit entries in `/Logs`
