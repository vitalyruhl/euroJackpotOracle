# Security Policy

## Supported versions

This repository is an evolving learning project.

- The current main branch is the active hardening target.
- Security fixes should be delivered through pull requests.

## Reporting a vulnerability

If you find a vulnerability:

1. Do not open a public issue with exploit details.
2. Prefer private GitHub vulnerability reporting if enabled.
3. Otherwise contact the repository owner privately before disclosure.

## Scope

Security relevant areas include:

- CLI input handling and parameter validation
- local file import handling for CSV and optional Excel files
- path handling and filesystem safety
- data integrity during normalization and transformation
- dependency and workflow integrity in CI and release processes

## Project specific safety notes

- Keep parsing and normalization deterministic.
- Validate imported data before writing processed outputs.
- Report rejected rows and import errors clearly.
- Do not claim predictive certainty for lottery outcomes.
