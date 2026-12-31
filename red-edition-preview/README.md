# DanyaHub Archive — Red Edition

Static multilingual archive portal for GitHub Pages.

## Features
- Russian, English and Spanish UI with interactive flag buttons.
- Fixed, non-scrolling home screen; separate Archives and Instructions pages.
- Hamburger navigation and archive search/filter.
- GitHub Actions automatically builds `archives.json` and `instructions.json`.
- Root `README.md` is displayed on the Instructions page.

## Add files
Put archives in this repository. Supported: ZIP, 7Z, RAR, TAR, GZ, TGZ, BZ2, XZ, APK, XAPK, JAR and ISO. Push changes; GitHub Actions refreshes the catalog.

## Publish
1. Upload these files to the repository root.
2. Settings → Actions → General → Workflow permissions → Read and write permissions.
3. Settings → Pages → Deploy from a branch → `main` → `/ (root)`.
4. Push a commit or run the workflow manually.

No GitHub API token is needed in the website. GitHub Actions uses its built-in `GITHUB_TOKEN` permission. The repository must be public for anonymous downloads. Large files may require Git LFS or external release storage.