# Personal AI Employee - Bronze Tier

A local-first, agent-driven AI Employee that monitors your file system and processes tasks autonomously using Claude Code and an Obsidian-compatible vault.

## Architecture

```
External Files ──> [File System Watcher] ──> /Inbox
                                                │
                                                ▼
                                          /Needs_Action
                                                │
                                                ▼
                                      [Claude Code Skills]
                                         │           │
                                         ▼           ▼
                                      /Plans      /Done
                                         │
                                         ▼
                                    Dashboard.md
```

**Components:**
- **Obsidian Vault** (`AI_Employee_Vault/`) - Knowledge base and dashboard
- **File System Watcher** (`watchers/`) - Monitors Inbox for new files
- **Claude Code Agent Skills** (`.claude/skills/`) - AI-powered processing

## Prerequisites

| Component | Requirement |
|-----------|-------------|
| [Claude Code](https://claude.com/product/claude-code) | Active subscription |
| [Obsidian](https://obsidian.md/download) | v1.10.6+ (free) |
| [Python](https://www.python.org/downloads/) | 3.13+ |
| [uv](https://docs.astral.sh/uv/) | Latest |

## Setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd Personal-AI-Employee-Bronze-Tier

# Install watcher dependencies
cd watchers
uv sync
cd ..
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your values (Bronze tier only needs DRY_RUN)
```

### 3. Open vault in Obsidian

Open Obsidian and select `AI_Employee_Vault/` as your vault folder.

## Usage

### Start the File System Watcher

```bash
cd watchers
uv run python filesystem_watcher.py
```

The watcher monitors `AI_Employee_Vault/Inbox/` and creates action items in `Needs_Action/` when files are dropped in.

### Use Claude Code Skills

From the project root, run Claude Code and use these skills:

| Skill | Command | Description |
|-------|---------|-------------|
| Process Inbox | `/process-inbox` | Process all pending items in Needs_Action |
| Vault Status | `/vault-status` | Get current vault status report |
| Update Dashboard | `/update-dashboard` | Refresh Dashboard.md with current data |

### Workflow

1. **Drop a file** into `AI_Employee_Vault/Inbox/`
2. The **watcher** detects it and creates a metadata file in `Needs_Action/`
3. Run `/process-inbox` in Claude Code to **analyze and process** items
4. Claude creates **plans**, updates the **dashboard**, and moves items to **Done**
5. Run `/vault-status` anytime to check the current state

## Vault Structure

```
AI_Employee_Vault/
├── Dashboard.md           # Real-time status dashboard
├── Company_Handbook.md    # AI rules of engagement
├── Business_Goals.md      # Quarterly objectives and metrics
├── Inbox/                 # Drop zone for incoming files
├── Needs_Action/          # Items awaiting AI processing
├── Done/                  # Completed items
├── Plans/                 # AI-generated plans
├── Pending_Approval/      # Items needing human approval
├── Approved/              # Human-approved actions
├── Rejected/              # Human-rejected actions
├── Logs/                  # Audit logs (JSON-lines)
└── Briefings/             # Generated reports
```

## Security

- Credentials are stored in `.env` (never committed to git)
- All actions are logged in `AI_Employee_Vault/Logs/`
- Sensitive actions require human approval (see `Company_Handbook.md`)
- `DRY_RUN=true` by default prevents real external actions

## Tier Declaration

**Bronze Tier** - Foundation (Minimum Viable Deliverable)

- [x] Obsidian vault with Dashboard.md and Company_Handbook.md
- [x] One working Watcher script (File System monitoring)
- [x] Claude Code reading from and writing to the vault
- [x] Basic folder structure: /Inbox, /Needs_Action, /Done
- [x] AI functionality implemented as Agent Skills

---
*Built for the Personal AI Employee Hackathon 0*
