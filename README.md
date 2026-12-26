# Delamor.studio website

Static website (plain HTML, CSS and JavaScript, no build step).

## Deploy on Vercel

1. In Vercel, click **Add New → Project** and import this GitHub repository.
2. Framework preset: **Other**. Build command: leave empty. Output directory: leave empty (the root).
3. Click **Deploy**.

Pages are routed with the address hash: `#films`, `#film-<id>`, `#workshop`, `#studio`.

## Files

- `index.html`: the whole site.
- `data.js`: the list of films (title, logline, look, length, date, lines, keyframes, cast).
- `films/<id>/`: poster, preview clip, full film, keyframes, cast sheets and wipe images for each film.
- `reel.mp4`: the home-page showreel.

## Instagram sync (automatic new films and view counts)

`.github/workflows/instagram-sync.yml` runs `scripts/sync_instagram.py` every 6 hours (or by hand from the Actions tab).
It downloads new Reels into `films/ig-<id>/`, writes `ig-data.js` with their titles, dates and view counts,
commits, and Vercel redeploys by itself.

Setup, once:
1. The Instagram account must be a Professional account (Creator or Business).
2. In developers.facebook.com create an app, add the product **Instagram** (API setup with Instagram login),
   add the account as a tester, and generate a long-lived access token with `instagram_business_basic`
   (and `instagram_business_manage_insights` for views).
3. In this GitHub repository: Settings → Secrets and variables → Actions → New repository secret,
   name `IG_TOKEN`, value the token. (`IG_USER_ID` is not needed with an Instagram Login token.)
4. Actions tab → Instagram sync → Run workflow, to test it.

The token lasts about 60 days: make a new one and update `IG_TOKEN` before it expires.
For films already on the site, put the Instagram post code in `ig-links.json` so their views are counted
and they are not added twice. Manual numbers in `views.js` are used where Instagram gives none.
