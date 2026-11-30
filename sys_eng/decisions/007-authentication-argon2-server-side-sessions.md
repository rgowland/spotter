# 007 — Email and password login, Argon2 hashing, server-side sessions

## Status
Accepted (29 Nov 2026) · Stage 1 kickoff · Builds on [ADR 002](002-accounts-and-phased-security.md)

## Context
Stage 1 adds accounts (REQ-ACC-001–004). ADR 002 sets the prototype's security level: basic but sound accounts, on a trusted machine only, with seams for hardening later. Decisions needed: what users log in with, how passwords are stored, and how a logged-in session is tracked.

## Decision
- **Login identifier: email address and password.** Emails are stored lower-cased and are unique. The prototype never sends email; a forgotten password is reset by the admin (`scripts/manage.py reset-password`). Email is what the final product's self-service reset (REQ-ACC-005) needs.
- **Password hashing: Argon2id via `pwdlib`** (`PasswordHash.recommended()`). Passwords must be 8–256 characters. Plain-text passwords are never stored or logged. When a login email doesn't exist, a dummy hash is still verified so response time doesn't reveal which emails are registered.
- **Server-side sessions.** Logging in creates a random token (`secrets.token_urlsafe`); the browser gets it in an `HttpOnly`, `SameSite=Lax` cookie, and the database stores only its SHA-256 hash with the owner and an expiry (`SESSION_DAYS`, default 14). Each request looks the hash up; expired or unknown tokens count as logged out.
  - Logging out deletes that session. Resetting a password or deleting an account deletes **all** of the user's sessions.
  - The cookie's `Secure` flag comes from `SECURE_COOKIES` (off on localhost, on once TLS exists).
- **No `SECRET_KEY` is needed** for sessions, because nothing is signed.

Alternatives considered:
- *Username instead of email:* collects less data, but blocks email-based reset later. Rejected.
- *Signed session cookie (Starlette `SessionMiddleware`):* less code, but sessions can't be revoked individually, so "log out everywhere" after a password reset is impossible. Rejected.
- *JWTs:* suited to separate API clients, not a server-rendered app; revocation is awkward. Rejected for now (the mobile apps in stage 10 may need tokens; revisit then).

## Consequences
- **Easier:** sessions can be revoked; deleting an account or resetting a password logs the user out everywhere; no signing secret to manage.
- **Harder:** one database lookup per request (cheap on SQLite at prototype scale); expired sessions need cleaning up (done on lookup).
- **Deferred to stage 9 (production security):** CSRF tokens on forms (the prototype relies on `SameSite=Lax` cookies and running on localhost), rate limiting, account lockout, email verification, multi-factor authentication, and TLS with `SECURE_COOKIES=true`.
