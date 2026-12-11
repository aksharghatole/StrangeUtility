# Architecture

The active project is a static, script-free portal. `index.html` and `packages/ui/portal.css` are the user-facing launcher; `registry.json` records its three approved external destinations. Tests validate consistency and prevent local app copies or app-specific workflows from returning to main.

The Pages workflow checks out the immutable legacy commit `c88d87b2771553a0007cbde1cbc5faeee3b03268` in an isolated directory, builds its previously published static paths and validates the old offline assets before overlaying the new launcher. This is a compatibility deployment only, not a second development tree. Legacy paths remain available for bookmarks, local storage export and rollback. No backend deployments, Android builds or app feature CI run from main.
