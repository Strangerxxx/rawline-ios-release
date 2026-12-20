# rawline-ios-release

Signs unsigned Rawline for iOS builds from ttrroyy/RawlineIOS and uploads them to TestFlight.

## ⚠️ Always read files completely

Read every file in full before editing. Partial reads miss context (exports at
the bottom, relationships across the file) and cause bugs. The Read tool caps at
2,000 lines — for larger files, page through with offset/limit until the whole
file is covered. Never edit from a partial read.

## Error ownership

**Fix ALL errors.** Every error from typecheck, lint, or tests is yours to fix —
no "pre-existing", "not related to my change", or skipping. The only exception is
when the user explicitly says another agent is causing specific errors in parallel.

## Project structure

```
.github/workflows/
  release.yml            # signs a ttrroyy/RawlineIOS tag build and uploads it to TestFlight
scripts/
  verify_run.sh          # checks that the ios.yml run built the tag it claims
  check_build.sh         # checks bundle IDs and versions of the unsigned build
  fetch_profile.py       # downloads a provisioning profile by name from the App Store Connect API
  entitlements.py        # writes signing entitlements after checking the profile allows them
  sign.sh                # signs the frameworks, extensions and app with codesign
  verify_signature.py    # verifies the signature and the signed entitlements
CLAUDE.md                # instructions for Claude Code agents
README.md                # project front page
```

## Code conventions

- All code, comments, and files in English.

## Docs & scratch

- `docs/` — documentation we COMMIT and publish.
- `plan/` — gitignored scratch: session notes, tmp files, generated images,
  screenshots. Nothing here is committed.
- After a non-trivial task, ask whether `docs/` should be updated. Don't write
  docs unprompted.


## Adding subprojects

To scaffold another app or package (monorepo package or standalone), use the
**repo-new** skill.
