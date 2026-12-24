# Marvel Power Auction

Two-player Marvel draft game. Ten heroes hit the block, each champion bids from $100, then the five drafted heroes battle with power as health.

Unofficial fan project. Not affiliated with Marvel.

## Stack

- Frontend: Next.js
- Backend: FastAPI
- Roster: 164 mixed MCU and comics characters with curated power ratings

## Run locally

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The API defaults to `http://localhost:8000`.

Google sign-in needs `NEXT_PUBLIC_GOOGLE_CLIENT_ID` in `frontend/.env.local` and `GOOGLE_CLIENT_ID` on the API. Add `http://localhost:3000` as an authorized JavaScript origin. The ghost allowlist defaults to `GHOST_EMAILS=aditiya236choudhary@gmail.com`.

Google Analytics loads through Google Tag Manager container `GTM-P33CJXHH`, which sends to the existing GA4 property. Override it with `NEXT_PUBLIC_GTM_ID` if needed.

## Deploy

- Frontend: Vercel, root directory `frontend`, with `NEXT_PUBLIC_API_URL` set to the Render API URL.
- Backend: Render web service from `render.yaml`, root directory `backend`.
- Set `CORS_ORIGINS` on Render to the Vercel site URL.
- Hall ranks persist in Render Postgres through `DATABASE_URL`, so deploys and idle restarts keep wins and losses.

## Rules

- A balanced pack of 10 is drawn from the roster.
- Heroes appear one at a time. Champion One opens odd cards; Champion Two opens even cards. The opener has 15 seconds to bid at least $1, or Skip.
- After every raise, the other champion has 5 seconds to bid strictly higher, or Skip. Highest live bid takes the hero and pays.
- If the opener skips or misses, the rival may take that hero for $0 or also Skip. If both skip, the hero is discarded and replaced.
- Each champion starts with 2 skips. Each draft win adds 1 skip.
- Each team holds five heroes. After one roster is full, the remaining cards fly to the rival one by one.
- Card power, tier, and hidden forms stay sealed until the battle.
- After both teams finish with five heroes, they fight one by one. Health equals power, and a hero at 0 stays out.
- The battle winner takes the match. A both win is recorded when that champion also drafted the higher average power.
- Sign in with Google to keep a profile, wins, both wins, and leaderboard rank.
- Hall rank uses battle wins, then both wins, then average selected power.
- Play on one device, or create a room code and share it. Two champions can join, plus up to three spectators.
- Abstract supreme beings such as the One-Above-All are excluded from the roster.
