#!/usr/bin/env python3
"""PreToolUse hook (Bash): before `git commit`, scan what will be committed for obvious secrets.

Blocks (exit code 2) when an added line matches a key pattern, or a secrets file is staged.
Add `secret-scan:allow` in a line's comment to let a deliberate false positive through.
Light on purpose: a safety net, not a scanner. Stdlib only.
"""
import json, os, re, shlex, subprocess, sys

PATTERNS = [
    ("AWS access key id", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("private key block", r"-----BEGIN ((RSA|EC|DSA|OPENSSH|PGP|ENCRYPTED) )?PRIVATE KEY"),
    ("Anthropic key", r"\bsk-ant-[A-Za-z0-9_\-]{20,}"),
    ("OpenAI-style key", r"\bsk-[A-Za-z0-9]{32,}\b"),
    ("GitHub token", r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("Google API key", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("Stripe live key", r"\b[sr]k_live_[0-9A-Za-z]{16,}"),
    ("JWT (service key?)", r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    ("hard-coded secret assignment",
     r"(?i)\b(api[_-]?key|secret|token|passwd|password|client[_-]?secret)\b[\"']?\s*[:=]\s*[\"'][A-Za-z0-9/+_\-=.]{20,}[\"']"),
]
SECRET_FILE = re.compile(r"(^|/)(\.env(\.[^/]*)?|\.dev\.vars|[^/]*credentials[^/]*|[^/]*\.pem|[^/]*\.p12|"
                         r"[^/]*\.pfx|id_rsa[^/]*|id_ed25519[^/]*)$", re.I)
SECRET_OK = re.compile(r"\.(example|sample|template|dist)$", re.I)


def git(cwd, *a):
    return subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True, timeout=30).stdout


def is_commit(cmd):
    for seg in re.split(r"&&|\|\||;|\n|\|", cmd):
        try:
            t = shlex.split(seg)
        except ValueError:
            t = seg.split()
        while t and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t[0]):
            t = t[1:]
        if not t or os.path.basename(t[0]) != "git":
            continue
        i, cwd = 1, None
        while i < len(t):
            if t[i] == "-C" and i + 1 < len(t):
                cwd = t[i + 1]; i += 2
            elif t[i] in ("-c",) and i + 1 < len(t):
                i += 2
            elif t[i].startswith("-"):
                i += 1
            else:
                break
        if i < len(t) and t[i] == "commit":
            rest = t[i + 1:]
            all_flag = any(a == "--all" or re.match(r"^-[a-zA-Z]*a[a-zA-Z]*$", a) for a in rest if not a.startswith("--") or a == "--all")
            return True, cwd, all_flag
    return False, None, False


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    cmd = (data.get("tool_input") or {}).get("command", "")
    ok, c2, all_flag = is_commit(cmd)
    if not ok:
        sys.exit(0)
    cwd = c2 or data.get("cwd") or os.getcwd()
    names = git(cwd, "diff", "--cached", "--name-only").splitlines()
    diff = git(cwd, "diff", "--cached", "-U0", "--no-color")
    if all_flag:
        names += git(cwd, "diff", "--name-only").splitlines()
        diff += git(cwd, "diff", "-U0", "--no-color")
    problems = []
    for n in names:
        if SECRET_FILE.search(n) and not SECRET_OK.search(n):
            problems.append("secrets file staged: %s" % n)
    cur = ""
    for line in diff.splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("+") and "secret-scan:allow" not in line:
            for label, pat in PATTERNS:
                if re.search(pat, line):
                    problems.append("%s in %s: %s" % (label, cur, line[1:41].strip() + "..."))
                    break
    if problems:
        sys.stderr.write("BLOCKED by Sight guard: this commit looks like it contains secrets (org rule: secrets live only in "
                         "Proton Pass / environment variables, never in code, docs or commits):\n  - "
                         + "\n  - ".join(problems[:10])
                         + "\nUnstage/remove them (use an env var or wrangler secret instead) and commit again. "
                           "If it is a deliberate false positive, add `secret-scan:allow` on that line.\n")
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
