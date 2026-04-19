# PLAN.md Template Reference

This file provides the exact template and real-world examples for PLAN.md files produced by the plan-agent.

---

## Blank Template

```markdown
# Plan: [Descriptive Name — e.g., "User Authentication Module"]

## Overview
[2-5 sentences. What this plan accomplishes, why it's needed, and what the end state looks like. Both the dev-agent and review-agent read this to understand the big picture.]

## Context

### Existing System
[For brownfield projects: describe the architecture, key modules, and how they relate. Reference specific files and paths. Omit for greenfield projects.]

### Tech Stack
- Language: [e.g., TypeScript 5.x]
- Framework: [e.g., Next.js 14 with App Router]
- Database: [e.g., PostgreSQL via Prisma]
- Testing: [e.g., Jest + React Testing Library]
- Build: [e.g., npm, Vite]

### Conventions
- [e.g., "API routes in `src/app/api/` following Next.js App Router conventions"]
- [e.g., "Database schema in `prisma/schema.prisma`, migrations via `npx prisma migrate`"]
- [e.g., "Components in `src/components/`, hooks in `src/hooks/`"]
- [e.g., "Tests colocated with source files as `*.test.ts(x)`"]

### References
- [e.g., `docs/api-spec.md` — REST API specification]
- [e.g., `docs/architecture.md` — System architecture diagram]
- [e.g., External API docs URL]

---

## Step 1: [Clear, Actionable Title]

**Goal:** [One sentence — what this step achieves toward the overall plan.]

### Requirements
- [Specific requirement 1 — e.g., "Create a `users` table with columns: id (UUID, PK), email (unique, not null), password_hash (not null), created_at, updated_at"]
- [Specific requirement 2]
- [Specific requirement 3]

### Implementation Notes
[Architectural guidance. E.g., "Use Prisma schema definition. Follow the existing pattern in `prisma/schema.prisma` for the `posts` table — same naming conventions, same timestamp approach. Run `npx prisma generate` after schema changes."]

### Files to Create/Modify
- `prisma/schema.prisma` — Add `User` model
- `prisma/migrations/` — Generate migration via `npx prisma migrate dev`

### Acceptance Criteria
- [ ] User model exists in Prisma schema with all required fields
- [ ] Migration runs cleanly (`npx prisma migrate dev` succeeds)
- [ ] Prisma client generates without errors (`npx prisma generate`)

### Dev-Agent Decisions
[Things the dev-agent can choose — e.g., "Exact UUID generation strategy (crypto.randomUUID vs nanoid)."]

---

## Step 2: [Next Step Title]

**Goal:** [One sentence.]

### Requirements
- ...

### Implementation Notes
...

### Files to Create/Modify
- ...

### Acceptance Criteria
- [ ] ...

### Dev-Agent Decisions
...
```

---

## Real-World Example: Adding Authentication to an Existing Next.js App

