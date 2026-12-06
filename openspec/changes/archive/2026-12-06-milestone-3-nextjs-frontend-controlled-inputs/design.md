## Context

Milestones 1–2 are archived and implemented under `backend/`: FastAPI recovery APIs, PostgreSQL persistence, LangGraph harness, `FakeLLMProvider` + `OpenAIProvider`, and conversation route `POST /api/pin-recovery/{session_id}/conversation`. There is no `frontend/` tree yet. See `proposal.md` for why Milestone 3 + LLM env sync are in scope now.

Operator-provided demo model inventory (values belong in local `.env`, not committed examples):

| Role | Model id (logical) | Credentials / base |
| --- | --- | --- |
| Primary | `nvidia_nim/nvidia/nemotron-3-super-120b-a12b` | `NVIDIA_NIM_API_KEY`, `NVIDIA_NIM_API_BASE=https://integrate.api.nvidia.com/v1` |
| Fallback | `gemini/gemini-2.5-flash` | `GEMINI_API_KEY` |
| CI/default | fake provider | none |

Constraints: backend remains sole authn/authz authority; expected answers never enter LLM context; challenge answers and OTP stay on verification routes; frontend state is never trusted for authorization.

## Goals / Non-Goals

**Goals:**
- Ship a Next.js App Router UI that completes the full demo journey against existing APIs.
- Keep challenge UI selection descriptor-driven; chat advisory only.
- Align Settings / provider factory / `.env.example` with NIM primary + Gemini fallback while preserving `fake` for tests.
- Document CORS and local run paths; sync `blueprint.md` where M3/env notes drift.

**Non-Goals:**
- Milestone 4 eval runner, Langfuse production suite, or expanding adversarial datasets.
- Real OTP delivery, real PIN capture/HSM, or production hardening beyond demo CORS.
- Redesigning recovery-policy semantics (lockout, required challenges, auto-authorization).
- Streaming WebSocket chat.

## Decisions

### 1. Apply order: LLM env sync first, then frontend
- **Choice:** During implementation, update backend Settings, `.env.example` placeholders, and provider adapters (NIM + Gemini + fallback chain) before building UI features that depend on live conversation demos. Keep pytest on `fake`.
- **Why:** User asked to sync env before starting the M3 UI work; live chat demos need working providers.
- **Alternatives:** Frontend-only first — rejected because operator env sync would lag and confuse local demos.

### 2. Model id convention and provider resolution
- **Choice:** Support prefixed model ids such as `nvidia_nim/<model>` and `gemini/<model>` in `LLM_MODEL` / `LLM_MODEL_FALLBACKS` (comma-separated fallbacks). Parse prefix → provider adapter; strip prefix for the vendor model name. Keep `LLM_PROVIDER=fake|openai|nvidia_nim|gemini` for explicit mode; when model prefixes are present, prefer prefix-based routing for the attempt chain. Retain existing `openai` adapter for compatibility.
- **Why:** Matches operator pin format in the provided env snippet and keeps a distinct fallback required.
- **Alternatives:** Single `LLM_PROVIDER` only without per-model prefixes — weaker for mixed NIM→Gemini failover. LiteLLM dependency — deferred; small custom factory is enough for a learning demo.

### 3. NVIDIA NIM via OpenAI-compatible client
- **Choice:** Implement NIM as OpenAI SDK (or httpx) against `NVIDIA_NIM_API_BASE` with `NVIDIA_NIM_API_KEY`, structured JSON where supported; on unsupported structured-output modes, request JSON and validate with Pydantic `ConversationDecision` (same malformed-output path as today).
- **Why:** NIM integrate API is OpenAI-compatible; reuses existing adapter patterns.
- **Alternatives:** Vendor-specific NIM SDK only — unnecessary duplication.

### 4. Gemini adapter
- **Choice:** Add a Gemini provider adapter using the Google GenAI / Gemini API with `GEMINI_API_KEY`, enforcing timeout/retries and `ConversationDecision` validation. Use it when primary or a fallback entry resolves to `gemini/...`.
- **Why:** Operator-pinned distinct fallback after Super 120B.
- **Alternatives:** Route Gemini through a generic OpenAI-compatible proxy — not assumed available.

### 5. Fallback semantics
- **Choice:** On `ProviderError` / timeout for an attempt, try the next model in `[LLM_MODEL] + LLM_MODEL_FALLBACKS`. Do not fallback on `MalformedOutputError` from a successful HTTP response that failed schema (treat as reject/safe fallback for that turn, or one bounded retry of same model only — match existing M2 malformed behavior). After chain exhaustion, return configured `LLM_FALLBACK_MESSAGE` with `fallback=true` and no security mutations.
- **Why:** Spec requires distinct model fallback without turning failures into auth decisions.
- **Alternatives:** Immediate safe message without cross-provider fallback — rejected; operator explicitly requires Super + Gemini failover.

### 6. Secrets handling
- **Choice:** `.env.example` documents keys with empty values (and comments naming the operator-pinned model ids). Real keys live only in gitignored `backend/.env`. Never copy live keys from chat into committed files during apply.
- **Why:** Attached example content contained live-looking secrets; committed examples must stay safe.
- **Alternatives:** Commit demo keys — rejected.

