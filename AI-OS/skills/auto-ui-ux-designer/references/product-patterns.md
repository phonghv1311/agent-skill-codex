# Product patterns and design tokens

Classify the interface by its primary task. A tool may combine categories, but the default screen should serve its most frequent or time-sensitive journey.

| Product | Organize the interface around |
| --- | --- |
| Automation, MMO, developer or desktop utility | Inputs, recent jobs and operational state. Prefer compact lists, visible errors and keyboard-efficient controls. Add queue, concurrency, batch, pause or cancel controls when users need them. |
| SaaS, admin, analytics or business app | Stable navigation, filters, scannable tables and clearly titled, sourced metrics. Support efficient forms and error recovery. On narrow screens preserve critical actions and let genuine wide tables scroll within a labeled region. |
| Content production studio or AI app | Source material, editing and preview, then export. Make generation progress, cancellation, failed inputs, and output provenance visible where relevant. |
| E-commerce | Product and price clarity, discoverable filters, delivery or checkout state, and comprehensible errors. |
| Landing page | A clear value proposition, a primary action, and real demonstration or evidence. Use composition, typography and purposeful imagery to support comprehension. |
| Mobile app | The primary journey, readable content, comfortable touch targets and predictable navigation. Use the platform conventions and test with on-screen keyboards if input is central. |

For a new interface, start with one dominant action, a small set of semantic type and space tokens, and a consistent surface hierarchy. Include primary, secondary, disabled, focus, selected and error variants where used. Choose breakpoints at the width where real content needs to reflow. Respect reduced-motion preferences. In an existing interface, extend the project tokens for a specific gap and keep existing component behavior.
