# Third-Party Licenses (`web/`)

Verified against `web/package-lock.json` on `feat/m7-ui-polish` (Audit ID `14`).

## Production Runtime Dependencies (`dev: false`)

All 16 production packages resolved with `dev: false` are licensed **MIT** (`@base-ui/react`, `clsx`, `react`, `react-dom`, `tailwind-merge`, and transitive runtime deps). Zero non-allowlist licenses are shipped in `web/dist/`.

## Reviewed Dev / Build / Test-Only Exceptions (`dev: true`)

These packages run strictly during local linting, typechecking, CSS compilation, or test execution and are never bundled into `web/dist/` (verified with `rg -i "caniuse-lite|lru-cache" web/dist`):

| License | Packages | Role | Clearance rationale |
| --- | --- | --- | --- |
| `ISC` | `lru-cache`, `semver`, `minimatch`, `picocolors`, `glob-parent`, `flatted`, `electron-to-chromium`, `isexe`, `saxes` (14 lock entries) | ESLint, Vitest, jsdom, css-color chains | OSI-approved, MIT-equivalent permissive license; dev/test only. |
| `CC-BY-4.0` | `caniuse-lite` | Build-time browserslist lookup via Tailwind CSS | Permissive attribution license; browser tables are not copied into built JS/CSS. |
| `MIT-0` | `@csstools/color-helpers` | jsdom CSS test helper | Public-domain-equivalent permissive license; test only. |
| `MPL-2.0` | `lightningcss` + platform binaries (12 lock entries) | Build-time CSS minifier via `@tailwindcss/vite` | Unmodified build tool invoked externally; not linked into shipped assets. |
| `Python-2.0` | `argparse` | ESLint `js-yaml` CLI parser | OSI-approved permissive license; dev only. |
