# .claude/ guards (Sight org rules, enforced)

Written rules in CLAUDE.md can be ignored; these can't. Same files in every Sight repo.

- `settings.json`
  - `hooks.PreToolUse` on Bash runs `guard_bash.py` and `secret_scan.py`.
  - `permissions.ask`: `gh pr merge` and the merge API call make the app ask the person for a yes each time (merging stays a person's call, without leaving the app).
  - `permissions.deny` blocks reading secrets files (`.env*`, `.dev.vars`, `*credentials*`, keys) and any write to the Gerar / Grupo Gera OneDrive folder or via the Microsoft 365 connector's SharePoint write tools (D-140: client systems are read-only).
- `hooks/guard_bash.py`: blocks `git push` to main/master, force-pushes, shell reads of secrets files, shell writes into client OneDrive folders.
- `hooks/secret_scan.py`: before `git commit`, blocks added lines that look like keys/tokens and staged secrets files. Deliberate false positive: put `secret-scan:allow` on the line.
- `hooks/test_hooks.sh`: `bash .claude/hooks/test_hooks.sh` (needs `jq`, `python3`). Run it after changing a hook.

A hook exiting 2 shows its message to Claude, which should then fix the command (use a branch, open a PR, move the value to an env var). 
