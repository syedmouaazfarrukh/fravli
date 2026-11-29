# Milestone rhythm

Fravli follows the shared DashGen nine-step process, adapted to this short take-home:

1. Pre-audit current code/docs and missing dependencies.
2. Check the milestone against accurate, actionable video review and recorded scope.
3. Build the accepted milestone.
4. Review code for style, consistency, robustness and security where relevant; use the established reviewer subagents for this review phase.
5. Run appropriate unit, integration, adapter and browser checks.
6. Audit logging, errors, performance, recovery, privacy and regressions.
7. Hand Mo exact manual-test commands, UI steps, expected output and pass/fail criteria.
8. Record Mo's explicit approval or reported issues.
9. Close the milestone, update progress and tag only after approval.

Steps 1–6 run autonomously once the milestone scope is accepted. A successful build is not milestone approval. If scope changes materially, resolve the change before proceeding. Research/design work may finish with a concrete blueprint without falsely reporting runtime tests.

## 🔌 Connections needed

| Input | Enables |
|---|---|
| Mo's manual-test result at each milestone | Closure and next build stage |
