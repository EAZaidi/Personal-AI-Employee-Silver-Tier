---
name: post-linkedin
description: |
  Generate and post business content to LinkedIn to generate sales leads.
  Reads business context from the vault, drafts a compelling LinkedIn post,
  creates a human-in-the-loop approval request, and posts when approved using
  browser automation. Use when you want to promote the business on LinkedIn
  or when the LinkedIn watcher triggers a scheduled post.
user_invocable: true
---

# Post to LinkedIn

Generate and publish a business LinkedIn post with human approval.

## Phase 1: Draft Content

1. **Read business context** from:
   - `AI_Employee_Vault/Business_Goals.md` — current goals, revenue targets, active projects
   - `AI_Employee_Vault/Company_Handbook.md` — brand voice, posting rules, hashtag guidelines
   - `AI_Employee_Vault/Done/` — scan the last 5 `.md` files for recent completed work
   - `AI_Employee_Vault/Briefings/` — latest briefing if available for data points

2. **Check for recent posts** — scan `AI_Employee_Vault/Done/` for files named `LINKEDIN_POST_*`:
   - If a post was published **today**, stop and report "Already posted today — skipping."
   - If a post was published in the **last 3 days**, note the topic to avoid repetition

3. **Draft a LinkedIn post** following these guidelines:
   - **Length:** 150–300 words (optimal LinkedIn engagement)
   - **Structure:**
     - Hook: start with a question, bold statement, or counterintuitive insight
     - Body: 1–2 concrete achievements or value propositions from recent vault activity
     - CTA: end with a clear call-to-action (question for comments, invite DMs, or service link)
     - Hashtags: 3–5 relevant hashtags on the final line
   - **Tone:** professional but conversational — match the voice in Company_Handbook.md
   - If no specific topic is found in recent activity, use Business_Goals.md to write about current focus areas

4. **Create an approval request** at `AI_Employee_Vault/Pending_Approval/LINKEDIN_POST_<YYYYMMDD_HHMMSS>.md`:
   ```
   ---
   type: approval_request
   action: linkedin_post
   created: <ISO timestamp>
   expires: <ISO timestamp + 24 hours>
   status: pending
   ---

   ## Proposed LinkedIn Post

   <drafted post content — exactly as it will be published>

   ---

   ## To Approve
   Move this file to `AI_Employee_Vault/Approved/`

   ## To Edit Then Approve
   Edit the post content above, then move this file to `AI_Employee_Vault/Approved/`

   ## To Reject
   Move this file to `AI_Employee_Vault/Rejected/`
   ```

5. **Log** the draft:
   ```json
   {"timestamp": "<ISO>", "action_type": "linkedin_post_drafted", "actor": "claude_code", "result": "pending_approval"}
   ```

6. **Update Dashboard** recent activity and notify user:
   > "LinkedIn post drafted and saved to `Pending_Approval/`. Review and move to `Approved/` to publish."

---

## Phase 2: Execute (triggered by `review-approvals` skill)

This phase runs when an approved `LINKEDIN_POST_*.md` file is detected in `AI_Employee_Vault/Approved/`.

7. **Read the approved file** — extract the post content between the `## Proposed LinkedIn Post` heading and the `---` separator below it.

8. **Open LinkedIn via Playwright** (use the `browsing-with-playwright` skill):
   - Navigate to `https://www.linkedin.com/feed/`
   - Take a snapshot to check login state
   - If not logged in: write `AI_Employee_Vault/Needs_Action/LINKEDIN_LOGIN_REQUIRED_<timestamp>.md` and stop
   - Click "Start a post" button
   - Type the post content using `browser_type`
   - Take a screenshot to verify content before posting
   - Click the "Post" button
   - Wait for the success confirmation message
   - Take a final screenshot and save to `AI_Employee_Vault/Logs/linkedin_post_<timestamp>.png`

9. **Log** the completed action:
   ```json
   {"timestamp": "<ISO>", "action_type": "linkedin_post_published", "actor": "claude_code", "approval_status": "approved", "result": "success"}
   ```

10. **Move files** — move the approved file to `AI_Employee_Vault/Done/` and update Dashboard.

---

## Rules

- **Never post without human approval** — always complete Phase 1 before Phase 2
- **One post per day maximum** — check Done folder before drafting
- **Exact content respect** — post the approved content verbatim, no silent modifications
- **Login failure = stop** — if LinkedIn session is not active, write a Needs_Action item and stop
- Follow all posting rules in `Company_Handbook.md` (e.g., no competitor mentions, approved hashtags)
- If Playwright server is not running, start it using `browsing-with-playwright` skill first
