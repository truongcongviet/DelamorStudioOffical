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
