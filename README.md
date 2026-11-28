# VVON website (coded rebuild)

A static rebuild of https://www.vvon.in. It uses the GetLayers reference design and VVON's existing content, updated to the final content-correction brief.
**Nothing has been deployed.** The live Wix site is unchanged.

## Preview locally
```
npm run dev
```
Then open http://localhost:3000. No `npm install` is needed: the server has zero dependencies. Use `PORT=4000 npm run dev` to change the port.

| Command | What it does |
|---|---|
| `npm run dev` / `npm start` | Start the local site (clean URLs, `/blank` → `/blog` redirect, 404 page) |
| `npm run build` | Regenerate the pages after editing `build.py`, and write the deploy folder `dist/` (needs Python 3 only, no packages) |
| `npm run build:dev` | Build, then start the server |
| `npm run preview` | Serve `dist/`: the exact files Vercel deploys |

## Deploying to Vercel
`vercel.json` sets everything: build command `python3 build.py`, output directory `dist`, no framework preset. The build uses only the Python standard library, so nothing needs installing. `dist/` contains only public files. `build.py`, `content/`, `_source-images/` and these notes are not published. `.vercelignore` also keeps `_source-images/` out of the upload.

## Edit content
All page text lives in `build.py` (one shared layout for header, footer, SEO and structured data). After editing, run:
```
python build.py
```
Blog article bodies are in `content/post1.html` and `content/post2.html`.

## URLs (same as the live Wix site)
| URL | Page |
|---|---|
| `/` | Home |
| `/services` | Services: 8 A–Z solution categories, plus the original 8 services as "Specialised offerings" (original anchors kept) |
| `/about-us` | About Us |
| `/get-a-quote` | Get a Quote / Contact |
| `/blog` | Blog listing (primary) |
| `/blank` | Duplicate blog page → 301 to `/blog` (`_redirects`, `vercel.json`, `.htaccess`, plus a meta-refresh fallback) |
| `/post/transform-your-living-space-5-effortless-diy-projects-for-a-living-room-makeover` | Article (unchanged URL) |
| `/post/sustainable-interior-design-a-complete-guide-for-eco-friendly-living-in-2025` | Article (unchanged URL) |

## Before going live
1. **Form backend.** Wix handled form submissions, and a static host can't. Add a form service in `assets/js/config.js` (Web3Forms or Formspree examples are in the file). Until then, forms validate and then open the visitor's email app, pre-filled and addressed to vvondm@gmail.com.
2. **Concept renders.** Images marked "Concept render" are AI-generated. Replace them with real VVON project photos when available: same file names, 800 px and 1600 px WebP.
3. **Client confirmations** (phone numbers, address, LinkedIn): see the report in the conversation, or the list below.
4. **Pointing vvon.in at this site** replaces the Wix site. Do this only after approval.

## Do not deploy
`_source-images/` holds the full-size originals and render masters (55 MB). The site never references it, so exclude it from deployment.

## Open client confirmations
- Official phone numbers (+91 95142 51222, +91 80988 22220) are set in `PHONES` in `build.py`. No WhatsApp link is configured yet; confirm which number uses WhatsApp before adding one.
- **House Address:** the brief asks to keep a "previously provided" house address, but none was ever provided to this project. Add its lines to `HOUSE_ADDRESS_LINES` in `build.py` and rebuild. The House Address section then appears in the footer and on the Get a Quote page. Until then it stays hidden.
- **Google Maps links** for Head Office (Keeranatham Road, 641035) and Warehouse (Chinnavedampatti, 641049) are not added yet. Add them only after the client sends verified map pins.
- Structured data lists one business only, at the Head Office address. The Warehouse and House Address are not added as separate business locations.
- The live site's LinkedIn link pointed to Wix's own company page (a template leftover), so it was left out. Provide VVON's LinkedIn URL if one exists.
- `/blank` is treated as a duplicate of `/blog`. Confirm before the redirect goes live.
- The "BETTER / SHRIHARI" testimonial was removed. Restore it only if confirmed genuine.
