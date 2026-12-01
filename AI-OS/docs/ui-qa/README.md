# UI workflow verification

The local job-monitor fixture uses semantic HTML, CSS variables, a system font, and native controls. It supports validation, addition, running, cancellation and filtering using clearly labeled local simulation. The responsive layout emphasizes job names and state, with stacked actions on mobile.

Playwright and Microsoft Edge ran the fixture from a local file. Functional assertions covered validation failure, Tab and Enter submission, state changes, focus restoration and filtered empty results. Layout assertions checked viewport fit, clipped controls and control height at 390, 768, 1440 and 1920 CSS pixels. These are fixture checks, not a general UI compliance audit.

| Evidence | Observation |
| --- | --- |
| [Mobile](390.png) | Reviewed long-name wrapping, stacked form and actions, visible focus and state |
| [Tablet](768.png) | Reviewed responsive columns, form width and spacing |
| [Desktop](1440.png) | Reviewed aligned job list, action placement and content width |
| [Wide desktop](1920.png) | Reviewed constrained content width and readable type |
| [Empty state](empty.png) | Reviewed the entry form and clear empty-list message |
| [Validation error](error.png) | Reviewed associated field error and visible focus |
| [Machine results](results.json) | Functional, keyboard, labels, color pairs and responsive assertions |

Four measured text color pairs have contrast ratios from 5.40 to 13.58. Input and select labels, language, error association and live status markup passed targeted checks. axe-core, Lighthouse and a screen reader were NOT RUN. The machine result intentionally leaves screenshot review to a human or vision-enabled agent. The screenshot observations in this report were recorded after opening the images.

An independent read-only skill assessment exercised a Vietnamese job monitor, a small wrapping fix, a backend SQL task, mobile checkout and a dashboard without production metrics. It selected UI only where relevant and identified bounded checks for each. The instructions were clarified to keep design-memory opt-in and FAST reporting proportional. This assessment validates decisions from the instructions. Runtime task-specific behavior remains subject to testing in the actual application.

The AI-OS package validator and native Codex discovery passed. The host skill-creator validator was BLOCKED because its Python environment lacks PyYAML. No dependency was installed for that optional validation.
