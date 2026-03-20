---
name: setup-schedule
description: |
  Configure scheduled tasks for the AI Employee using Windows Task Scheduler
  (Windows) or cron (Mac/Linux). Sets up recurring jobs for inbox processing,
  dashboard updates, CEO briefings, and approval reviews. Use once during
  Silver Tier setup or to update the automation schedule.
user_invocable: true
---

# Setup Schedule

Configure automated scheduling for AI Employee recurring tasks.

## Scheduled Tasks

| Task Name | Trigger | Claude Command |
|-----------|---------|----------------|
| `AIEmployee_ProcessInbox` | Every 30 minutes | `process the inbox` |
| `AIEmployee_ReviewApprovals` | Every 15 minutes | `review approvals` |
| `AIEmployee_UpdateDashboard` | Every hour | `update the dashboard` |
| `AIEmployee_CEOBriefing` | Mondays at 7:00 AM | `generate the weekly CEO briefing` |
| `AIEmployee_VaultStatus` | Daily at 9:00 AM | `vault status` |

---

## Instructions

### Step 1: Detect OS and Vault Path

1. **Detect the operating system:**
   - Check for `C:\` in the current path → Windows
   - Otherwise → Mac/Linux

2. **Get the absolute vault path:**
   - The vault path is the `AI_Employee_Vault` folder inside the current working directory
   - Example: `C:\Users\USER\Documents\GitHub\Personal-AI-Employee-Silver-Tier\AI_Employee_Vault`

3. **Get the Claude executable path:**
   - Run `where claude` (Windows) or `which claude` (Mac/Linux) to get the full path
   - Store this for use in task commands

### Step 2: Show the User What Will Be Created

**Before running any scheduling commands**, display the full list of tasks that will be created and ask for confirmation:

```
The following scheduled tasks will be created:

Windows Task Scheduler:
1. AIEmployee_ProcessInbox    — every 30 min — claude -p "process the inbox"
2. AIEmployee_ReviewApprovals — every 15 min — claude -p "review approvals"
3. AIEmployee_UpdateDashboard — every hour   — claude -p "update the dashboard"
4. AIEmployee_CEOBriefing     — Mon 7:00 AM  — claude -p "generate the weekly CEO briefing"
5. AIEmployee_VaultStatus     — daily 9 AM   — claude -p "vault status"

Working directory for all tasks: <vault_path>

Proceed? (Move a file to Approved/ or confirm to continue)
```

Create `AI_Employee_Vault/Pending_Approval/SETUP_SCHEDULE_<timestamp>.md` with this confirmation request.

### Step 3: Create Scheduled Tasks (after approval)

#### Windows — Task Scheduler (`schtasks`)

Run each of the following commands:

```batch
REM Process Inbox — every 30 minutes
schtasks /create /tn "AIEmployee_ProcessInbox" ^
  /tr "\"<claude_path>\" -p \"process the inbox\" --cwd \"<vault_path>\"" ^
  /sc minute /mo 30 /ru SYSTEM /f

REM Review Approvals — every 15 minutes
schtasks /create /tn "AIEmployee_ReviewApprovals" ^
  /tr "\"<claude_path>\" -p \"review approvals\" --cwd \"<vault_path>\"" ^
  /sc minute /mo 15 /ru SYSTEM /f

REM Update Dashboard — every hour
schtasks /create /tn "AIEmployee_UpdateDashboard" ^
  /tr "\"<claude_path>\" -p \"update the dashboard\" --cwd \"<vault_path>\"" ^
  /sc hourly /f

REM CEO Briefing — every Monday at 7:00 AM
schtasks /create /tn "AIEmployee_CEOBriefing" ^
  /tr "\"<claude_path>\" -p \"generate the weekly CEO briefing\" --cwd \"<vault_path>\"" ^
  /sc weekly /d MON /st 07:00 /f

REM Vault Status — daily at 9:00 AM
schtasks /create /tn "AIEmployee_VaultStatus" ^
  /tr "\"<claude_path>\" -p \"vault status\" --cwd \"<vault_path>\"" ^
  /sc daily /st 09:00 /f
```

#### Mac/Linux — cron

Add to crontab via `crontab -e`:

```cron
# AI Employee Silver Tier Schedule
# Process Inbox every 30 minutes
*/30 * * * * <claude_path> -p "process the inbox" --cwd "<vault_path>" >> "<vault_path>/../logs/cron.log" 2>&1

# Review Approvals every 15 minutes
*/15 * * * * <claude_path> -p "review approvals" --cwd "<vault_path>" >> "<vault_path>/../logs/cron.log" 2>&1

# Update Dashboard every hour
0 * * * * <claude_path> -p "update the dashboard" --cwd "<vault_path>" >> "<vault_path>/../logs/cron.log" 2>&1

# CEO Briefing every Monday at 7:00 AM
0 7 * * 1 <claude_path> -p "generate the weekly CEO briefing" --cwd "<vault_path>" >> "<vault_path>/../logs/cron.log" 2>&1

# Vault Status daily at 9:00 AM
0 9 * * * <claude_path> -p "vault status" --cwd "<vault_path>" >> "<vault_path>/../logs/cron.log" 2>&1
```

### Step 4: Verify Tasks Were Created

**Windows:** Run `schtasks /query /tn "AIEmployee_*"` and confirm all 5 tasks appear with status "Ready".

**Mac/Linux:** Run `crontab -l` and confirm all 5 entries appear.

### Step 5: Record the Schedule

5. **Append** the schedule to `AI_Employee_Vault/Company_Handbook.md`:
   ```markdown

   ## Scheduled Tasks (Silver Tier — configured <YYYY-MM-DD>)

   | Task | Schedule | Status |
   |------|----------|--------|
   | Process Inbox | Every 30 minutes | Active |
   | Review Approvals | Every 15 minutes | Active |
   | Update Dashboard | Every hour | Active |
   | CEO Briefing | Mondays 7:00 AM | Active |
   | Vault Status | Daily 9:00 AM | Active |

   To pause: `schtasks /change /tn "AIEmployee_<name>" /disable` (Windows)
   To remove: `schtasks /delete /tn "AIEmployee_<name>" /f` (Windows)
   ```

6. **Log** the setup:
   ```json
   {"timestamp": "<ISO>", "action_type": "schedule_configured", "actor": "claude_code", "os": "<windows|mac|linux>", "tasks_created": 5, "result": "success"}
   ```

7. **Report** to user:
   ```
   Schedule configured successfully:
   ✓ AIEmployee_ProcessInbox    — every 30 min
   ✓ AIEmployee_ReviewApprovals — every 15 min
   ✓ AIEmployee_UpdateDashboard — every hour
   ✓ AIEmployee_CEOBriefing     — Mondays 7:00 AM
   ✓ AIEmployee_VaultStatus     — daily 9:00 AM

   Your AI Employee will now run autonomously on schedule.
   ```

---

## Rules

- **Always require approval** before creating scheduled tasks — show the plan first, then create
- **Use `/f` flag** on schtasks to overwrite existing tasks (idempotent — safe to re-run)
- **Minimum interval: 15 minutes** — do not schedule tasks more frequently to control API costs
- **No more than 10 minutes of Claude execution** should overlap — tasks are staggered by design
- **If scheduling fails**, write manual setup instructions to `AI_Employee_Vault/Needs_Action/SCHEDULE_SETUP_MANUAL_<timestamp>.md` with the exact commands for the user to run
- **Never use `/ru SYSTEM`** if vault path requires user-level permissions — use `/ru <username>` instead
