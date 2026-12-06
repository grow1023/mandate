# Security policy

## Supported versions

The latest release gets fixes.

## What mandate protects and what it does not

mandate is not a sandbox. Read docs/DESIGN.md, sections "The human gate" and "Known limits", before you rely on it.

- The human gate stops an agent that relays an approval from a shell without a terminal. A program that creates its own pseudo-terminal can pass.
- mandate cannot stop a delegate that acts without asking. Limit the tools and the accounts of the delegate.
- The checks of a mandate are shell commands that run with your rights.

A report that shows a way past the gate without a pseudo-terminal, a wrong task state, or a stop of a process that is not the delegate is a security report.

## How to report

Do not open a public issue. Use GitHub Security Advisories: Security, then "Report a vulnerability". Give the exact commands and the JSON lines that they printed.
