---
name: plan-proposals
description: Resolve grill-me or grill-with-docs outcomes through numbered proposals, agree on a plan, and offer a decision record.
---

# Plan proposals

## Recover the agreed context

Recover agreed outcome, scope, constraints, terms, and decisions from the interview or selected planning artifact. Consult referenced glossary entries and decision records when relevant. Use existing decisions as inputs unless the user reopens them.

If the work already has a plan managed by `planning-with-files`, use its plan selection and file ownership rules. Keep the plan, research findings, and progress in their respective files. Otherwise, use the conversation unless the user requests a durable plan.

## Resolve the remaining choices

Check facts against available sources before asking. Apply only the dependency rule from `grilling` here. Present choices with settled prerequisites, highest impact first.

Use Markdown. Number each proposal. Give a recommendation, brief rationale, and lettered alternatives with material tradeoffs. Keep numbers and letters stable across rounds. For material replacements, assign a new number and reference the old. Preserve withdrawn and superseded proposals in the decision history. Retire their numbers.

Explain the reply forms in the first round:

- `accept` accepts the recommendations in the current round.
- `accept, except 4` or `accept, кроме 4` accepts the current round's recommendations except proposal 4, which stays open.
- `1, 2, 3B` accepts the recommendations for 1 and 2 and selects option B for 3. A single selection such as `2B` affects only that proposal.

Apply explicit selections only. Carry unanswered proposals forward. If a reply has several plausible interpretations, confirm the affected choice before recording it.

After each reply, summarize the decisions recorded and name the open proposals. Recheck dependent decisions when a prerequisite changes. If no proposals are ready but required decisions remain open, identify the blocking fact or choice. Plan completion requires a settled answer for every decision needed to proceed.

## Present the plan and offer a decision record

When the required decisions are settled, present the agreed outcome, work in dependency order, acceptance checks, and any explicitly deferred choices. If the interview settled everything, go directly to this step.

End every final plan with one question asking whether to record the agreed decision. Use APR when the project defines that format. For architectural decisions that qualify under the project's ADR criteria, offer an ADR and consult `domain-modeling` for its format if needed. For other decisions, offer a plain decision record. If a record already covers the decision, link it and ask whether to update it. Preserve previous ADRs and link to their replacements when a decision is superseded. Write the record only after explicit approval and report its path.

## Start implementation

Plan acceptance and record approval authorize their respective steps only. Treat `implement` or an equivalent explicit request as permission to start the agreed scope. If required decisions are still open, show them and continue planning. Ask for a start request once the plan is agreed.

With an agreed plan and explicit start request, ask about the record only if the user has yet to decide. In that case, keep the start request pending until the user answers. Honor an existing answer without asking again. Write an approved record first or skip a declined record, then implement under the original start request.

In formal Ageroot orchestration, use the agreed plan as input to `task_spec.md` and follow `ageroot-orchestrate`. Implementation begins after the Owner approves Plan-to-Build.

Inspired by [Lucas Meijer's lplan](https://github.com/lucasmeijer/lucas-skills/blob/main/skills/lplan/SKILL.md).
