# Build tools

How the season page, the app and the Excel workbook stay in sync.

The season page on claude.ai is the source. Read it first, because lesson notes saved on the page live only there. Save its content (without the outer doctype/head wrapper) as `page.html`.

1. After editing the page: `python3 tools/embed.py page.html`, then publish it to the season page.
2. Rebuild the app: `node tools/build-app.js page.html .` (needs Playwright), then commit and push. The app is public, so the build empties the lesson notes (`NOTES`): they stay on the season page only.
3. Rebuild the workbook:
   - `node tools/extract.js page.html data.json`
   - `python3 tools/make.py Columbus_Solo_and_Ensemble_2026.xlsx data.json` (needs openpyxl)

`Columbus_Solo_and_Ensemble_2026.xlsx` here is the latest built copy.
