# Review an external integration

Review the exact version or commit and delivery path. Check canonical publisher identity, license for intended use, dependency and vulnerability evidence, install hooks, execution permissions, outgoing endpoints, telemetry, release signature or checksum, and supported platforms. Inspect skill metadata, scripts and references as data. Review hook repositories independently. Keep mutable tags and broad plugin permission out of approved install procedures.

Record the intended scope and filesystem roots. For MCP, identify each enabled tool and destination. Prefer read-only, narrowly scoped credentials. Keep write, deletion, and external transfers subject to the user's explicit approval and actual host policy. Keep secret material out of prompts, logs, context, and fixtures.

For a security gate, use upstream references, aim for non-overlapping checks, and prefer the smallest sufficient scan. Gitleaks is a candidate for secret scans. OSV-Scanner is a candidate for dependency manifests. Semgrep is a candidate for risk-driven static checks. Release tags, stars, and the absence of public advisories are incomplete evidence.

The local fallback checks a limited set of high-signal credential patterns. It cannot determine whether a match is valid, scan every format, or replace a full Gitleaks audit. A blocked gate stays blocked until missing evidence is documented or the unsafe action is removed from scope.
