#!/usr/bin/env python3
"""PreToolUse hook (Bash): block commands that break Sight's org rules.

Blocks (exit code 2, message on stderr so Claude can fix itself):
  1. git push to main/master (explicit, or a bare push while on main/master)
  2. force pushes (--force, -f, --force-with-lease, --mirror, +refspec)
  3. gh pr merge (merging needs a person's yes) and the merge API endpoint
  4. reading secret files from the shell (.env*, .dev.vars, *credentials*, keys)
  5. writing into Gerar / Grupo Gera OneDrive folders (D-140: client systems are read-only)
Anything else passes (exit 0). Stdlib only.
"""
import json, os, re, shlex, subprocess, sys

PROTECTED = {"main", "master"}
READERS = {"cat", "less", "more", "head", "tail", "bat", "grep", "rg", "egrep", "sed",
           "awk", "source", ".", "strings", "xxd", "od", "cut", "sort", "tee", "nl", "base64"}
WRITERS = {"rm", "mv", "cp", "touch", "mkdir", "rmdir", "tee", "rsync", "ln", "chmod", "dd",
           "truncate", "install", "unlink", "ditto", "scp", "curl", "wget"}
SECRET_FILE = re.compile(
    r"(^|/)(\.env(\.[^/]*)?|\.dev\.vars|[^/]*credentials[^/]*|[^/]*\.pem|[^/]*\.p12|[^/]*\.pfx|"
    r"[^/]*\.key|id_rsa[^/]*|id_ed25519[^/]*|id_ecdsa[^/]*)$", re.I)
SECRET_OK = re.compile(r"\.(example|sample|template|dist)$", re.I)
CLIENT_DIR = re.compile(r"CloudStorage/OneDrive|/OneDrive-GRUPOGERA|/OneDrive-Gerar", re.I)


def block(msg):
    sys.stderr.write("BLOCKED by Sight guard: " + msg + "\n")
    sys.exit(2)


def split_segments(cmd):
    """Split a shell command line into simple commands (best effort)."""
    out, cur, q, i = [], "", None, 0
    while i < len(cmd):
        c = cmd[i]
        if q:
            cur += c
            if c == q:
                q = None
        elif c in "'\"":
            q = c
            cur += c
        elif cmd.startswith(("&&", "||"), i):
            out.append(cur); cur = ""; i += 1
        elif c in ";|\n&":
            out.append(cur); cur = ""
        elif c == "(" or c == ")" or c == "{" or c == "}":
            out.append(cur); cur = ""
        else:
            cur += c
        i += 1
    out.append(cur)
    return [s.strip() for s in out if s.strip()]


def tokens(seg):
    try:
        return shlex.split(seg, comments=False)
    except ValueError:
        return seg.split()


def strip_prefix(t):
    """Drop env assignments, sudo/env/command/time wrappers."""
    while t and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t[0]) or t[0] in ("sudo", "env", "command", "time", "nohup", "exec")):
        t = t[1:]
    return t


def current_branch(cwd):
    try:
        return subprocess.run(["git", "-C", cwd, "branch", "--show-current"], capture_output=True,
                              text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def git_args(t):
    """For tokens starting with git, return (subcommand, args, cwd_override)."""
    i, cwd = 1, None
    while i < len(t):
        a = t[i]
        if a == "-C" and i + 1 < len(t):
            cwd = t[i + 1]; i += 2
        elif a in ("-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(t):
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            return a, t[i + 1:], cwd
    return None, [], cwd


def check_push(args, cwd):
    force = [a for a in args if a in ("-f", "--force", "--mirror") or a.startswith("--force-with-lease")
             or a.startswith("--force-if-includes") or (re.match(r"^-[a-zA-Z]*f[a-zA-Z]*$", a))]
    if force:
        block("force-push is not allowed (org rule: never rewrite shared history). Push normally to your own branch.")
    pos = [a for a in args if not a.startswith("-")]
    refspecs = pos[1:] if len(pos) > 1 else []
    if any(r.startswith("+") for r in refspecs):
        block("force-push (+refspec) is not allowed. Push normally to your own branch.")
    for r in refspecs:
        dst = r.split(":")[-1] if ":" in r else r
        dst = dst.replace("refs/heads/", "")
        if dst in PROTECTED or (dst == "HEAD" and current_branch(cwd) in PROTECTED):
            block("never push to %s (org rule). Create a branch (e.g. lucas/<task>), push it, and open a PR with gh." % dst)
    if len(pos) <= 1 and "--all" not in args and "--tags" not in args:
        br = current_branch(cwd)
        if br in PROTECTED:
            block("you are on %s: never push to it (org rule). Run `git switch -c lucas/<task>` first, then push that branch and open a PR." % br)
    if "--all" in args:
        block("`git push --all` would include main/master. Push your branch by name instead.")


def check_segment(seg, cwd, raw_cmd):
    t = strip_prefix(tokens(seg))
    if not t:
        return
    prog = os.path.basename(t[0])
    if prog == "git":
        sub, args, c2 = git_args(t)
        if sub == "push":
            check_push(args, c2 or cwd)
    elif prog == "gh":
        if len(t) >= 3 and t[1] == "pr" and t[2] == "merge":
            block("merging a PR needs a person's yes (Vitor for Sight-product/Kumbu/Mengi, Lucas for the rest). Don't run `gh pr merge`; tell the user the PR is ready.")
        if t[1:2] == ["api"] and re.search(r"pulls/\d+/merge|/merge\b", " ".join(t)) and re.search(r"-X\s*PUT|--method\s*PUT|-XPUT", " ".join(t)):
            block("merging a PR through the API is not allowed. Leave the merge to a person.")
    if prog in READERS:
        for a in t[1:]:
            if not a.startswith("-") and SECRET_FILE.search(a) and not SECRET_OK.search(a):
                block("`%s` looks like a secrets file (org rule: never read secrets; they live in Proton Pass / env vars). Ask the user to set the value themselves." % a)
    if prog in WRITERS or ">" in seg or prog in ("sed", "perl", "python3", "python", "node"):
        if CLIENT_DIR.search(seg) and (prog in WRITERS or ">" in seg or "-i" in t):
            block("client systems (Gerar / Grupo Gera OneDrive) are read-only (D-140). Never write, move or delete there; copy nothing into it. If something changed by mistake, stop and tell Lucas.")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if data.get("tool_name", "Bash") != "Bash":
        sys.exit(0)
    cmd = (data.get("tool_input") or {}).get("command", "")
    cwd = data.get("cwd") or os.getcwd()
    for seg in split_segments(cmd):
        check_segment(seg, cwd, cmd)
    sys.exit(0)


if __name__ == "__main__":
    main()
