---
name: plan-proposals
description: Turn the outcomes of grill-me or grill-with-docs into an agreed plan. Use when asked to resolve remaining choices through numbered proposals and finish by offering to record the decision.
---

# Plan proposals

## Recover the agreed context

Read the interview outcome in the conversation or the selected planning artifact. Carry forward the agreed outcome, scope, constraints, terms, and decisions. Read referenced glossary entries and decision records when relevant. Use existing decisions as inputs unless the user reopens them.

If the work already has a plan managed by `planning-with-files`, use its plan selection and file ownership rules. Keep the plan, research findings, and progress in their respective files. Otherwise, use the conversation unless the user requests a durable plan.

## Resolve the remaining choices

Check facts against available sources before asking the user. Apply `grilling`'s dependency rule: show choices whose prerequisites are settled. Within a round, lead with choices that most affect the plan.

Use Markdown. Give each proposal a stable number, a recommendation, a short rationale, and lettered alternatives with their material trade-offs. Keep numbers and letters stable across rounds. Give a materially replaced proposal a new number and reference the prior one. Retain withdrawn and superseded proposals in the decision history and leave their numbers retired.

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

With an agreed plan and an explicit start request, ask whether to write the decision record if the user has yet to answer. Keep the start request pending. On approval, write the record first. On refusal, skip the record. In either case, proceed under the existing start request. If the record choice is already settled for this plan, proceed without asking again.

In formal Ageroot orchestration, use the agreed plan as input to `task_spec.md` and follow `ageroot-orchestrate`. Implementation begins after the Owner approves Plan-to-Build.

Inspired by [Lucas Meijer's lplan](https://github.com/lucasmeijer/lucas-skills/blob/main/skills/lplan/SKILL.md).
