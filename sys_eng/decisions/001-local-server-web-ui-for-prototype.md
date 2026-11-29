# 001 — Local server with a web interface for the proof-of-principle prototype

## Status
Accepted (29 Nov 2026) · Applies to the **prototype** phase only · The "single local user" point is amended by [ADR 002](002-accounts-and-phased-security.md): the prototype has basic user accounts

## Context
The PRD leaves open whether analysis runs on the phone, on a server, or both. The first release gate is a prototype: hold detection and pose analysis on a small set of test videos, with tips judged accurate by experienced climbers. That gate tests *whether the analysis works*, not how it is delivered.

On-phone processing would mean choosing mobile pose models, dealing with iOS and Android builds, and working within phone compute and battery limits. None of that helps answer the prototype question, and all of it slows down changing the analysis.

## Decision
For the prototype, all processing runs on a **local server** (the developer's machine), and the user interacts through a **web interface** in a browser. The phone is used only as a camera; videos and wall photos are copied to the computer and uploaded through the browser.

- **Server:** Python, holds all analysis and plan logic, stores data on the local filesystem / a local database. Port read from `PORT` in `.env` (claimed: 8006 in the shared [port registry](../../../ports.md)).
- **Web interface:** shows the core flow (pick problem, upload video, review tips, view plan) in a desktop browser. It has no analysis logic.
- **Single local user:** no accounts or authentication in the prototype; the profile (wall type, equipment, injuries) is a single local record.
- Framework choices (web framework, pose model, frontend approach) are separate decisions.

Alternatives considered:
- *On-device processing:* matches the eventual mobile product and privacy model, but it's the most expensive way to iterate on the analysis. Rejected for now.
- *Cloud server:* closer to a possible production setup, but it adds hosting, upload, consent and security work with no benefit to the prototype gate. Rejected for now.

## Consequences
- **Easier:** fast iteration on detection and analysis in Python; heavy models and GPU use are available; videos never leave the machine, so the privacy requirements are met trivially for the prototype.
- **Harder / deferred:** guided in-camera filming (REQ-VID-001's filming frame) isn't possible in a browser upload, so filming guidance becomes written instructions plus a server-side quality check. Mobile UX, accessibility on phones and analysis speed on phones remain untested.
- **Risk:** analysis designed around desktop compute may be too heavy for phones later. Keep the analysis behind clear interfaces so where it runs can be revisited for the MVP with a new ADR, which would supersede this one.
- Accounts, consent-to-upload and remote deletion (F1.1, F8.2) are not built in the prototype.
