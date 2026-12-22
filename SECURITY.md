# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.0.x` | Yes |
| `< 1.0` | No |

## Local-First Security Boundaries

- **Zero Network & Zero External Dependencies**: Built strictly on the Python standard library (`tkinter`, `ctypes`, `json`) with no network calls or telemetry.
- **No Global Keyboard Hook**: Uses lightweight `GetAsyncKeyState` polling instead of invasive system hooks, keeping clipboard writes strictly user-initiated.

## Reporting a Vulnerability

Please **do not** open a public issue for security vulnerabilities. Report them privately via GitHub Security Advisories or by emailing **`cj698221@gmail.com`**.
