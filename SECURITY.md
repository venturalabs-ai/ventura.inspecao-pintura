# Security Policy

## Supported versions

Security fixes are applied to the latest released version.

## Reporting

Report vulnerabilities privately through GitHub Security Advisories. Do not open a public issue containing credentials, customer data, inspection records or exploit details.

## Security boundaries

- The agent cannot approve inspections or close nonconformities autonomously.
- MCP servers and tools require explicit allowlists.
- Credentials are referenced by secret identifiers and are never serialized.
- Arbitrary HTTP, filesystem and database tools are intentionally absent.
- Telemetry must not contain photos, full reports, prompts, personal data or authentication material.
