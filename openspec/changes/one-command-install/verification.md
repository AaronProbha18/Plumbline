<!-- DRAFT skeleton. rag-verify completes it; nothing below is a recorded result. -->

## Checks Run

| Command | Result |
| --- | --- |
| | |

CI run for this PR (tasks 4.1 and 1.1 (ii)): https://github.com/AaronProbha18/Plumbline/actions/runs/48017076864 at `e23943a`. Green: `install-changes`, `install-parity` (with shellcheck), `install-e2e`, `install-host-ollama`. `install-e2e` runs the real installer end to end, so it is also the end-to-end test of the narrowed `models` service.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| | |

## Eval Results

N/A per eval-plan (no retrieval, prompt, ranking, chunking, model-default or judge change).

## Post-merge checks

Run after merge, on the first tag (v0.1.1). Not part of this PR's verdict.

- [ ] The v0.1.1 Release shows `install.sh` and `install.ps1` with the tag stamped in, plus `install-defaults.json`, `compose.install.yml` and `SHA256SUMS`.
- [ ] `sha256sum -c SHA256SUMS` passes on the downloaded files.
- [ ] `https://github.com/AaronProbha18/Plumbline/releases/latest/download/install.sh` resolves to the attached file.
- [ ] `latest/download` ignores drafts and prereleases (needs a fork test, or accept as documented GitHub behaviour once observed).
- [ ] Add `install-changes` and `install-parity` as required checks on the `main` ruleset (`.github/rulesets/main.json`, then `sh scripts/apply_rulesets.sh`) right after merge.
- [ ] Confirm Dependabot picks up `compose.install.yml`.

## Unverified (needs hardware)

- `nvidia-smi -L` GPU detection on a real NVIDIA host (Linux and Windows).
- The NVIDIA device reservation in the `ollama-nvidia` service (needs the NVIDIA container toolkit on the host).

Apple Silicon detection and the manual macOS and Windows checks are task 5.3.

## Deviations

User docs for the installer follow in #173, after the first release (option A: the releases/latest one-liners 404 until a release exists). REVIEW.md 'Every diff' user-docs item is deliberately deferred.

## Verdict

PENDING
