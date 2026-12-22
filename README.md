# Marvel Power Auction

Two-player Marvel draft game. Ten heroes hit the block, each champion bids from $100, and the higher average power wins.

Unofficial fan project. Not affiliated with Marvel.

## Stack

- Frontend: Next.js
- Backend: FastAPI
- Roster: 109 mixed MCU and comics characters with curated power ratings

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

## Deploy

- Frontend: Vercel, root directory `frontend`, with `NEXT_PUBLIC_API_URL` set to the Render API URL.
- Backend: Render web service from `render.yaml`, root directory `backend`.
- Set `CORS_ORIGINS` on Render to the Vercel site URL.

## Rules

- A balanced pack of 10 is drawn from the roster.
- Heroes appear one at a time. Both players lock a secret bid or pass.
- Highest bid wins and pays. Equal bids use a coin toss.
- If both pass, the toss winner takes the hero for free or assigns them to the rival.
- Each team holds five heroes. After one roster is full, a champion assigns each remaining card to the rival.
- Card power and tier stay hidden until the final verdict.
- Play on one device, or create a room code and share it. Two champions can join, plus up to three spectators.
- Both teams finish with five heroes. The higher average power wins. Abstract supreme beings such as the One-Above-All are excluded from the roster.
