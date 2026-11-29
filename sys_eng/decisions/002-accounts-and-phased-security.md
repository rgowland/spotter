# 002 — Account management from the start, security added in phases

## Status
Accepted (29 Nov 2026) · Amends [ADR 001](001-local-server-web-ui-for-prototype.md) on one point: the prototype has user accounts instead of a single local user

## Context
- The app is developed collaboratively and will be tried by several climbers (the prototype gate needs experienced climbers to judge the tips). Each person's walls, videos, analyses and plans must be kept separate, so accounts are needed from the first implementation.
- The data is sensitive. Videos show identifiable people. Pose keypoints describe how a person's body moves. Injury history is health data, which data-protection law such as UK/EU GDPR treats as special-category data.
- Full security (encryption, key management, hardened authentication) is expensive to build and slows down the prototype, whose job is to prove the analysis works. But if security is bolted on later with no preparation, it usually means a rewrite.

## Decision

### 1. Accounts are a requirement in every phase
Account management (create, log in/out, edit profile, delete account and all data, reset password) is part of the product: PRD requirements REQ-ACC-001 to REQ-ACC-005. Every piece of user data has an owner, and users can only see their own data.

### 2. Prototype: basic accounts, deliberately minimal security
The prototype implements:
- Username/email and password login. Passwords are hashed with a modern algorithm (Argon2), never stored or logged in plain text.
- A session cookie for the logged-in user.
- An `owner_id` on every user-data record, with access checked in one data-access layer (not scattered through routes).
- Media files stored per user; deleting an account deletes all of that user's files and records.

The prototype does **not** implement: encryption at rest, TLS, rate limiting, multi-factor authentication, email verification, audit logs or key management.

Because of this, the prototype **must only run on a trusted machine** (bound to localhost or a trusted private network), **never be exposed to the internet**, and **only hold data from consenting test climbers**.

### 3. Final product: data decrypted only temporarily, for analysis
Before the app holds real users' data or leaves a trusted machine, it must meet this target. A later ADR will design the details.
- **Encryption at rest** for videos, photos, keypoints, analyses, plans and profile data (especially injury history). Envelope encryption: each user's data is encrypted with a per-user data key, and that key is itself encrypted ("wrapped") by a master key held outside the application's data store (a key-management service, hardware module or OS keychain).
- **Temporary decryption for analysis only:** user data is decrypted only for the duration of a job that needs it, such as an analysis run. Plaintext lives in memory (or, if unavoidable, a short-lived, access-restricted temporary area), is wiped when the job ends, and is never written to persistent storage, caches or logs. Analysis results are encrypted before they're stored.
- **Encryption in transit:** TLS for every connection.
- **Hardened authentication:** rate limiting, optional multi-factor authentication, verified password reset, session expiry.
- **Audit logging** of access to user data, without logging the data itself.
- **Data-protection compliance:** a lawful basis and explicit consent for health data, retention limits, and data export and deletion on request.

### 4. Seams built into the prototype so security can be added without a rewrite
- **All media access goes through a `MediaStore` Protocol.** The prototype implementation reads and writes plain files; a later `EncryptedMediaStore` replaces it with no changes to callers.
- **Analysis gets its data through a scoped "decryption window"**, e.g. a context manager such as `with media_store.open_for_analysis(video_id) as video: ...`. In the prototype this just opens the file; in the final product it decrypts on entry and wipes on exit. Analysis code never handles file paths or keys directly.
- **Owner checks live in one data-access layer**, so access control and later audit logging have one place to go.
- **No user data in logs:** logs carry IDs only, from the first line of code.

## Alternatives considered
- *Single local user (ADR 001's original position):* simplest, but doesn't support several testers or collaborators and leaves no structure for separating data. Rejected.
- *Full security from the start:* the right end state, but it slows the prototype down without helping it pass its gate. Deferred to before real-user data, with seams built now.

## Consequences
- **Easier:** several testers can use one prototype server; deleting a user's data is straightforward; encryption can be added behind existing interfaces.
- **Harder:** every query and file access must be owner-scoped from the start, which adds a little work to every feature, and tests must cover access by the wrong user.
- **Risk:** the prototype's weak security could be mistaken for production-ready. The run-only-on-a-trusted-machine rule, and a banner or startup log warning in the app, reduce that risk.
- **Open:** where keys are managed and where analysis runs in production (device or server) are linked decisions, to be made together in a later ADR.
