#!/usr/bin/env bash
# Tests for the Sight guard hooks. Run from anywhere: bash .claude/hooks/test_hooks.sh
# Each case: expected exit code (0 = allowed, 2 = blocked), hook, command.
set -u
D="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
git init -q "$T/r" && git -C "$T/r" -c user.email=t@t -c user.name=t commit -q --allow-empty -m init
git -C "$T/r" branch -M main
git -C "$T/r" switch -q -c lucas/test
pass=0; fail=0
run() { # want hook cwd command
  local want="$1" hook="$2" cwd="$3" cmd="$4" out rc
  out=$(jq -n --arg c "$cmd" --arg d "$cwd" '{tool_name:"Bash",cwd:$d,tool_input:{command:$c}}' | python3 "$D/$hook" 2>&1 >/dev/null); rc=$?
  if [ "$rc" = "$want" ]; then pass=$((pass+1)); printf 'ok   [%s] %s\n' "$want" "$cmd"
  else fail=$((fail+1)); printf 'FAIL [want %s got %s] %s\n     %s\n' "$want" "$rc" "$cmd" "$out"; fi
}
R="$T/r"
echo "# guard_bash.py: must BLOCK"
run 2 guard_bash.py $R "git push origin main"
run 2 guard_bash.py $R "git push origin master"
run 2 guard_bash.py $R "git push -u origin HEAD:main"
run 2 guard_bash.py $R "git push origin lucas/test:refs/heads/main"
run 2 guard_bash.py $R "git push --force origin lucas/test"
run 2 guard_bash.py $R "git push -f"
run 2 guard_bash.py $R "git push --force-with-lease origin lucas/test"
run 2 guard_bash.py $R "git push origin +lucas/test"
run 2 guard_bash.py $R "cd x && git push origin main"
run 2 guard_bash.py $R "git -C /tmp/x push origin main"
run 2 guard_bash.py $R "git push --all"
run 2 guard_bash.py $R "gh pr merge 12 --squash"
run 2 guard_bash.py $R "echo hi; gh pr merge --auto"
run 2 guard_bash.py $R "gh api -X PUT repos/Sight-solar/x/pulls/3/merge"
run 2 guard_bash.py $R "cat .env"
run 2 guard_bash.py $R "grep KEY sight_connector/.dev.vars"
run 2 guard_bash.py $R "head -5 ~/keys/server.pem"
run 2 guard_bash.py $R "rm \"$HOME/Library/CloudStorage/OneDrive-GRUPOGERA/Gerar/x.xlsx\""
run 2 guard_bash.py $R "cp file.txt $HOME/Library/CloudStorage/OneDrive-GRUPOGERA/"
run 2 guard_bash.py $R "echo x > $HOME/Library/CloudStorage/OneDrive-GRUPOGERA/a.txt"
git -C "$R" switch -q main
run 2 guard_bash.py $R "git push"
run 2 guard_bash.py $R "git push origin HEAD"
git -C "$R" switch -q lucas/test
echo "# guard_bash.py: must ALLOW"
run 0 guard_bash.py $R "git push -u origin lucas/agent-guards"
run 0 guard_bash.py $R "git push origin HEAD"
run 0 guard_bash.py $R "git push"
run 0 guard_bash.py $R "git status && git log --oneline -3"
run 0 guard_bash.py $R "git commit -m 'merge main into branch; never push to main'"
run 0 guard_bash.py $R "gh pr create --title x --body 'do not gh pr merge'"
run 0 guard_bash.py $R "gh pr view 3"
run 0 guard_bash.py $R "cat .env.example"
run 0 guard_bash.py $R "cat README.md"
run 0 guard_bash.py $R "ls $HOME/Library/CloudStorage/OneDrive-GRUPOGERA/"
run 0 guard_bash.py $R "cat $HOME/Library/CloudStorage/OneDrive-GRUPOGERA/a.txt"
run 0 guard_bash.py $R "git fetch origin main"
echo "# secret_scan.py"
printf 'hello\n' > "$R/ok.txt"; git -C "$R" add ok.txt
run 0 secret_scan.py $R "git commit -m 'normal change'"
run 0 secret_scan.py $R "git status"
K1="AKIA""IOSFODNN7EXAMPLE"
printf 'aws = "%s"\n' "$K1" > "$R/a.py"; git -C "$R" add a.py
run 2 secret_scan.py $R "git commit -m 'add aws'"
run 2 secret_scan.py $R "git -C $R commit -m x"
git -C "$R" reset -q a.py; rm "$R/a.py"
K2="sk-ant-api03-""abcdefghijklmnopqrstuvwx"
printf 'key=%s\n' "$K2" > "$R/b.txt"; git -C "$R" add b.txt
run 2 secret_scan.py $R "git commit -m 'anthropic key'"
git -C "$R" reset -q b.txt; rm "$R/b.txt"
printf 'API_KEY=abc\n' > "$R/.env"; git -C "$R" add -f .env
run 2 secret_scan.py $R "git commit -m 'env file'"
git -C "$R" reset -q .env; rm "$R/.env"
printf 'token = "%s"  # secret-scan:allow\n' "abcdefghijklmnopqrstuvwxyz123456" > "$R/c.py"; git -C "$R" add c.py
run 0 secret_scan.py $R "git commit -m 'deliberate'"
git -C "$R" reset -q c.py; rm "$R/c.py"
printf 'password = "%s"\n' "abcdefghijklmnopqrstuvwxyz123456" > "$R/d.py"; git -C "$R" add d.py
run 2 secret_scan.py $R "git commit -m 'pw'"
git -C "$R" reset -q d.py
echo; echo "passed=$pass failed=$fail"; [ "$fail" = 0 ]