```markdown
# Plan: User Authentication

## Overview
Add email/password authentication to the existing Next.js application. Users should be able to sign up, log in, and log out. Protected routes should redirect unauthenticated users to the login page. This lays the groundwork for future features like role-based access and OAuth.

## Context

### Existing System
This is a Next.js 14 App Router application. The main app lives in `src/app/` with pages for a dashboard (`/dashboard`), settings (`/settings`), and a public landing page (`/`). There is currently no auth — all pages are publicly accessible. The app uses Prisma with PostgreSQL for data, Tailwind for styling, and server components by default with client components only where needed.

Key files:
- `src/app/layout.tsx` — Root layout (server component)
- `src/app/dashboard/page.tsx` — Dashboard page (currently public)
- `src/lib/db.ts` — Prisma client singleton
- `prisma/schema.prisma` — Current schema (has `Post` model, no `User`)
- `src/middleware.ts` — Does not exist yet

### Tech Stack
- Language: TypeScript 5.x
- Framework: Next.js 14 (App Router)
- Database: PostgreSQL via Prisma
- Styling: Tailwind CSS
- Testing: Jest + React Testing Library
- Build: npm

### Conventions
- Server components by default; add `"use client"` only when needed (useState, useEffect, browser APIs)
- Database operations through `src/lib/db.ts` Prisma singleton
- New pages go in `src/app/[route]/page.tsx`
- Shared components in `src/components/`
- Utility functions in `src/lib/`
- API routes in `src/app/api/[route]/route.ts`

### References
- Next.js Auth docs: https://nextjs.org/docs/authentication
- `docs/architecture.md` — System overview

---

## Step 1: Add User Data Model and Database Migration

**Goal:** Create the User model in Prisma and run the database migration to establish the foundation for auth.

### Requirements
- Add a `User` model to `prisma/schema.prisma` with fields: `id` (String, UUID, `@id @default(uuid())`), `email` (String, unique, not null), `passwordHash` (String, not null), `name` (String, optional), `createdAt` (DateTime, default now()), `updatedAt` (DateTime, `@updatedAt`)
- Generate and run the Prisma migration
- Ensure existing `Post` model and data are unaffected

### Implementation Notes
Follow the existing model conventions in `prisma/schema.prisma`. The `Post` model uses `@map("posts")` for table naming — use `@map("users")` for consistency. Use the existing `db.ts` singleton pattern for any seed data scripts.

### Files to Create/Modify
- `prisma/schema.prisma` — Add `User` model with `@@map("users")`
- `prisma/migrations/` — Auto-generated by `npx prisma migrate dev --name add-user-model`

### Acceptance Criteria
- [ ] `User` model exists in schema with all fields and correct types
- [ ] `npx prisma migrate dev --name add-user-model` runs without errors
- [ ] `npx prisma generate` succeeds
- [ ] Existing `Post` model and data remain intact

### Dev-Agent Decisions
- Whether to add a database index on `email` (recommended but not blocking)

---

## Step 2: Implement Password Hashing Utilities

**Goal:** Create reusable utility functions for hashing passwords and verifying password hashes.

### Requirements
- Create `src/lib/auth/password.ts` with two exported functions:
  - `hashPassword(password: string): Promise<string>` — hashes a plaintext password using bcrypt
  - `verifyPassword(password: string, hash: string): Promise<boolean>` — verifies a password against a hash
- Use `bcryptjs` package (pure JS, no native compilation issues)
- Add unit tests for both functions

### Implementation Notes
Install `bcryptjs` and `@types/bcryptjs`. Follow the pattern of other utility files in `src/lib/` (e.g., `src/lib/format.ts`). Tests should go in `src/lib/auth/password.test.ts`.

### Files to Create/Modify
- `src/lib/auth/password.ts` — New file: hash and verify functions
- `src/lib/auth/password.test.ts` — New file: unit tests
- `package.json` — Add `bcryptjs` and `@types/bcryptjs` dependencies

### Acceptance Criteria
- [ ] `hashPassword` returns a bcrypt hash string
- [ ] `verifyPassword` returns true for correct password, false for incorrect
- [ ] Unit tests pass (`npm test`)
- [ ] No plaintext passwords are logged or stored anywhere

### Dev-Agent Decisions
- Salt rounds (10 is standard, dev-agent may choose)
- Test edge cases to cover (empty string, very long password, etc.)

---

## Step 3: Create Auth API Routes (SignUp, Login, Logout)

**Goal:** Add API endpoints for user registration, login, and logout using Next.js API routes and JWT-based sessions.

### Requirements
- `POST /api/auth/signup` — Accepts `{ email, password, name? }`, validates input, hashes password, creates user, returns user object (without password hash)
- `POST /api/auth/login` — Accepts `{ email, password }`, verifies credentials, creates session (JWT in httpOnly cookie), returns user object
- `POST /api/auth/logout` — Clears session cookie
- Input validation: email format, password min 8 chars, return appropriate error messages (400 for validation, 401 for wrong credentials, 409 for duplicate email)
- Use `jose` library for JWT signing/verification (Edge-compatible, unlike `jsonwebtoken`)

### Implementation Notes
Install `jose` for JWT. Store a `JWT_SECRET` in `.env.local` (already gitignored). JWT should contain `{ userId, email }` with 7-day expiry. Set JWT as httpOnly, secure (in production), sameSite=lax cookie named `auth-token`.

Follow the existing API route pattern (if any exist in `src/app/api/`). If this is the first API route, create the directory structure.

After implementing, run the full test suite to verify no regressions in existing endpoints. The signup endpoint should correctly hash passwords using the utility from Step 2 and persist to the User model from Step 1 — write a test that verifies this full chain: signup → query DB → confirm hashed password stored, no plaintext.

### Files to Create/Modify
- `src/app/api/auth/signup/route.ts` — New: signup endpoint
- `src/app/api/auth/login/route.ts` — New: login endpoint
- `src/app/api/auth/logout/route.ts` — New: logout endpoint
- `src/lib/auth/session.ts` — New: JWT creation, verification, and cookie helpers
- `.env.local` — Add `JWT_SECRET` (generate a random value)
- `.env.example` — Add `JWT_SECRET=` for documentation
- `package.json` — Add `jose` dependency

### Acceptance Criteria
- [ ] Signup creates a user and returns user data (no password hash in response)
- [ ] Signup rejects duplicate emails with 409
- [ ] Signup validates email format and password length
- [ ] Login returns user data and sets auth cookie for valid credentials
- [ ] Login rejects wrong password with 401
- [ ] Logout clears the auth cookie
- [ ] All endpoints return proper error responses for malformed requests
- [ ] All existing tests still pass

### Dev-Agent Decisions
- Exact error message wording
- Whether to add rate limiting (not required for this step)

---

## Step 4: Add Route Protection Middleware

**Goal:** Create Next.js middleware that protects routes by checking for valid auth tokens, redirecting unauthenticated users to login.

### Requirements
- Create `src/middleware.ts` using Next.js middleware convention
- Protected routes: `/dashboard/*`, `/settings/*`
- Public routes: `/`, `/login`, `/signup`, `/api/auth/*`
- Unauthenticated users hitting protected routes → redirect to `/login?callbackUrl=<original-url>`
- After login, redirect to `callbackUrl` if present, otherwise `/dashboard`
- Valid JWT = user is authenticated; expired or missing JWT = unauthenticated

### Implementation Notes
Use the JWT verification helper from `src/lib/auth/session.ts` (created in Step 3). Next.js middleware runs on the Edge — make sure all imports are Edge-compatible. Use `NextResponse.redirect()` for redirects.

### Files to Create/Modify
- `src/middleware.ts` — New: route protection logic
- `src/app/login/page.tsx` — New: login page (can be minimal — form with email/password, submits to `/api/auth/login`, redirects on success)
- `src/app/signup/page.tsx` — New: signup page (similar pattern)

### Acceptance Criteria
- [ ] Accessing `/dashboard` without auth redirects to `/login?callbackUrl=/dashboard`
- [ ] Accessing `/dashboard` with valid auth shows the dashboard normally
- [ ] After login, user is redirected to the callback URL
- [ ] `/`, `/login`, `/signup`, `/api/auth/*` are accessible without auth
- [ ] Middleware does not block static assets or API routes other than protected ones

### Dev-Agent Decisions
- Login/signup page styling (follows existing app styling)
- Whether to add a shared form component or keep forms inline

---

## Step 5: Add Auth State to UI (User Menu, Logout Button)

**Goal:** Update the app's UI to reflect auth state — show user info, add logout button, conditionally show/hide navigation items.

### Requirements
- Update root layout (`src/app/layout.tsx`) or create a shared layout component that checks auth state
- Add a user menu in the header showing the user's email/name
- Add a logout button that calls `/api/auth/logout` and redirects to `/`
- Show "Login" / "Sign Up" links for unauthenticated users, hide for authenticated
- Show "Dashboard" link for authenticated users, hide for unauthenticated

### Implementation Notes
Create a client component for the auth-aware navigation since it needs to read cookies/client state. The current header is part of the root layout — extract it into a separate component (`src/components/Header.tsx`) if it isn't already. Use the session verification from `src/lib/auth/session.ts`.

This step may need both a server component approach (read cookies server-side) and a client component for the logout action. The dev-agent should choose the cleanest approach for the existing codebase.

### Files to Create/Modify
- `src/components/Header.tsx` — New or modify: auth-aware navigation
- `src/app/layout.tsx` — Update to include auth-aware header
- Any existing navigation component — Update to show/hide items based on auth state

### Acceptance Criteria
- [ ] Logged-in users see their name/email in the header
- [ ] Logout button works and redirects to landing page
- [ ] Login/Signup links are hidden when authenticated
- [ ] Dashboard/Settings links are hidden when unauthenticated
- [ ] Navigation updates correctly after login/logout without manual page refresh

### User Verification
Before moving on, manually verify the full auth flow:
1. Run `npm run dev` and open the app
2. Sign up with a test email → confirm redirect to dashboard → confirm header shows email
3. Log out → confirm redirect to landing page → confirm header shows Login/Sign Up links
4. Manually navigate to `/dashboard` → confirm redirect to `/login?callbackUrl=/dashboard`
5. Log in → confirm redirect to `/dashboard` → confirm header shows email and logout button
6. Refresh the page → confirm session persists (still logged in)
7. Open incognito window → try accessing `/dashboard` → confirm blocked
8. Try signing up with the same email again → confirm error message
9. Try logging in with wrong password → confirm error message

### Dev-Agent Decisions
- Whether to use server components with cookies() or a client-side auth context
- Exact header layout and styling details
```
