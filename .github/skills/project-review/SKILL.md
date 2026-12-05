---
name: project-review
description: Thoroughly review a project, verify likely bugs with code-path evidence and tests where practical, and return prioritized bugs plus actionable recommendations.
---

# Project Review

Use this skill when asked to review, audit, or assess a project and report its
important bugs and improvement opportunities. The goal is a careful,
evidence-based review, not a speculative list of concerns or an unsolicited
rewrite.

## Review workflow

1. **Establish scope and state.**
   - Identify the repository root, project type, entry points, supported
     interfaces, and available tests, build, and lint commands.
   - Check the working tree before investigating. Do not overwrite or discard
     existing user changes.
   - Treat a request to review the project broadly as permission to inspect its
     relevant project files, but exclude generated files, vendored code, and
     unrelated data unless they are part of the behavior under review.
2. **Build a project map.**
   - Inspect manifests, configuration, documentation, source layout, tests, and
     the main execution paths.
   - Trace important behavior from entry points through implementation to
     callers, persistence, and output. Search for related code and established
     patterns before judging a behavior.
   - Expand into other areas when a dependency or shared contract connects
     them. Do not equate file count with review quality; follow the behavior.
3. **Look for consequential defects.**
   - Check correctness, input validation, error handling, boundary cases,
     state and persistence consistency, resource handling, and compatibility
     with documented behavior.
   - Consider security and reliability implications at a high level, but do
     not attempt exploitation or make unsupported claims.
   - Separate defects that can be demonstrated from design preferences,
     missing safeguards, and speculative risks.
4. **Verify each candidate bug.**
   - Trace the exact code path and determine the triggering conditions,
     observable impact, and affected users or data.
   - Run the smallest relevant existing test or safe reproduction. Use broader
     tests when needed to check interactions.
   - Report a bug only when supported by concrete code evidence and a
     reproducible or logically certain failure path. If it cannot be verified,
     omit it from confirmed bugs or clearly place it under limitations rather
     than presenting it as fact.
   - Do not modify project files to test a hypothesis. If a safe verification
     requires changes or external access, explain what could not be verified.
5. **Form recommendations separately.**
   - Suggest changes or features only when they address a demonstrated user
     need, reduce a specific risk, or improve a clearly identified workflow.
   - Explain the expected benefit and trade-off. Label proposals as optional;
     do not present them as bugs or imply they are required fixes.
   - Avoid generic advice, speculative features, and unrelated refactoring.
6. **Return a concise, prioritized report.**
   - Start with a brief overall assessment and state the reviewed scope.
   - List confirmed bugs first, ordered by severity. For each, include a
     severity (Critical, High, Medium, or Low), a short title, file and line
     reference, triggering conditions, impact, and verification evidence.
   - Follow with actionable recommendations, each with its rationale and
     expected benefit. Clearly distinguish optional features from engineering
     improvements.
   - Finish with tests or checks run and their outcomes, plus meaningful
     limitations or unverified areas. If no bugs were verified, say so plainly;
     do not invent findings to fill the report.

## Reporting standards

- Be specific: cite the smallest relevant location and describe the actual
  failure, not just a broad concern.
- Calibrate severity to likely impact and ease of triggering; do not inflate
  priority.
- Do not report style preferences, already-handled cases, or hypothetical
  issues as bugs.
- Do not change files, create fixes, or open pull requests unless the user
  separately asks for implementation.
- Be transparent about incomplete test coverage, unavailable dependencies,
  environment constraints, and assumptions.
