# Git workflow

Repository: https://github.com/Ayaan1911/Blackwall

## Connect the existing D: folder

Wait for the current Setup/Build command to finish. Use this only if the folder
has no Git repository. It imports history without overwriting working files:

```powershell
Set-Location 'D:\Projects\BLACKWALL'
if (Test-Path .git) { throw 'Already initialized: inspect git status and git remote -v instead.' }
git init -b main
git remote add origin https://github.com/Ayaan1911/Blackwall.git
git fetch origin main
# Continue only if fetch succeeded; this is for a newly initialized repo only.
git reset --mixed origin/main
git branch --set-upstream-to=origin/main main
git status --short --branch
```

The mixed reset attaches the previously unversioned folder to published history;
it does not restore file contents. `git diff` will show older local branding/docs
or any edits. Review differences before committing; do not push old docs over the
new README. For an unchanged original scaffold, after reviewing its differences:

```powershell
# Replaces the listed tracked files with published versions. Preserve edits first.
# Run after the current build finishes.
git restore --source=origin/main --worktree -- README.md CHANGELOG.md .gitignore .gitattributes .github docs include src tools platformio.ini
git status --short --branch
```

Generated tools/packages/build/cache directories are not touched. Future pushes
use your local GitHub authentication; complete any sign-in locally. Never put
tokens in source/config files. The agent's GitHub connection does not sign in
your local Git installation.

## Each implementation checkpoint

Use small commits on `main`, with the phase in the message. A checkpoint can be
pushed before phase completion if STATUS clearly records pending checks.

1. Run relevant builds and the phase's hardware acceptance tests.
2. Update `docs/STATUS.md` with evidence and `CHANGELOG.md` with changes.
3. Review/stage only intended files; inspect the staged diff before pushing.

```powershell
git status --short --branch
git diff
# Example: stage files you actually changed, not every file on disk.
git add src/main.cpp docs/STATUS.md CHANGELOG.md
git diff --cached --stat
git diff --cached
git commit -m "feat(core): phase 1 serial heartbeat and bench evidence"
git push origin main
```

Use that message only after that work exists. CI compiles all three smoke
environments after pushes/pull requests; fix failures before a completion tag.

## Phase completion tags

After all acceptance gates and the pushed commit's CI pass:

```powershell
# Example only; Phase 1 is not verified yet.
git tag -a phase-1-verified -m "Phase 1: serial and OLED bench acceptance passed"
git push origin phase-1-verified
```

Never move an existing verification tag to a different commit. No completion
tag is created for this scaffold.

## What stays local

Ignore rules exclude tools/packages, builds, caches, logs, binary backups, private
files, credential headers, environment secrets and private keys. They are not a
secret scanner: review staged contents. Commit sanitized bench observations;
keep private flash/serial captures outside tracked folders.