### 7. Frontend stack and layout
- **Choice:** Create `frontend/` with Next.js (App Router) + TypeScript, Zod, Vitest + React Testing Library. Follow blueprint component tree (`ChatWindow`, `ChatMessage`, `ChallengeInput`, `inputs/*`, `VerificationStatus`, `PinResetDemo`, `lib/api|schemas|types`). Mobile-first responsive banking-demo visual design (accessible forms, clear primary actions); avoid turning the first viewport into a dense dashboard.
- **Why:** Matches blueprint Milestone 3 structure and learning stack.
- **Alternatives:** Vite SPA only — rejected; blueprint specifies Next.js. Server Actions calling DB — rejected; all security stays on FastAPI.

### 8. API client and session UX state
- **Choice:** Typed `lib/api.ts` wrapping existing endpoints (`start`, `otp/verify`, `challenge`, `answer`, `status`, `authorize-demo`, `conversation`). Hold `session_id` and last `SessionStatusResponse` in client state (React state/context). After every mutating call, refresh from backend status (or response payload fields) rather than inventing progress. Ignore any client-only `verified`/`authorized` flags when rendering the PIN reset gate — key only off `authorization_issued` (and token presence when using authorize-demo).
- **Why:** Preserves server authority; matches M1/M2 response contracts.
- **Alternatives:** Optimistic local challenge advancement — rejected.

### 9. Controlled inputs mapping
- **Choice:** Map backend `challenge_type` → component via a single map (as in blueprint). DOB uses segmented or explicitly formatted `DD/MM/YY` input rather than assuming `input[type=date]` locale display. Amount filters non-numeric (aside from decimal separator). NID/passport are string fields.
- **Why:** Blueprint §7 constraints.
- **Alternatives:** One generic text box for all challenges — rejected; loses demo learning value.

### 10. CORS and local composition
- **Choice:** Add FastAPI CORSMiddleware allowing configured origins (default `http://localhost:3000`). Frontend `NEXT_PUBLIC_API_BASE_URL` points at the FastAPI origin. Document `docker-compose` / concurrent run in README or blueprint notes during apply.
- **Why:** Browser cannot call API without CORS.
- **Alternatives:** Next.js rewrite proxy only — acceptable supplement, but CORS on API remains useful for direct calls/tests.

### 11. Testing
- **Choice:** Vitest + RTL for components (empty submit, amount letter rejection, challenge map rendering, PIN reset gate). Mock `fetch`/api module for integration-style UI tests. Keep backend pytest green; add focused backend tests for provider routing/fallback with fakes (no live NIM/Gemini in CI).
- **Why:** Blueprint M3 test list + CI stability.
- **Alternatives:** Playwright E2E as M3 gate — optional later; not required if component+api-client tests cover scenarios.

### 12. Blueprint updates during apply
- **Choice:** Update `blueprint.md` only where needed: confirm frontend tree, note NIM/Gemini env inventory (no secrets), note CORS/local frontend run, keep milestone boundary “M3 only.”
- **Why:** User authorized blueprint edits for project consistency.

## Risks / Trade-offs

- **[Risk] Live NIM/Gemini flakiness or schema incompat** → Mitigation: keep `fake` default; structured-output fallback to JSON+Pydantic; safe message after chain exhaustion.
- **[Risk] Accidental commit of API keys** → Mitigation: empty `.env.example`; verify `.gitignore` covers `.env`; never paste live keys into docs.
- **[Risk] Frontend races double-submit answers** → Mitigation: disable submit while in-flight; always send backend `challenge_id`.
- **[Risk] Users confuse chat with verification** → Mitigation: visual separation of chat vs controlled forms; copy stating answers go in dedicated fields.
- **[Trade-off] Custom multi-provider factory vs LiteLLM** → Prefer small explicit adapters for teaching clarity.
- **[Trade-off] Next.js SSR vs purely client demo** → Use client components for interactive recovery flow; no server-side secret mirroring of expected answers.

## Migration Plan

1. Sync backend env Settings + `.env.example` placeholders; implement NIM/Gemini/fallback; add provider unit tests with fakes.
2. Enable CORS; confirm conversation + recovery APIs reachable from browser origin.
3. Scaffold `frontend/`; implement api client, chat, OTP/challenge inputs, progress, PIN reset demo.
4. Add Vitest coverage for UI scenarios; run frontend tests + full backend pytest.
5. Sync `blueprint.md` / run docs; demo walkthrough on fake provider (and optional live keys locally).

Rollback: revert the change branch; frontend is additive. Provider fallback is config-gated; setting `LLM_PROVIDER=fake` restores prior CI behavior.

## Open Questions

- Exact Gemini SDK package pin (`google-genai` vs existing google packages) can be chosen at apply time against current Context7/docs without changing specs.
- Whether Next.js rewrites are added in addition to CORS can be decided during apply; behavior remains “browser talks to FastAPI securely via configured base URL.”
