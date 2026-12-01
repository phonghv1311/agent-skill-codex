# Dependency and upstream inventory

| Upstream | License | Integration and verification | Installed version |
| --- | --- | --- | --- |
| [Superpowers by Jesse Vincent (obra)](https://github.com/obra/superpowers) | MIT | The upstream documents installation through the Codex app or CLI marketplace. AI-OS uses applicable skills when the host already exposes the plugin. The development workflow has local planning, review, and debugging steps. No upstream plugin or startup hook was run in this package’s tests. | None bundled |
| [Agent Skills specification](https://agentskills.io/specification) | Open format, no upstream implementation copied | Six original AI-OS skills use the documented metadata and native Codex discovery. The current local CLI read them across two isolated repositories and a plain folder. [Codex skill documentation](https://learn.chatgpt.com/docs/build-skills) | Format only |
| [Ponytail by Dietrich Gebert](https://github.com/DietrichGebert/ponytail) | MIT | AI-OS simplicity policy is an original instruction adapter. The upstream offers a Codex plugin with separately trusted hooks. AI-OS does not depend on those hooks. | None bundled |
| [Caveman by Julius Brussee](https://github.com/JuliusBrussee/caveman) | Apache-2.0 for the current repo, with historical MIT notices | AI-OS provides original NORMAL, COMPACT, and ULTRA_COMPACT instructions. No Caveman plugin, Node installer, or local proxy is required. | None bundled |
| [LLMLingua by Microsoft](https://github.com/microsoft/LLMLingua) | MIT | Optional adapter targets the [0.2.2 release](https://pypi.org/project/llmlingua/0.2.2/). Verified the upstream constructor and compression interface. Missing-model, protection, and original-context fallback tests ran. Real inference requires optional dependencies and a local model. | 0.2.2 target, not installed here |

The installer uses Python’s standard library on Windows. The optional LLMLingua wheel declares Python 3.8 or newer, but transitive dependencies such as PyTorch, Transformers, Accelerate, and tiktoken have their own OS and Python constraints. Upstream hook installation, provider reconfiguration, and third-party executables remain outside the AI-OS installer.

The upstream projects are credited for their workflows and formats. Their source trees, branded assets, or installer code are not vendored.
