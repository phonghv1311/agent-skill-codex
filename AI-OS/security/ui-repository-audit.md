# UI upstream audit

Public GitHub metadata checked 2026-11-30 at 20:56:24 Asia/Bangkok. The source snapshot is [ui-github-audit.json](ui-github-audit.json). A matching canonical GitHub account establishes the repository publisher recorded here. Exact artifact provenance, dependency advisories and runtime permissions require review before any third-party installation.

| Repository | Stars | Forks | Observed GitHub release | Repository SPDX | Provisional score | Registry state |
| --- | ---: | ---: | --- | --- | ---: | --- |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | 156,184 | 16,468 | v2.15.0 | MIT | 33.0 | REVIEW_REQUIRED |
| [anthropics/skills](https://github.com/anthropics/skills) | 202,611 | 23,716 | — | — | 30.5 | CANDIDATE |
| [openai/skills](https://github.com/openai/skills) | 29,232 | 2,081 | — | — | 30.5 | CANDIDATE |
| [shadcn-ui/ui](https://github.com/shadcn-ui/ui) | 129,508 | 11,427 | shadcn@4.23.1 | MIT | 33.0 | CANDIDATE |
| [tailwindlabs/tailwindcss](https://github.com/tailwindlabs/tailwindcss) | 98,984 | 6,333 | v4.3.5 | MIT | 33.0 | CANDIDATE |
| [lucide-icons/lucide](https://github.com/lucide-icons/lucide) | 26,113 | 1,739 | 1.84.0 | NOASSERTION | 30.5 | CANDIDATE |
| [microsoft/playwright](https://github.com/microsoft/playwright) | 101,384 | 7,017 | v1.65.1 | Apache-2.0 | 33.0 | CANDIDATE |
| [dequelabs/axe-core](https://github.com/dequelabs/axe-core) | 7,925 | 1,010 | v4.14.1 | MPL-2.0 | 33.0 | REVIEW_REQUIRED |
| [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse) | 31,241 | 9,805 | v13.6.0 | Apache-2.0 | 33.0 | REVIEW_REQUIRED |
| [storybookjs/storybook](https://github.com/storybookjs/storybook) | 91,786 | 10,595 | v10.6.9 | MIT | 33.0 | CANDIDATE |
| [motiondivision/motion](https://github.com/motiondivision/motion) | 35,862 | 1,639 | — | MIT | 33.0 | CANDIDATE |
| [recharts/recharts](https://github.com/recharts/recharts) | 27,803 | 2,084 | v3.11.3 | MIT | 33.0 | CANDIDATE |
| [magicuidesign/magicui](https://github.com/magicuidesign/magicui) | 23,694 | 1,312 | — | MIT | 33.0 | CANDIDATE |
| [21st-dev/magic-mcp](https://github.com/21st-dev/magic-mcp) | 6,700 | 558 | v0.2.3 | ISC | 33.0 | DISABLED |
| [penpot/penpot](https://github.com/penpot/penpot) | 62,943 | 4,497 | 2.19.5 | MPL-2.0 | 33.0 | CANDIDATE |

The registry now holds 49 candidate repositories. Approval remains false for all candidates. The new auto-ui-ux-designer is an original first-party skill installed with CORE.

## Capability and execution review

| Candidate group | Potential role and remaining review |
| --- | --- |
| UI UX Pro Max | Design lookup and optional Python/CLI helpers. The upstream documents Codex use and carries MIT licensing. Review the selected scripts, reference data, installer and exact commit before use. The new skill uses its own product-pattern instructions. [Upstream documentation](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| Anthropic Frontend Design | The selected frontend-design skill has an Apache-2.0 license file. Review its specific files separately from the repository-level SPDX field. The new skill supplies local visual-direction guidance. [Skill and license](https://github.com/anthropics/skills/tree/main/skills/frontend-design) |
| OpenAI skills | Reuse native exposed skills where applicable. New catalog imports require per-skill dependency, source and scope review. |
| shadcn/ui, Tailwind CSS, Lucide | Evaluate against existing components, CSS tokens and icons. Registry-driven component acquisition may add source and packages to the target project. Review the actual items and dependency tree. |
| Motion, Recharts, Magic UI, Storybook | Optional specialized components, charts or component development. Review package versions, transitive code, styles and source data before adding them. |
| Playwright, axe-core, Lighthouse | Local QA options. Existing bundled Playwright and installed Edge ran the fixture checks. The bundle is host-provided and separate from registry approval of a new upstream download. axe-core and Lighthouse were unavailable for this run. |
| 21st.dev Magic MCP | DISABLED. Server tools, endpoints, project data, credentials and any paid API need a task-specific review. |
| Penpot | Optional design workspace. Hosting, plugins, account permissions, storage and outbound project data need separate review. |

Current dependency pins and vulnerability applicability remain unverified for the candidate packages. The metadata-only score grants partial evidence credit and cannot approve installation. No package was installed for the extension. Local files and screenshots were used for QA. Public audit requests disclosed repository identifiers to GitHub.
