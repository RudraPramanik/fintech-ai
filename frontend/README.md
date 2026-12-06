# PIN Reset Harness — Frontend (Milestone 3)

Next.js mobile-banking style UI for the PIN recovery demo. Chat is guidance only; OTP and identity answers use dedicated controlled inputs. The simulated PIN reset screen appears only when the backend reports `authorization_issued`.

## Setup

```bash
cd frontend
copy .env.example .env.local   # Windows
npm install
npm run dev
```

Open http://localhost:3000

`NEXT_PUBLIC_API_BASE_URL` must point at the FastAPI backend (default `http://127.0.0.1:8000`). No LLM API keys belong in the frontend.

## Scripts

| Command | Purpose |
|---------|---------|
| `npm run dev` | Next.js dev server |
| `npm test` | Vitest + React Testing Library |
| `npm run build` | Production build |

## Backend pairing

1. Run the backend with CORS allowing `http://localhost:3000` (`CORS_ORIGINS` in `backend/.env`).
2. Keep `LLM_PROVIDER=fake` for offline demos, or configure NVIDIA NIM / Gemini keys in **backend** `.env` only.
3. Use demo customers `cust-001` … `cust-003`. With `DEMO_EXPOSE_OTP=true`, the UI shows the demo OTP from `/start`.

## Security boundary

- Frontend validation (Zod) is usability only.
- Challenge type and authorization come from backend responses.
- Local “claim authorized” cannot unlock the PIN reset demo.
