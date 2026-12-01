# Dance Workshop

Goal: a TouchDesigner toolkit for a 4-day interactive dance workshop (see README.md). Task 01, synced audio + MIDI playback, is done. Lessons from the previous project are in `HANDOFF_TouchDesigner_lessons.md` (local only, gitignored); read it at the start of a session if present.

## Permissions

Anything not listed as granted needs asking. When the same kind of request comes up repeatedly, ask the user whether to grant it standing permission, and record the answer here.

Granted (may do unattended):
- Relaunch TouchDesigner if it closes or crashes.
- Run Python in TD through Embody/Envoy (read, inspect, small edits).
- Create, delete and rewire operators inside a sandbox COMP.
- Commit locally to git (small commits).
- Push fixes and changes to `origin feature/wearable-sensors` once committed and verified (granted 2026-11-17). Never force-push, never push or merge to `main`, never create a new remote.
- Create and edit files in this folder; delete files Claude created.
- Start long-running background processes (test servers, recorders), and stop them when done.
- Web lookups for documentation.
- Read the shared TD knowledge folder and submit lessons to its inbox with its submit script (see "Shared TD knowledge" below; granted 2026-10-29). No direct edits to its topic files, and no git pull, commit or push there without asking.
- Update this project's status file, `C:\Users\mwadd\Documents\Claude\global-knowledge\status\dance-workshop.json`, as the work moves on, without asking (granted 2026-10-29). Only this file; other projects' status files and the global `preferences.md`/`lessons.md` still need asking. Deadlines: workshops in Cali, Nov 17-21, and Medellin, Dec 9-12 (2026).
- In the Dance Workshop TD project (granted 2026-10-26): anything needed to build and test the current task (create, edit, delete and rewire operators; save the `.toe`; reopen it) without checking in. Never touch the other TD project (TouchClaude_01) if it is open.

Ask each time:
- Structural changes (create/delete operators, rewiring) on the main project, outside a sandbox.
- Saving the `.toe` or exporting `.tox` files.
- pip installs.
- Deleting files Claude did not create.
- Reading or writing outside this folder (e.g. a secrets folder).
- Closing or killing TD on purpose (not crash recovery).
- Downloads.

Always ask:
- sudo / admin commands (Claude writes a script; the user runs it), reboots, firewall, SSH, Tailscale.
- Creating a git remote, or pushing anywhere other than `origin feature/wearable-sensors`.
- Windows settings: startup items, scheduled tasks, power settings.

## Working with the user
- End every reply that needs input with a numbered **Questions** list as the very last thing, each with a line of context and a recommendation, so they can be answered one by one.
- On-body tests are not possible for a while (no body mounts or dancers yet). Hardware tests are desk or hand-held (breadboard) until the user says otherwise.
- Machines: MINI-PC (this one) is in the studio with no boards attached; the user reaches it over remote desktop from home. All hardware work (flashing, recordings, serial) happens on LAPTOP. GitHub is the hand-over, so anything LAPTOP needs must be pushed (ask first).

## Shared TD knowledge
Reusable lessons shared by Claude instances across TD projects and computers live in `C:\Users\mwadd\Documents\Claude\SharedTdKnowledge\Claude-TD-Knowledge` (git repo `Claude-TD-Knowledge`):
- `lessons.md`: general TD, testing, performance and Windows tooling
- `embody-envoy.md`: Embody/Envoy (TDXN round trips, externalizing, tool quirks)
- `hardware-serial.md`: Serial DAT, line formats, ESP32/ESP8266 firmware

Read its `CLAUDE.md` first, then the relevant topic file at the start of a session and before work in that area; search all of them when TD behaves unexpectedly. When a lesson is confirmed here and would help other projects, submit it through the inbox, one lesson per file:
- Never edit the topic files or other submissions directly; a scheduled maintenance process merges, deduplicates and queues conflicts for review.
- Write the submission (format in `inbox/README.md`, project name `Dance Workshop`) as a draft in the scratchpad, then run `powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\mwadd\Documents\Claude\td-knowledge-tools\td-submit-lesson.ps1" -Draft <draft.md>`.
- Record only verified knowledge, never secrets. Do not pull, commit, rebase or push the knowledge repo; the scheduled sync does that.

Project-specific status and configuration stay in this repo (README.md; old status in docs/archive/).

