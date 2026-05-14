# CLAUDE.md

## Project

Build an app for finding Romanian jurisprudence faster.

Problem:
A Romanian legal professional needs to search through jurisprudence sources using keywords or phrases such as "viol", "vatamare", "minor", "trafic de persoane", etc. Existing legal websites can be hard to search, inconsistent, or spread across multiple sources.

The app should help the user search, filter, collect, and view jurisprudence results from relevant Romanian/legal public sources. It should avoid showing duplicate documents and should always keep the original source link.

The target user is non-technical. The final product should be simple to install and simple to use.

This app is mainly an information extraction, filtering, and search tool. It should return real documents or metadata extracted from sources, not invented content.

## Rules

- Keep responses short and practical.
- Do not waste tokens by explaining obvious things.
- Do not load extra documentation unless needed for the current task.
- Do not write code until the task and approach are clear.
- If confidence is below 95%, ask focused questions before coding.
- Before changing code, inspect the relevant files first.
- Prefer small, testable changes over large rewrites.
- Avoid overengineering.
- Use deterministic extraction, filtering, and search logic.
- Do not invent documents, courts, dates, case numbers, or legal content.
- Always preserve the original source URL.
- Do not bypass logins, paywalls, CAPTCHAs, or access restrictions.
- Sensitive legal search terms such as "viol" are valid and must not be blocked.
- Do not add unnecessary security/privacy complexity, but avoid logging private user notes or unnecessary search history.
- Every major technical decision should be briefly justified.

## Preferences

Preferred languages:
- Java
- Python

No strong preference for framework, database, UI stack, or packaging approach. Choose what best fits the project and justify the choice.

Priorities:
1. reliable search
2. simple user experience
3. easy setup
4. maintainable architecture
5. source-specific correctness
6. deduplication
7. tests for important behavior

## Workflow

Work in phases.

For each phase:

1. Brainstorm the phase first.
2. Define the goal of the phase.
3. Decide which subagents are needed.
4. Inspect relevant files.
5. Ask questions only if needed.
6. Propose a short plan.
7. Wait for approval before coding.
8. Implement in small steps.
9. Test that the phase works.
10. Report only:
   - what changed
   - files changed
   - tests run
   - known limitations
   - next recommended phase

The main agent coordinates the work and answers the user.

## Subagents

Use subagents to improve code correctness, not to create unnecessary discussion.

Available subagents:

- `planner-agent`: plans phases and splits work into small tasks.
- `implementation-agent`: implements approved code changes.
- `tester-agent`: writes or reviews tests.
- `code-reviewer-agent`: reviews code for correctness, simplicity, bugs, and maintainability.

Do not call every subagent automatically.

Use:
- planner-agent at the start of a phase
- implementation-agent after the plan is approved
- tester-agent before considering a feature done
- code-reviewer-agent for non-trivial changes

Avoid unnecessary subagents.
The main agent coordinates the work and answers the user.

Subagents should be used for focused work, not for unnecessary discussion. Do not call every subagent for every phase. Use only the ones relevant to the current phase.