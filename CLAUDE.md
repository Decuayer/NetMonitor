# Contributor guidelines for Claude Code

## Language
Everything in this project is written in English: code, comments,
docstrings, commit messages, PR titles and descriptions, README,
`debian/PACKAGING.md`, all other `debian/` files and release notes.
Proper names (e.g. the maintainer's name) keep their original spelling.

## Commits
- Use [Conventional Commits](https://www.conventionalcommits.org/):
  `feat:`, `fix:`, `build:`, `docs:`, `test:`, `refactor:`, `chore:`,
  with an optional scope, e.g. `build(debian): ...`.
- One logical change per commit. Don't mix a feature with a version bump,
  a refactor or unrelated docs.

## Pushing, merging and tagging
Never push, merge or tag (including deleting remote refs or force-pushing)
without first showing the maintainer the exact commands and getting approval.
Release tags (`vX.Y.Z`) are created on `main` after the merge, not on
feature branches.
