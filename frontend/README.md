# Frontend — Documentation

This document describes the `frontend` folder layout, setup, scripts, and key implementation details for the Vite + React (TypeScript) application derived from the Material Kit template. It covers how to run the app locally, the most important files and directories, customizations we made, and pointers for further work.

**Quick links**
- App root: [frontend/](frontend/)
- Entry: [frontend/index.html](frontend/index.html)
- Source: [frontend/src/](frontend/src/)
- Dev server port: `3039` (see `frontend/vite.config.ts`)

**Quick start**

Install dependencies and start the dev server:

```bash
cd frontend
npm install
npm run dev -- --host
```

Build for production and preview:

```bash
npm run build
npm run start
```

Notes:
- We use `npm` (not yarn) for package management in this workspace.
- Vite dev server runs on port `3039` by default.

**NPM scripts** (from `frontend/package.json`)
- `dev` — start Vite dev server
- `start` — run Vite preview on build output
- `build` — TypeScript type-check then `vite build`
- `fm:check` / `fm:fix` — prettier checks/fixes
- `fix:all` — runs `fm:fix` (used to include ESLint previously; ESLint removed)

Project notes / decisions
- ESLint was removed from the frontend to avoid live linting blocks during development. The ESLint config file (`eslint.config.mjs`) was deleted and ESLint devDependencies removed from `package.json`.
- The GitHub floating action button was removed from the app wrapper for branding.
- OAuth/social IconButtons were removed from the Sign In and Sign Up views.
- A `SignUp` page and a `SignUpView` component were added mirroring the existing `SignIn` UI.
- Role selection (Learner/Instructor) was added as a full-width `select` field in both SignIn and SignUp forms.

Folder structure and important files

- frontend/
  - index.html — HTML entry
  - package.json — npm scripts and dependencies
  - vite.config.ts — Vite configuration (server port, preview settings)
  - public/ — static assets (favicon, images, icons)
  - src/
    - main.tsx — React entry; mounts the app and router
    - app.tsx — App wrapper, providers, theme, and global layout (GitHub FAB removed)
    - config-global.ts — app-wide configuration (app name, other constants)
    - global.css — global styles
    - routes/
      - hooks/ — `useRouter`, `use-pathname` helpers
      - sections.tsx — application route definitions (includes `sign-in` and `sign-up` routes)
    - layouts/
      - auth/ — `AuthLayout` wrapper for auth pages
      - dashboard/ — main app layout for authenticated areas
    - sections/
      - auth/
        - index.ts — re-exports for auth views
        - sign-in-view.tsx — Sign in UI (email, password, role select, forgot link)
        - sign-up-view.tsx — Sign up UI (name, email, password, confirm, role select)
      - ... (other UI sections like blog, overview, product, user)
    - pages/
      - sign-in.tsx — page wrapper that renders `SignInView`
      - sign-up.tsx — page wrapper that renders `SignUpView`
      - dashboard.tsx, blog.tsx, products.tsx, page-not-found.tsx, etc.
    - theme/ — MUI theme provider and tokens
    - components/ — shared reusable components (Iconify, chart helpers, logo, etc.)
    - _mock/ — mock data used by the template

Key implementation details

- Routing: Routes are defined in [frontend/src/routes/sections.tsx](frontend/src/routes/sections.tsx). `SignIn` and `SignUp` pages are registered here using React.lazy and are wrapped with `AuthLayout`.
- Auth layout: `frontend/src/layouts/auth/layout.tsx` provides the container used by auth pages for consistent spacing and background.
- Theme: The theme is provided from `frontend/src/theme/theme-provider.tsx` (see `src/theme/` for tokens and component overrides).
- Forms: `SignInView` and `SignUpView` live under `frontend/src/sections/auth` and are implemented using MUI `TextField` and `Button`. The role selector is a `TextField` with `select` and `MenuItem` children to align it with other inputs.
- Navigation helpers: Use `useRouter` from `frontend/src/routes/hooks/use-router.ts` to programmatically navigate (used to wire SignIn -> SignUp and vice versa).

Customization checklist and next steps

- Hook up API endpoints:
  - Implement sign-in and sign-up API calls in `frontend/src/services/auth` (create if missing).
  - On successful sign-up/sign-in, persist JWT or session and redirect by role (learner -> learner dashboard, instructor -> instructor dashboard).
- Validation & UX:
  - Add client-side validation for email, password strength, and password confirmation.
  - Show loading states and error messages from the backend.
- Access control:
  - Add protected routes for dashboard sections; use role to gate instructor-only pages.
- Replace `_mock` with real API data or adapters.

Developer tips
- To run the dev server on a different port, update `PORT` in `frontend/vite.config.ts`.
- To re-enable ESLint later, restore `eslint.config.mjs` and re-add devDependencies in `package.json`, then run `npm install`.

Where to look for further changes
- Sign-in logic: [frontend/src/sections/auth/sign-in-view.tsx](frontend/src/sections/auth/sign-in-view.tsx)
- Sign-up logic: [frontend/src/sections/auth/sign-up-view.tsx](frontend/src/sections/auth/sign-up-view.tsx)
- App bootstrap: [frontend/src/main.tsx](frontend/src/main.tsx) and [frontend/src/app.tsx](frontend/src/app.tsx)
- Routes: [frontend/src/routes/sections.tsx](frontend/src/routes/sections.tsx)

If you'd like, I can:
- Expand this README with component-level docs (props and usage for shared components)
- Add API service scaffolding for auth endpoints and show example integration
- Re-enable ESLint with a minimal config instead of the full template config

---
Generated by the dev agent on request — tell me which of the next steps above you want me to take.
