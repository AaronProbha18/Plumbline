#!/usr/bin/env node
// PreToolUse hook (Bash). Denies destructive git commands and asks before
// rm -rf. Heuristic string match, not a shell parser: errs toward flagging.
// See docs/adr/0001-development-workflow.md.
//
// Also denies the known ways to skip git hooks: --no-verify and -n on a
// commit, SKIP= set for a commit, -c core.hooksPath=, pre-commit uninstall.
// It cannot see: deleting .git/hooks/pre-commit directly, or SKIP set by an
// earlier command that persists in the shell. AGENTS.md (Hooks) is the rule.

let input = "";
process.stdin.on("data", (c) => (input += c));
process.stdin.on("end", () => {
  let command;
  try {
    command = JSON.parse(input)?.tool_input?.command;
  } catch {
    process.exit(0); // fail open on unparseable payload
  }
  if (typeof command !== "string") process.exit(0);

  const decide = (permissionDecision, reason) => {
    console.log(
      JSON.stringify({
        hookSpecificOutput: {
          hookEventName: "PreToolUse",
          permissionDecision,
          permissionDecisionReason:
            permissionDecision === "deny"
              ? `Blocked by .claude/hooks/block-dangerous-git.mjs: ${reason} Run it manually outside Claude Code if intended.`
              : reason,
        },
      }),
    );
    process.exit(0);
  };

  const push = /\bgit\s+push\b/.test(command);
  if (push && (/--force\b(?!-with-lease)/.test(command) || /(^|\s)-f(\s|$)/.test(command)))
    decide("deny", "git push --force can overwrite remote history.");
  if (push && /--no-verify\b/.test(command))
    decide("deny", "git push --no-verify skips pre-push checks.");
  if (/\bgit\s+commit\b.*--no-verify\b/.test(command))
    decide("deny", "git commit --no-verify skips pre-commit checks.");
  // Quoted text (commit messages) blanked, so "-n" inside a message does not match.
  const bare = command.replace(/"[^"]*"|'[^']*'/g, '""');
  const commit = /\bgit\s+(-c\s+\S+\s+)*commit\b/.test(bare);
  // -n alone or inside a short-flag group (-an, -nm), only on `git commit`:
  // `git clean -n` and `git log -n 5` are innocent.
  if (commit && /\bcommit\b[^;&|\n]*\s-[a-zA-Z]*n[a-zA-Z]*(\s|$)/.test(bare))
    decide("deny", "git commit -n is --no-verify and skips hooks.");
  if (commit && /(^|[\s;&|])(export\s+)?SKIP=|\$env:SKIP\b|\bset\s+SKIP=/.test(command))
    decide("deny", "SKIP= skips pre-commit hooks. If a hook is wrong, fix the config in its own commit.");
  if (/\bgit\b[^;&|\n]*\s-c\s+core\.hooksPath\b/i.test(command))
    decide("deny", "-c core.hooksPath= bypasses the git hooks.");
  if (/\bpre-commit\s+uninstall\b/.test(command))
    decide("deny", "pre-commit uninstall removes the git hooks.");
  if (/\bgit\s+reset\s+--hard\b/.test(command))
    decide("deny", "git reset --hard discards uncommitted work.");
  if (/\bgit\s+clean\s+-\w*f/.test(command))
    decide("deny", "git clean -f deletes untracked files.");
  if (/\bgit\s+branch\s+-D\b/.test(command))
    decide("deny", "git branch -D force-deletes an unmerged branch.");

  const rmRf = /\brm\s+(-\w*r\w*f\w*|-\w*f\w*r\w*|-r\s+-f|-f\s+-r)\b/.test(command);
  if (rmRf && !/scratchpad|[\\/]tmp[\\/]|AppData[\\/]Local[\\/]Temp/i.test(command))
    decide("ask", "rm -rf outside a temp/scratchpad path - confirm it is intended.");

  process.exit(0);
});
