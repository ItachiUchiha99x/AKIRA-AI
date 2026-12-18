# AKIRA AI Audit Report

## Confirmed issues fixed

1. `frontend/src/lib/api.ts` contained an invalid regular-expression literal (`/\\/$/`), which caused TypeScript parser error TS1109. It is now `/\/$/`. This was a direct frontend build blocker.
2. The frontend health check requested `/health` from the Netlify origin instead of the configured backend origin. It now uses the same `VITE_API_BASE_URL` as the other API calls.
3. The frontend previously supported a `VITE_API_TOKEN`. Any `VITE_*` variable is embedded in public browser assets, so it must not contain a secret. The static token handling was removed. Do not enable `AKIRA_API_TOKEN` until a proper user-authentication flow exists.
4. The SSE client now handles final buffered events and reports malformed streaming data more clearly.
5. Added Vite client type declarations, pinned the Netlify Node major version to 22, and clarified deployment instructions.
6. Corrected the local backend startup command in the README to use `uvicorn backend.main:app` from the project root, matching the backend's relative imports.
7. Removed a README claim about a standalone `akira_ai.html` preview because that file is not present in the supplied archive. Clarified that Gemini chat is currently only a scaffold.

## Verification performed

- Python compileall: PASS
- Backend pytest: 4 passed
- TypeScript parser: the previous TS1109 error is gone.
- Full TypeScript check / Vite production build: NOT VERIFIED. npm dependency installation timed out in this environment, and React/Vite dependencies were not available locally.

## Required Netlify settings

- Base directory: `frontend`
- Build command: `npm run build`
- Publish directory: `dist`
- Environment variable: `VITE_API_BASE_URL` = the deployed backend origin, with no trailing slash.

Connect the source repository to Netlify to run the build. For manual drag-and-drop deployment, build locally first and upload only `frontend/dist`; Netlify Drop does not install npm dependencies or compile the source project.

## Known limitations

- The Gemini provider is not implemented for live chat.
- SQLite on an ephemeral hosting filesystem may lose data after restart/redeploy unless persistent storage is configured.
- Real OpenRouter and ElevenLabs requests require valid server-side credentials.
