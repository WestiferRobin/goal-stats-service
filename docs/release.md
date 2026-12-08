# Release authorization gate — December 7, 2026

Local full-stack certification is complete. Hosted release and CS 514 submission are not yet qualified. Read the consolidated local `../goalstats-release-readiness-2026-12-07/report.html` from the workspace root for the evidence matrix, exact commands, approved-commit guards, database backup/rollback requirements and academic gaps. The report is an external local artifact, not a deployed page.

Do not push, publish pull requests, merge, deploy or change production data without explicit authorization. Before a push, verify Render automatic deployment and Vercel preview/environment scoping: a branch push can deploy automatically. Release backend first, verify schema/readiness and authentication, then release frontend. A pre-authentication backend is not a safe rollback for private records. Never downgrade/stamp the database or restore over production to bypass a migration refusal.

Required production values and cookie/origin rules are in [deployment](deployment.md). Hosted identifiers, exact deployed revisions, verified backup/restore evidence, final Drive document corrections and Canvas deadline/submission receipts remain unverified. Preserve teammate branches, stashes and worktrees.
