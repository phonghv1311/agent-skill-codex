---
name: ai-os-vibe
description: Build a greenfield prototype, MVP, small utility, or new automation from an idea. Use ai-os-dev for changes to an existing implementation.
---

# Vibe Coding

Identify the intended user, the one workflow that must work, and observable acceptance checks. Choose the smallest stack that fits the deployment environment and user constraints. Reuse existing runtimes and libraries where they solve the problem.

When the prototype includes a user interface, use `auto-ui-ux-designer` for the design, implementation and visual QA. For a headless utility, keep the focus on the requested behavior and its normal entry point.

Implement an end-to-end slice first. Exercise the normal entry point with realistic input and at least one foreseeable failure. For UI, check that the primary flow works at the intended viewport. For integrations, use authorized credentials for live checks when available. Fixture results and live results should be reported separately. Add queueing, retry, timeout, cancellation and progress only where the actual use case requires them.

Run the relevant syntax and build checks. Fix failures and rerun tests. Deliver the working artifact, its setup and usage commands, and any blocked checks. For FAST, keep plans and reporting short. For DEEP, check the risky or uncertain dependency before expanding the implementation.
