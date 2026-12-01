# Visual accessibility and functional QA

## Exercise a real surface

1. Run the authorized local app with representative inputs or explicitly labeled fixtures. Follow the primary journey and one relevant failure or empty path. Exercise filters, menus, forms, dialogs and changes in state when affected. Check that on-screen feedback and underlying data agree.
2. Prefer the project's Playwright suite or another available approved browser or native app tool. Select applicable CSS viewport widths from 390, 768, 1440 and 1920 pixels. For desktop-only software use declared supported sizes. Check content reflow, clipped controls, touch targets and whole-page horizontal scrolling. Wide data regions may scroll deliberately with a visible affordance.
3. Capture screenshots for relevant viewports and changed states after fonts and UI state settle. Open and inspect the rendered files. Compare against the brief or the affected existing screen. Fix alignment, contrast, spacing, typography or interaction defects and repeat the affected evidence. Avoid screenshots containing private live data.
4. Use existing build, lint, type and end-to-end checks that cover the change. Use approved Lighthouse when a web performance score is useful. Otherwise record only measured timings or mark the check NOT RUN.

## Accessibility checks

Target applicable WCAG 2.2 AA criteria. Check landmarks and headings, accessible names, labels, associated errors and status announcements. Navigate with the keyboard and confirm logical order, visible and unobscured focus, expected Enter and Space behavior, and focus restoration for dialogs. Check reduced motion. Verify at least 4.5:1 contrast for normal text, 3:1 for large text, and relevant 3:1 non-text contrast for essential control boundaries and states. Check target sizing and applicable exceptions. Use axe-core when it is available and approved, and run a real screen reader check for critical flows where available. Label the evidence from each check independently.

## Evidence

Report PASS for observed success, FAIL for an observed defect, BLOCKED for an unavailable prerequisite, NOT RUN for an unexecuted check, and NOT APPLICABLE for a check outside scope. Record viewport sizes, meaningful tested states, screenshot paths and relevant test commands. Automated accessibility and layout checks support manual review. Confirm only the criteria exercised. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
