# DanyaHub Archive — Red Edition 2.0

A responsive personal file library with Russian, English and Spanish interface.

## Features
- Language switcher with 🇷🇺 🇬🇧 🇪🇸 flag buttons.
- Responsive layout for desktop, tablet and mobile.
- Search, file-type filters, archive statistics and direct downloads.
- GitHub Actions automatically generates the catalog and packages a preview artifact.

## Add files
Place supported archives and installers anywhere in the repository. Supported formats: ZIP, 7Z, RAR, TAR, TAR.GZ, GZ, TGZ, BZ2, XZ, APK, XAPK, JAR, ISO and PDF.

## Preview build
Push to `red-edition-preview` to run the GitHub Actions workflow. The workflow generates `archives.json` and `instructions.json`, then uploads a downloadable preview artifact. It does not publish to the live GitHub Pages site.

The repository's existing image and guide archive are intentionally retained.