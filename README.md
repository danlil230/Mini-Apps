# DanyaHub Archive — Red Edition 3.0

A lightweight, responsive personal archive with Russian, English and Spanish UI.

## What changed in 3.0
- Rebuilt layout for desktop, tablet and mobile with simpler responsive rules.
- Reworked snowfall: 16 lightweight CSS-animated flakes, GPU-friendly transforms, no continuous JavaScript animation loop, and automatic respect for reduced-motion preferences.
- Removed runtime Markdown/CDN dependencies. The guide is displayed as safe plain text, so a CDN outage cannot break the page.
- Improved catalog validation, URL encoding, sorting, empty/error states and safe local settings handling.
- Kept the developer panel, seven-click unlock, tile sorting, compact mode and catalog refresh.

## Catalog
The GitHub Actions build generates `archives.json` and `instructions.json` from the files on the current branch. Supported formats include ZIP, 7z, RAR, TAR, APK, XAPK, JAR, ISO and PDF.

## Deployment
A push to `main` starts the GitHub Pages build and deployment workflow. The build verifies the generated site payload before publishing.

## Preserved repository assets
The custom domain file (`CNAME`), original image and `ГАЙДЫ ОТ ДАНИ 2026.tar.gz` are retained.
