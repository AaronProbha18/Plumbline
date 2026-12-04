// Run: node --test ".claude/hooks/*.test.mjs"  (CI runs it in the pre-commit job)
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";

const guard = new URL("./block-dangerous-git.mjs", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");

const decision = (command) => {
  const r = spawnSync("node", [guard], {
    input: JSON.stringify({ tool_input: { command } }),
    encoding: "utf8",
  });
  return r.stdout.includes('"deny"') ? "deny" : r.stdout.includes('"ask"') ? "ask" : "allow";
};

const cases = [
  // hook bypasses are denied
  ["deny", "SKIP=gitleaks git commit -m 'x (#1)'"],
  ["deny", "$env:SKIP='gitleaks'; git commit -m 'x (#1)'"],
  ["deny", "export SKIP=ruff-format && git commit -m x"],
  ["deny", "git commit --no-verify -m x"],
  ["deny", "git commit -n -m x"],
  ["deny", "git commit -an"],
  ["deny", "git commit -nm 'msg'"],
  ["deny", "git -c core.hooksPath=/dev/null commit -m x"],
  ["deny", "git -c core.hooksPath=x status"],
  ["deny", "uvx pre-commit uninstall"],
  ["deny", "cat <<'EOF'\nhi\nEOF\ngit commit --no-verify -m x"], // real bypass after a heredoc
  // destructive git
  ["deny", "git push --force"],
  ["deny", "git push --no-verify"],
  ["deny", "git reset --hard"],
  ["deny", "git clean -fd"],
  ["deny", "git branch -D x"],
  ["ask", "rm -rf /some/dir"],
  // normal commands pass
  ["allow", "git commit -m 'chore: x (#1)'"],
  ["allow", "git commit -am 'fix(api): -n flag docs (#1)'"],
  ["allow", "git commit --amend --no-edit"],
  ["allow", "git clean -n"],
  ["allow", "git log -n 5"],
  ["allow", "git push --force-with-lease"],
  ["allow", "uvx pre-commit run --files a.py"],
  ["allow", "git status"],
  // innocent text inside quotes and heredocs
  ["allow", 'git commit -m "docs: never use git commit --no-verify or SKIP=x (#1)"'],
  ["allow", "gh issue edit 1 --body-file - <<'EOF'\nthe guard denies git commit --no-verify and SKIP=x git commit -n\nEOF"],
  ["allow", "git commit -F - <<EOF\nfix: don't use -n or --no-verify (#1)\nEOF"],
  ["allow", "git commit -m \"$(cat <<'EOF'\nchore: x (#1)\n\nnotes: pre-commit uninstall, SKIP=ruff\nEOF\n)\""],
];

for (const [want, command] of cases) {
  test(`${want}: ${command.split("\n")[0]}`, () => assert.equal(decision(command), want));
}
