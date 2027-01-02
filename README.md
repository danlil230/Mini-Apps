# DanyaHub Archive — Phoenix 5.0

DanyaHub is a static multi-platform download catalog with documentation and SHA-256 metadata.

## Phoenix 5.0
- Complete visual redesign with Blue, Cyan, Violet and Green themes.
- Responsive home page, download center and documentation section.
- Branded Phoenix Cloud announcement panel.
- Platform and file-format filters, search and SHA-256 copy control.
- Catalog generation calculates SHA-256 for each archive.
- Defensive loading, request timeout, schema validation and reduced-motion support.

## Adding application packages
Place files under downloads/ using this structure:

    downloads/<application>/<version>/<platform>/<archive>.zip

Supported platform labels: android, windows, linux and macos. Add a README.md beside each platform's packages describing purpose, requirements, installation and supported architectures (for example arm64-v8a / armeabi-v7a or x64 / x86). The catalog detects platform/version and calculates SHA-256 automatically. Do not upload secrets, private keys, tokens or user data.

## SHA-256 verification
Windows PowerShell: Get-FileHash .\\App.zip -Algorithm SHA256
Linux: sha256sum App.zip
macOS: shasum -a 256 App.zip

Compare the resulting 64-character hexadecimal string with the catalog value. A mismatch means the file should not be used until downloaded again and checked.

## Hosting and GitHub limits
GitHub is not unlimited. Ordinary Git repositories have per-file and repository-size constraints. For larger binary packages, attach ZIP files to GitHub Releases instead of committing them to the source tree. GitHub Pages serves the static website; GitHub Releases is the preferred distribution channel for larger versioned packages. Review current GitHub documentation before planning large releases.

## Deployment
Pushes to main trigger catalog generation, validation and GitHub Pages deployment. The site uses generated archives.json and instructions.json.

## Preserved files
The existing CNAME, original image and ГАЙДЫ ОТ ДАНИ 2026.tar.gz are retained.
