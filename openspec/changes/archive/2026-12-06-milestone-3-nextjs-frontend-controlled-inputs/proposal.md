## Why

Milestones 1–2 deliver a tested FastAPI recovery boundary and LangGraph conversation harness, but operators still cannot walk the demo journey in a browser. Milestone 3 adds the mobile-banking-style Next.js UI with backend-driven challenge forms so chat stays advisory while OTP, identity answers, and PIN-reset authorization remain server-authoritative. Before wiring live chat for demos, the backend LLM env must also align with the operator-pinned NVIDIA NIM primary and Gemini fallback models (placeholders in `.env.example`; secrets only in local `.env`).

## What Changes

- Add a Next.js + TypeScript `frontend/` app with chat history, conversation API integration, and backend-driven status/error/loading UX.
- Add dedicated OTP and challenge-specific controlled inputs (DOB, registered name, last transaction amount, NID, passport) selected from backend challenge descriptors — never from model inventiveness.
- Add Zod client-side usability validation; treat NID/passport as strings; keep backend as the security validator.
- Add challenge progress indicator and a simulated PIN reset screen gated solely on backend authorization.
- Add Vitest + React Testing Library component tests and API-client integration tests for the UI scenarios in the blueprint.
- Sync backend LLM configuration for operator demo models: NVIDIA NIM (OpenAI-compatible) as primary and Gemini as distinct fallback; document placeholders in `.env.example` and keep `fake` as the default for CI.
- Extend the LLM provider abstraction to resolve `LLM_MODEL` / `LLM_MODEL_FALLBACKS` (and related keys) without changing security boundaries.
- Update `blueprint.md` as needed for frontend structure, CORS/local run notes, and the pinned LLM model inventory.
- Enable FastAPI CORS for the local frontend origin so the browser can call recovery and conversation APIs.

## Capabilities

### New Capabilities
- `frontend-recovery-ui`: Mobile-banking-style PIN recovery UI — chat, OTP/challenge controlled inputs, progress/status, simulated PIN reset screen, and frontend tests — with backend remaining the only authority for verification and authorization.

### Modified Capabilities
- `llm-provider`: Support NVIDIA NIM (OpenAI-compatible) and Gemini providers with an explicit primary model plus a distinct fallback model chain; keep `fake` for offline/CI; never treat model choice as a security decision.

## Impact

- **New code:** `frontend/` (Next.js App Router, components under the blueprint layout, `lib/api.ts` / `schemas.ts` / `types.ts`, Vitest setup).
- **Backend:** CORS middleware; Settings / `.env.example` for `GEMINI_API_KEY`, `NVIDIA_NIM_API_KEY`, `NVIDIA_NIM_API_BASE`, `LLM_MODEL`, `LLM_MODEL_FALLBACKS`; provider factory updates for NIM + Gemini + fallback chain. No change to recovery security semantics.
- **Docs:** `blueprint.md` Milestone 3 / stack / env notes; root or frontend README run instructions as needed during apply.
- **Dependencies:** Next.js, React, Zod, Vitest, Testing Library on the frontend; Gemini/NIM SDK or OpenAI-compatible clients as required for provider adapters.
- **Security:** Never commit real API keys; `.env.example` uses empty placeholders only. Frontend must not trust local state for authorization or challenge selection.
- **Out of scope:** Milestone 4 guardrails/evals, real OTP/PIN/banking integrations, multi-agent/RAG.
