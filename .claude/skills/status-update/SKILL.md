---
name: status-update
description: Update STATUS.md, and docs/DECISIONS.md and docs/ROADMAP.md only where needed, after a significant activity, following the Documentation rules in AGENTS.md. Invoked by the user only.
disable-model-invocation: true
argument-hint: <short description of the completed activity>
---

Record the activity described in `$ARGUMENTS` in the project documentation. AGENTS.md ("Documentation" and "Authorizations and constraints") is the canonical rule set; this skill only fixes the procedure.

1. Read AGENTS.md, STATUS.md, docs/DECISIONS.md and docs/ROADMAP.md. Do not read other documents unless the activity concerns them.
2. Collect the facts instead of assuming them: `git status -sb` and `git log -1 --format='%H %s'` in the coordination repository, and the same with `git -C dagonstar` and `git -C DAGonWeb`. Note branches, HEADs and whether each tree is clean.
3. STATUS.md: update the header (date, current state, next action), the affected step row, the repositories table and the open decisions. Change only what the activity changed. Label each statement as a verified fact, hypothesis, proposal or approved decision.
4. docs/DECISIONS.md: add only decisions that the user explicitly approved, under a dated heading, or under a "pending approval" heading otherwise. Mark superseded rows instead of deleting them.
5. docs/ROADMAP.md: change only the status of the affected step.
6. Before finishing, check the changed text for absolute home paths, host names, personal e-mail addresses, credentials, locations of confidential local archives and unpublished scientific results. None of them may appear.
7. Do not commit or push. Report the changed files with a one-line summary each, in Italian, and wait for approval.