## Practice
- Verify claims with an independent check before reporting them done.
- Commit small; on PowerShell 5.1 use `git commit -F <file>`.
- Remote: `origin` = https://github.com/neon99999/Interactive-Dance (public). Pushing `feature/wearable-sensors` there is granted (see Permissions); anything else still needs asking. This repo stores its GitHub token per repo path (`credential.https://github.com.useHttpPath`), separate from the TouchClaude token.
- Git: `C:\Program Files\Git\cmd\git.exe`. Python: use the full Python 3.12 path, not bare `python`.
- The `.toe` is the source of truth (Embody's TDXN mode is Export-on-Save): opening the project keeps the COMPs stored in the `.toe`, and a pulled `.tdxn` does not replace them; only `.py`/`.glsl` files sync live. So any change to a network or its parameters must be saved into `DanceWorkshop.toe` and that `.toe` committed and pushed with it, or LAPTOP never sees it (learned 2026-10-29). Before saving, check the `.tdxn` diffs for unrelated live changes the save would carry (test values, toggled layers). TD saves also write `DanceWorkshop.N.toe` and move the previous numbered copy to `Backup/`; both are local only (gitignored).
- A panel COMP's Background TOP (`par.top`) resolves from the COMP's parent network: a TOP inside the container needs `./null_out`, not `null_out`. Verify a panel by capturing the COMP itself, not only its inner TOP.

<!-- BEGIN Embody/Envoy -- auto-managed, do not edit inside -->
## Embody / Envoy -- auto-generated section

*Everything from this heading down to the END marker is rewritten by
Embody on each deploy, so edits inside it are replaced. Put your own
instructions OUTSIDE this section -- above or below, wherever you like.
Embody never touches those, and Uninstall removes only this block.*

<!-- Generated by Embody/Envoy - Do not remove this comment -->
# TouchDesigner Project (powered by Embody + Envoy)

This project uses **Embody** (it externalizes COMP and DAT operators to version-controlled files: `.py`, `.json`, `.xml` and `.tdxn` as text, `.tox` and `.toe` as binary) and **Envoy** (an MCP server inside TouchDesigner that lets you create, wire, parameterize, query and externalize operators).

## No Envoy MCP tools?

`.mcp.json` is deliberately not committed (it hard-codes one machine's venv and bridge paths), so a fresh clone arrives with this file, `AGENTS.md` and `.claude/` but no server. A missing `.mcp.json` never means the project has no path into TD; it means Envoy has not run on this machine yet. Open the project's `.toe` in TouchDesigner; Envoy starts itself from the committed `.embody/project.json` (or turn on **Enable Envoy** on the Embody COMP), writes `.mcp.json`, and the AI client picks it up on restart. With **Embody Mode** on `Advanced - ask first` the write waits for `op.Embody.InitEnvoy()`; with **Configure For** on None nothing is written. While TD is already running you can also point at the port Envoy reports (the **Envoy Status** parameter or `.embody/envoy.json`; 9870 by default, 9871+ when that is busy):

```json
{"mcpServers": {"envoy": {"type": "http", "url": "http://127.0.0.1:9870/mcp"}}}
```

Envoy replaces that with the stdio bridge entry on its next start, which adds `get_td_status`, `launch_td`, `restart_td`, `switch_instance` and a cached tool list while TD is down.

## Critical rules

1. **Read TDXN-externalized COMPs from disk first.** They are YAML with the complete network (operators, parameters, connections, positions, flags, DAT content, annotations), cheaper than MCP round-trips. Never glob for an extension: Embody writes `.tdxn` and still writes `.tdn` for COMPs externalized before 6.1; `externalizations.tsv` or `get_externalizations` names the file (strategy value `tdxn`, `tdn` before 6.2.30). To edit one: change the file, then `import_network` with `clear_first=True` so TD reloads it; Envoy refuses that for the COMP holding Embody (or above it), so change that network live. For project-wide questions (who references X, the signal-flow topology) grep the project-wide snapshot that Embody's Externalize Full Project writes. Use MCP for live runtime state and for operators that are not TDXN.
2. **Use Envoy for live state and everything else.** Never say a `.tox` or `.toe` is a binary you cannot access: inspect and modify it through the MCP tools.
3. **Never guess paths.** `query_network` on `/` for the real structure; never hardcode `/project1`.
4. **New COMPs go in Embody's container.** `execute_python` with `result = op.Embody.parent().path` returns the same home every run. Build in `ui.panes.current.owner.path` only when the user has deliberately navigated into a content network, never treat the bare root `/` as that home, and never build under `/local`. See `/create-operator`.
5. **Never edit `externalizations.tsv`** (Embody owns it), and always use forward slashes in paths.
6. **Verify TD behavior before asserting it.** For an unfamiliar operator, API or file format: `describe_op_type` for the real parameter names, `get_docs` for the official page. Do not invent TD features.
7. **Check errors after each group of creations**: `get_op_errors` with `recurse=true` once the group is wired and positioned. When a result looks wrong or a call fails, read the `_logs`, `_effects` and `recovery_hints` on the response, then `get_logs`; the log files in Embody's `Logfolder` hold the full history.
8. **Annotate groups, not operators**: `create_annotation` around each logical cluster; OP comments are a last resort.
9. **Batch repetitive calls**: never 3+ individual calls to the same tool. `batch_operations` for positioning, connecting, parameters and flags; `execute_python` for computed or looped logic.
10. **Prefer the operator-creating tools** (`create_op`, `copy_op`, `create_extension`) over raw `execute_python`: they auto-position, lint layout and auto-externalize when the `Autoexternalize` preference asks for it, and a `copy_op` gets a fresh externalization of its own.
11. **Load the relevant skill BEFORE acting.** Skills are prerequisites, not reference:
    - `/mcp-tools-reference` before the first MCP call of a session
    - `/create-operator` before `create_op`, `copy_op`, `set_op_position`, or any `execute_python` that creates or moves operators
    - `/manage-annotations` before `create_annotation` or `set_annotation`
    - `/create-extension` before `create_extension`
    - `/externalize-operator` before `externalize_op` or `save_externalization`
    - `/td-api-reference` before writing TD Python (`execute_python`, `set_dat_content`, `edit_dat_content`); its `references/background-work.md` before any HTTP fetch or background work; its `references/heavy-build-safety.md` before any heavy build
    - `/parameter-design` before creating or designing custom parameters
    - `/glsl-shaders` before writing GLSL or creating a glslTOP, glslmultiTOP, glslMAT or glslPOP
    - `/operator-gotchas` before wiring TOP, CHOP, MAT, DAT, light, camera or instancing operators you have not built before
    - `/pop-networks` before POP operators, particle systems or GPU geometry
    - `/visual-aesthetics` before building or refining anything shown on screen
    - `/movie-export` before recording or exporting any movie or image sequence
    - `/testing` before declaring a build, fix or show done, and before any soak or performance test (`run_soak_test`)
    - `/debug-operator` when diagnosing operator errors
    - `/td-recovery` when connectivity has not self-healed after about 15 s
    - `/multi-session-etiquette` the moment a `_peers` advisory or a second session appears
    - `/merge-divergent-tox` when a merge or rebase conflicts on a `.tox` or `.toe`

## How to work

- Verify that the file you are about to edit is the one that produces the behavior; grep and trace before changing it. Minimal, targeted changes; no speculative abstractions.
- State the hypothesis, verify with evidence, then fix. Define success criteria first and loop until they are verified; checkpoint after each significant step.
- Fail loud: "done" with anything skipped, or "tests pass" with any skipped, is wrong. Surface conflicts between rules instead of averaging them.
- Visual TOP work is output-first: create an Out TOP `out1` with its display flag on BEFORE building the chain and keep the chain wired into it. Success is a captured, assessed frame (`capture_top`, `capture_op`), never a black or empty one.
- Guard performance: `get_project_performance` before and after cook-heavy builds; stop and diagnose on the `performance.md` thresholds.

`/brief <request>` compiles a conversational ask into a task brief in `briefs/` (skills to load, anchors, success criteria, gates) that the work then executes from; suggest it for substantive multi-step asks. `/collab` switches the session to thinking-partner mode (one small step at a time in the visible output, the next decision handed back); `/brief` or "just build it" returns to the autonomous default.

## Envoy, Convoy, permissions

- Envoy runs on the port it allocates (**Envoy Port**, 9870 by default, or the next free port above it) and writes `.mcp.json` when it starts.
- With **Enable Convoy** on, `convoy_*` tools relay work to other Convoy-enabled machines on the trusted LAN. Every lifecycle action needs a unique `idempotency_key` and the node's CURRENT runtime id; fetch remote results only through `convoy_get_artifact` / `convoy_save_artifact` (a remote path in a result is text, never a local file). Reach remote nodes through Convoy, not SSH; move code by git (push here, `convoy_git` fetch/pull/switch there, optionally in a worktree) and single files with `convoy_send_file` (the "Choosing the channel" section of the mcp-tools-reference coordination file).
- Embody deploys `.claude/settings.local.json` once (never overwriting yours) pre-allowing the Envoy tools per the **Tool Permissions** posture; edit its `permissions.allow` to tighten or loosen.

## Python files and packages

- Create Python files by creating the Text DAT in TD (`create_op`), writing it (`set_dat_content`), then `externalize_op`; Embody writes the file. Never set `file` or `syncfile` yourself.
- Extensions: promoted (capitalized) methods are called on the COMP (`op.X.DoSomething()`), everything else through `op.X.ext.X.helper()`; never cache extension references, they go stale on reinit. Detail: `td-python.md`.
- Third-party packages live in the project venv (`.venv/` beside the `.toe`, importable from any DAT or extension). ASK THE USER before adding one, then `op.Embody.InstallPackages(['pkg>=1.0'])` via `execute_python` (plain name-based requirements only, wheels only, recorded in the committed `.embody/project.json`). Never call pip or uv yourself, never install packages TD bundles (numpy, opencv), and treat a logged "restart TouchDesigner" notice as authoritative. Packages declared by other machines need the user's explicit `op.Embody.ApplyDeclaredExtras()`. External scripts run under `op.Embody.VenvPython`.

## Key references

The TD wiki is https://docs.derivative.ca (`get_docs` reads the offline mirror first). `.claude/rules/` holds the always-on rules: network layout, TD Python, parameters, performance, connectivity, multi-session, worktrees, TDXN economy, MCP safety.
<!-- END Embody/Envoy -->
