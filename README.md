# DanyaHub Archive — Black Neon 4.0

A responsive personal archive with Russian, English and Spanish UI.

## 4.0 updates
- Black neon visual system with four persistent accent themes: blue, cyan, violet and green.
- First-visit boot screen waits for catalog and guide requests to settle.
- Straight vertical snowflakes, lightweight CSS animation and reduced-motion support.
- Connection demo has two explicit stages and does not reload the page or repeat the network request after the final click.
- Improved URL validation, safe text rendering, no-store catalog refresh and error messages.
- Preserves the developer panel, seven-click unlock, tile sorting and compact mode.

## Catalog
GitHub Actions generates `archives.json` and `instructions.json` from the current branch. Supported formats include ZIP, 7z, RAR, TAR, APK, XAPK, JAR, ISO and PDF.

## Deployment
A push to `main` triggers GitHub Pages build and deployment. The build checks that all required site assets and generated JSON files exist before upload.

## Preserved assets
The custom domain file (`CNAME`), original image and `ГАЙДЫ ОТ ДАНИ 2026.tar.gz` are retained.
