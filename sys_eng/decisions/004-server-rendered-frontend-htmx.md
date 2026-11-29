# 004 — Server-rendered web interface with Jinja2 and HTMX

## Status
Accepted (29 Nov 2026) · Applies to the prototype web interface ([ADR 001](001-local-server-web-ui-for-prototype.md))

## Context
The prototype needs a web interface for a handful of screens: account and profile forms, the hold editor, video upload, the tips view with video seek, and the plan and session log. All analysis and business logic lives in Python on the server. The team is Python-first, and the project rules ask for thin routes, typed boundaries and end-to-end tests with Playwright.

## Decision
Render pages on the server with **Jinja2 templates** and add interactivity with **HTMX** (partial page updates, polling for analysis status). Where real client-side behaviour is needed, use **small, plain JavaScript modules** in `app/static/js/` (the hold editor, scale tool and video seek), with no build step.

- HTMX is vendored as a pinned file (`app/static/vendor/htmx.min.js`), not loaded from a CDN, so the app works offline on a trusted machine.
- JavaScript modules hold display and input logic only; they send user actions to the server and never contain business rules.
- Pages are accessible as drawn: real `<button>`, `<a href>`, `<label>` and form elements.

Alternatives considered:
- *Single-page app (React, Svelte, Vue):* more powerful client-side state, but needs a JavaScript toolchain, duplicates types across two languages, and most of the logic would still be on the server. Rejected for the prototype.
- *Plain server-rendered pages without HTMX:* simplest, but full page reloads make analysis status and the hold editor clumsy. Rejected.

## Consequences
- **Easier:** one language for logic; no frontend build; routes stay thin; Playwright tests drive real pages.
- **Harder:** richer interactions (the hold editor, side-by-side video later) need careful plain JavaScript; there's no component framework.
- **Later:** the MVP's mobile apps (stage 10) will need their own UI; the server's routes and services are reused, and a JSON API is added where the apps need it.
