# Device-level rules: paste-ready text

These standing rules apply to **every** project on the owner's machines, so
they belong in each AI tool's *global* instructions as well as in this repo's
[`STANDING_RULES.md`](STANDING_RULES.md) (rules 3, 12 and 13). A cloud session
cannot reach a computer's home folder, so the owner pastes this once per tool.

Last revised: 2026-12-14

## Where to paste it

| Tool | File (create it if missing) |
| ---- | --------------------------- |
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| Gemini CLI | `~/.gemini/GEMINI.md` |
| Ollama, Kimi, Grok and any other | wherever that tool reads global or system instructions; check its docs |

## The text

```markdown
## Standing rules (all projects, all AI tools)

### Model tier and effort for each phase
- Gather information (read code, search, fetch logs and docs) with a fast or
  mid-size model (Claude: Sonnet or Haiku) at Medium effort.
- Plan and analyse (deep analysis, design, weighing findings) with your
  strongest reasoning model (Claude: Opus) at High effort.
- Implement (write and edit code, run commands, update docs) with a fast or
  mid-size model (Claude: Sonnet or Haiku) at Medium effort.
- Other tools follow by tier, not by model name. If a tool cannot choose a
  model or effort per phase, use the best available and keep the phase order.
- Small tasks may bundle the phases, but still plan before building.

### Fallback between AI tools
- If one AI service or its agents becomes unavailable or runs out of credits,
  hand the work to another suitable one, provided no context or progress is
  lost. Switch back to the main service as soon and as often as possible, then
  do a full review of what the fallback did. Keep the handoff document current.

### Dependency and security updates: one PR per target branch
- When GitHub Security, Dependabot or a similar tool monitors, updates or
  secures dependencies, put all updates aimed at the same branch into a single
  pull request. Never leave several update PRs open against one branch: they
  race each other when merged.
- Group version updates (patterns "*", open-pull-requests-limit 1 per
  branch), group security updates, and forward security fixes through one
  rolling PR per branch. If a tool cannot group, batch by hand into one PR per
  branch, or merge them strictly one at a time.
- One PR per target branch, not one in total: different branches get their own.
```

## Not yet installed

Nothing above is installed on any machine yet. It needs the owner to paste it
(handoff task 6).
