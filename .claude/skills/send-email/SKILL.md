---
name: send-email
description: |
  Draft and send emails via Gmail with human-in-the-loop approval for new contacts
  or sensitive content. Reads context from vault items or plan steps, drafts the email,
  creates an approval request if needed, and sends when cleared. Use when a plan step
  or inbox item requires sending an email. Requires Gmail credentials in watchers/.env
user_invocable: true
---

# Send Email

Draft and dispatch emails via Gmail with appropriate approval gates.

## Prerequisites

Ensure `watchers/.env` contains Gmail credentials:
```
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
GMAIL_REFRESH_TOKEN=your_refresh_token
GMAIL_SENDER_EMAIL=your_email@gmail.com
DRY_RUN=false
```

If `DRY_RUN=true`, the skill logs the intended email without sending it (safe for testing).

---

## Phase 1: Draft Email

### Step 1: Gather Context

1. **If invoked from a Plan step**, read the Plan.md file for:
   - Recipient name and email address
   - Subject and purpose of the email
   - Any specific content requirements

2. **If invoked from a Needs_Action item**, read the item for:
   - The original message context (e.g., client request, invoice ask)
   - Sender details to reply to

3. **Read `AI_Employee_Vault/Company_Handbook.md`** for:
   - Email tone and signature rules
   - Approved/known contacts list
   - Auto-approve thresholds

### Step 2: Draft the Email

Compose the email following these guidelines:
- **Subject:** Specific and informative (not "Follow up" — use "January 2026 Invoice for Project Alpha")
- **Greeting:** Use recipient's first name if known
- **Body:** Context sentence → clear ask or update → next steps
- **Closing:** Professional closing + signature per Company_Handbook.md
- **Length:** Concise — under 300 words unless detailed content is specifically needed

### Step 3: Determine Approval Requirement

Check against `Company_Handbook.md` approval thresholds:

| Condition | Decision |
|-----------|----------|
| Known contact + routine reply | Auto-proceed to Phase 2 |
| New/unknown contact | ⚠️ REQUIRES APPROVAL |
| Attachment included | ⚠️ REQUIRES APPROVAL |
| Content flagged as sensitive | ⚠️ REQUIRES APPROVAL |
| Bulk send (multiple recipients) | ⚠️ REQUIRES APPROVAL |
| Any amount mentioned > $100 | ⚠️ REQUIRES APPROVAL |

### Step 4: Create Approval Request (if required)

Create `AI_Employee_Vault/Pending_Approval/EMAIL_<recipient_name>_<YYYYMMDD_HHMMSS>.md`:

```
---
type: approval_request
action: send_email
to: <recipient email address>
subject: <email subject>
created: <ISO timestamp>
expires: <ISO timestamp + 24 hours>
status: pending
has_attachment: <true|false>
attachment_path: <path or null>
---

## Email Draft

**To:** <recipient name> <recipient@example.com>
**Subject:** <subject>

<email body — exactly as it will be sent>

---

**Signature:**
<signature per Company_Handbook.md>

---

## To Approve
Move this file to `AI_Employee_Vault/Approved/`

## To Edit Then Approve
Edit the email body above, then move to `AI_Employee_Vault/Approved/`

## To Reject
Move this file to `AI_Employee_Vault/Rejected/`
```

Notify user: "Email to `<recipient>` is pending your approval in `Pending_Approval/`."

**Stop here** — do not send until approval is received.

---

## Phase 2: Send Email

This phase runs after approval (triggered by `review-approvals` skill) or directly for auto-approved emails.

### Step 5: Execute Send

Run the Gmail send script:
```bash
uv run python watchers/send_email.py \
  --to "<recipient email>" \
  --subject "<subject>" \
  --body "<email body>" \
  --attachment "<path or omit>"
```

If `DRY_RUN=true` is set in `watchers/.env`, the script logs the email without sending.

### Step 6: Handle the Result

**On success:**
1. Log the action:
   ```json
   {"timestamp": "<ISO>", "action_type": "email_sent", "actor": "claude_code", "target": "<recipient>", "subject": "<subject>", "approval_status": "<approved|auto_approved>", "dry_run": false, "result": "success"}
   ```
2. Move related vault items (Needs_Action source, Plan step update) to Done
3. Update Dashboard with "Email sent to `<recipient>`"

**On failure:**
1. Log the error:
   ```json
   {"timestamp": "<ISO>", "action_type": "email_send_failed", "actor": "claude_code", "target": "<recipient>", "error": "<error message>", "result": "failed"}
   ```
2. Create `AI_Employee_Vault/Needs_Action/EMAIL_RETRY_<timestamp>.md` with error details
3. Report failure to user

---

## Rules

- **Never send to new contacts without approval** — check handbook for known contacts list
- **Rate limit:** maximum 10 emails per hour — check today's log before sending
- **Never include credentials, passwords, or API keys** in email body or subject
- **DRY_RUN first** when setting up — change to `DRY_RUN=false` only when ready for production
- **Exact content respect** — send the approved draft verbatim, no silent changes
- **No payment instructions** in email — for payment emails, always require approval regardless of amount
