# Render Keep-Alive Bot — Free Tier Setup

Keeps your SocietyNotice app awake using only free pieces:
1. This bot — a free Render **Web Service** that pings your app every 10 min.
2. A free external uptime checker — pings *this bot* every 10 min, so the
   bot itself doesn't fall asleep. (Its own internal loop doesn't count
   as inbound traffic, so it needs this too.)

## Files
- `app.py` — Flask app with a background thread that pings your target
  URL(s) on a timer. Routes: `/` (info), `/health` (for the external
  pinger to hit), `/status` (last ping results, for your own checking).
- `requirements.txt` — Flask + gunicorn.
- `render.yaml` — Render Blueprint config (free plan, web service).

## Step 1 — Push to GitHub (from VS Code)
1. Open this folder in VS Code.
2. Terminal: `git init`, `git add .`, `git commit -m "Add free keepalive bot"`.
3. Create an empty repo on GitHub, then:
   `git remote add origin https://github.com/<you>/<repo>.git`
   `git branch -M main`
   `git push -u origin main`
   (Or use VS Code's Source Control panel → Publish Branch.)

## Step 2 — Edit render.yaml before/after pushing
Replace the placeholder in `KEEPALIVE_URLS` with your real SocietyNotice
URL — ideally a lightweight `/health` route on that app rather than the
homepage. Multiple apps: comma-separate them.

## Step 3 — Deploy on Render (free plan)
1. dashboard.render.com → **New > Blueprint** → connect the repo.
2. Render detects `render.yaml`, shows a free Web Service — click Apply.
3. Wait for the build to finish. Note the service's public URL, e.g.
   `https://societynotice-keepalive.onrender.com`.

## Step 4 — Set up the external pinger (the piece that keeps THIS bot awake)
Pick one, both are free:

**Option A: UptimeRobot**
1. Sign up at uptimerobot.com (free plan).
2. Add New Monitor → HTTP(s) → URL: `https://societynotice-keepalive.onrender.com/health`
3. Monitoring interval: 5 minutes (free plan minimum).
4. Save. UptimeRobot will now hit your bot every 5 min, which keeps it awake.

**Option B: cron-job.org**
1. Sign up at cron-job.org (free).
2. Create a cronjob → URL: same `/health` link as above → schedule every 10 min.
3. Save and enable it.

## Step 5 — Verify the chain
- Check UptimeRobot/cron-job.org dashboard: should show "up"/200 responses.
- Visit `https://societynotice-keepalive.onrender.com/status` in a browser
  to see the bot's own last ping results against your SocietyNotice app.
- Your SocietyNotice app's Render logs should show regular incoming
  requests roughly every 10 minutes, and it should never show a
  "waking up from sleep" cold-start delay again.

## Notes
- Free Render web services still get ~750 hours/month total across all
  your free services combined — two lightweight services (your app +
  this bot) easily fit within that.
- If you ever upgrade either service to a paid plan, it won't sleep and
  you can retire this whole setup.
