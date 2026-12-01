---
name: auto-ui-ux-designer
description: Design, implement, and verify interfaces for web and desktop apps, mobile screens, dashboards, SaaS, landing pages, and frontend changes. Use for visual, interaction, accessibility, or responsive work. Skip backend-only and headless CLI tasks.
---

# Auto UI/UX Designer

## Choose the workflow

Start from the functional requirements. Identify the audience, primary action, critical journey, product category, and supported devices. Inspect the existing experience, tokens, components, brand, and test commands before deciding how to change it. Read [product patterns](references/product-patterns.md) when the category materially changes the layout.

Use FAST for a bounded change in an existing UI. Reuse its components and tokens, confirm the affected interaction, and inspect the relevant viewport and state. Use STANDARD for new screens and DEEP for critical or complex flows. Define testable acceptance criteria, cover state transitions, and establish a clear information hierarchy before implementation. Use a verified Superpowers skill if available and relevant. Apply the native verification loop and the local instructions here when it is unavailable.

## Design and implement

For a new UI, choose a visual direction suited to the product and define only the needed tokens for backgrounds, surfaces, text, accent, borders and semantic states, type scale, spacing, radii, elevation, icons, breakpoints and motion. Keep the tokens in CSS variables or the project's established token system. Reuse existing component variants and accessibility behavior. Evaluate shadcn/ui or Tailwind only when their cost and compatibility justify them. Native elements and small CSS are sufficient for many interfaces.

Implement the main journey end to end, then add its relevant loading, empty, success, warning, and error states. Connect controls to real data or behavior. Mark synthetic test data clearly. Give input, status, and failures visible and accessible feedback. Use realistic media when imagery helps a user make a decision. Reserve animation, decorative copy, and visual effects for a concrete usability purpose. Decide reversible typography, spacing, and color choices autonomously. Ask about requirements only when the decision would materially change the product or its brand.

Use approved UI UX Pro Max or Frontend Design capabilities only when present and suitable. Otherwise use these local product and design rules. Apply AI-OS simplicity, compact communication, and targeted context retrieval. Use `ai-os-guardian` before adding external code, assets, MCP, or data transfers. Keep secrets out of the frontend. Reuse approved local QA tools and avoid installing new dependencies for a routine check.

## Verify in the running app

Read [visual and accessibility QA](references/visual-qa.md) and choose checks proportional to the change. Start the app locally when authorized, exercise the critical journey in a browser or desktop surface, capture the affected supported viewports, and inspect the renders. Run applicable existing tests. Fix issues and rerun affected checks. Preserve the existing product on small changes. Record static, runtime, and screenshot evidence only for checks actually performed.

Report material UX decisions, implemented features and components, and applicable responsive, accessibility, functional, visual and security checks. Keep FAST reports brief. Use PASS, FAIL, BLOCKED, NOT RUN, or NOT APPLICABLE and include relevant evidence and remaining issues. If runtime or screenshot inspection is unavailable, describe the implemented change and the blocked verification. When the user requests project design notes or the project opts in, store verified decisions and evidence links in established project docs or a short note in `.ai-os/design/`.
