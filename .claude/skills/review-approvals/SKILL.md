---
name: review-approvals
description: |
  Human-in-the-loop approval workflow manager. Scans Pending_Approval to report
  what needs review, then processes items that have been moved to Approved or
  Rejected folders by executing the appropriate action or logging the rejection.
  Use to check the approval queue or after moving files to Approved/Rejected.
user_invocable: true
---

# Review Approvals

Process the human-in-the-loop approval queue.

## Step 1: Report Pending Approvals

1. **Scan** `AI_Employee_Vault/Pending_Approval/` for `.md` files (skip `.gitkeep`)
2. **For each pending item**, read the frontmatter and summarize:

   ```
   ## Pending Approvals (X items)

   | # | File | Action | Created | Expires | Summary |
   |---|------|--------|---------|---------|---------|
   | 1 | EMAIL_client_a_... | send_email | 2026-01-07 10:30 | 2026-01-08 | To: client@example.com |
   | 2 | LINKEDIN_POST_... | linkedin_post | 2026-01-07 09:00 | 2026-01-08 | "New service launch..." |
   ```

3. **Flag overdue items** — if current time is past the `expires` timestamp, mark as ⚠️ OVERDUE

4. **If Pending_Approval is empty**, report "No items awaiting approval." and proceed to check Approved/Rejected.

---

## Step 2: Process Approved Items

5. **Scan** `AI_Employee_Vault/Approved/` for `.md` files (skip `.gitkeep`)

6. **For each approved item**, read the `action` field from frontmatter and execute the corresponding skill:

   | `action` value | Execution |
   |----------------|-----------|
   | `send_email` | Invoke `send-email` skill Phase 2 with the approved file's content |
   | `linkedin_post` | Invoke `post-linkedin` skill Phase 2 with the approved file's content |
   | `payment` | ⛔ DO NOT execute — notify user: "Payment actions require manual execution. File: `<filename>`" |
   | `file_delete` | Delete the specified file after logging; request confirmation first |
   | `calendar_event` | Create the event via calendar MCP if available |
   | `custom` | Read the `instructions` field in frontmatter and follow those instructions |

7. **After successful execution**, move the approved file to `AI_Employee_Vault/Done/`

8. **On execution failure**:
   - Log the error
   - Move the file **back** to `AI_Employee_Vault/Pending_Approval/` with an error note prepended to the file
   - Notify the user

9. **Log** each execution:
   ```json
   {"timestamp": "<ISO>", "action_type": "approval_executed", "actor": "claude_code", "file": "<filename>", "action": "<action>", "result": "success|failed"}
   ```

---

## Step 3: Process Rejected Items

10. **Scan** `AI_Employee_Vault/Rejected/` for `.md` files (skip `.gitkeep`)

11. **For each rejected item**:
    - Log the rejection:
      ```json
      {"timestamp": "<ISO>", "action_type": "approval_rejected", "actor": "human", "file": "<filename>", "action": "<action>", "result": "rejected"}
      ```
    - Check if a related Plan.md exists in `AI_Employee_Vault/Plans/` (match by source filename)
    - If found, update the relevant step in the plan to `- [x] Step N: <action> — REJECTED by human`
    - Move the rejected file to `AI_Employee_Vault/Done/`

---

## Step 4: Handle Expired Items

12. **For items in `Pending_Approval/` that are past their `expires` timestamp**:
    - Create `AI_Employee_Vault/Expired_Approvals/` folder if it doesn't exist
    - Move the expired item to `AI_Employee_Vault/Expired_Approvals/`
    - Log:
      ```json
      {"timestamp": "<ISO>", "action_type": "approval_expired", "actor": "system", "file": "<filename>", "action": "<action>"}
      ```
    - Update Dashboard

---

## Step 5: Summary Report

13. **Update Dashboard** with current approval queue status

14. **Log** the review run:
    ```json
    {"timestamp": "<ISO>", "action_type": "approvals_reviewed", "actor": "claude_code", "executed": X, "rejected": X, "expired": X, "still_pending": X, "result": "success"}
    ```

15. **Report** to user:
    ```
    Approval Review Complete:
    - Executed: X actions
    - Rejected: X actions
    - Expired: X actions
    - Still pending: X items (list filenames)
    ```

---

## Rules

- **Never execute without explicit Approved/ placement** — only act on items the human moved to `Approved/`
- **Payment actions = manual only** — never automate payment execution regardless of approval status
- **Exact content** — execute the action using the content as written in the approval file, no modifications
- **Failure = return to queue** — if execution fails, move back to `Pending_Approval/` with error note
- **Audit trail** — log every approval decision with timestamp; approved items get `actor="human"` in log
- **Expired items are not deleted** — move to `Expired_Approvals/` for human review, never delete
