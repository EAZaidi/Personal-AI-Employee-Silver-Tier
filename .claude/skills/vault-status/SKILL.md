---
name: vault-status
description: |
  Check the current status of the AI Employee vault. Reports counts of items
  in each folder, recent activity, and any issues. Use to get a quick overview
  of the AI Employee's state.
user_invocable: true
---

# Vault Status

Report the current state of the AI Employee vault.

## Instructions

1. **Count files** in each vault folder (exclude `.gitkeep`):
   - `AI_Employee_Vault/Inbox/`
   - `AI_Employee_Vault/Needs_Action/`
   - `AI_Employee_Vault/Done/`
   - `AI_Employee_Vault/Plans/`
   - `AI_Employee_Vault/Pending_Approval/`
   - `AI_Employee_Vault/Approved/`
   - `AI_Employee_Vault/Rejected/`
   - `AI_Employee_Vault/Logs/`
   - `AI_Employee_Vault/Briefings/`

2. **Read recent activity** from `AI_Employee_Vault/Dashboard.md`

3. **Check for issues**:
   - Items in Needs_Action older than 24 hours (stale)
   - Items in Pending_Approval older than 48 hours (overdue)
   - Any error entries in today's log file

4. **Report** a concise status summary to the user:
   ```
   ## AI Employee Vault Status

   ### Folder Counts
   - Inbox: X items
   - Needs Action: X items
   - Done: X items
   - Pending Approval: X items
   ...

   ### Issues
   - (any stale/overdue items or errors)

   ### Recent Activity
   - (last 5 entries from Dashboard)
   ```

## Rules
- This is a read-only operation - do not modify any files
- If a folder doesn't exist, note it as a warning
- Report timestamps in a human-readable format
