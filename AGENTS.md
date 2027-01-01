# PiBot – Agent Instructions

Instructions and context for AI agents working on this project.

## Code style

- **Indentation**: 2 spaces
- **Naming**: camelCase for variables/functions, PascalCase for classes
- **Linting/formatting**: Ruff (line length 120). Typical dev loop: `uv run ruff check --fix .`, then `uv run ruff format .`; for a no-fix pass use `uv run ruff check .`
- **Docstrings**: Pydocstyle (D) is enabled; exclude `*/__init__.py` from ruff

## Project structure

- Package root: `src/pibot/`. Entry point: `__main__.py`; core logic in `bot.py`, `guild_settings/`, `errors.py`.
- **Cogs**: Add new features as packages under `cogs/<feature>/` (`config.py`, `cog.py`, `__init__.py`); they are loaded in `bot.py`.
- **Runtime config**: Environment-driven bot options are in `pibot/config.py` (`PIBOT_*` env vars); `Bot` receives `BotConfig()` from the entry point.
- **Guild settings**: Per-guild configuration is stored in MongoDB (`discord.settings`) and cached in Valkey (`PIBOT_VALKEY_URI`) for fast reads across replicas. Each feature defines a `SettingsGroup` subclass in `cogs/<feature>/config.py`, uses `FeatureSettingsMixin` for `/<feature> settings view|set|reset`, and reads/writes via `bot.guildSettings`. Only non-default fields are persisted to Mongo.

## Build & publish

Release artifacts:

1. **Docker image → Docker Hub and GHCR**
   - Build: `docker build -t pibot:local .` (local test) or use buildx for multi-arch.
   - Publish: `docker buildx build --platform linux/amd64,linux/arm64 --push -t tobiasgoetz/pibot .` (Docker Hub; after `docker login`). On release, the same image is also pushed to `ghcr.io/<owner-lowercase>/pibot` (GitHub lowercases `github.repository` for the tag; e.g. `ghcr.io/tobiasgoetz/pibot`).
   - Consumers: `docker run --env-file .env tobiasgoetz/pibot` or `docker run --env-file .env ghcr.io/<owner-lowercase>/pibot:<tag>`.

2. **Python package → PyPI**
   - Build: `uv build` (uses `uv_build` backend per `pyproject.toml`).
   - Publish: `uv publish` (requires PyPI credentials/token).
   - Consumers install with `pip install pibot` or `uv add pibot` and run with `pibot`.

3. **Helm chart → GHCR (OCI)**
   - Chart lives in `charts/pibot/`; version is aligned with the app (combined versioning).
   - On release, `helm push` publishes to `oci://ghcr.io/<owner-lowercase>/helm-charts` (see `.github/workflows/helm-publish.yml`).
   - Install: `helm install <release-name> oci://ghcr.io/<owner-lowercase>/helm-charts/pibot --version <version>` (credentials via `secretRef.name`; non-secrets under `pibot:` in `charts/pibot/values.yaml`, rendered as `PIBOT_*` env vars). In-cluster Valkey is enabled by default (upstream subchart; generates a password Secret and injects authenticated `PIBOT_VALKEY_URI`; set `valkey.enabled=false` for external). Use `helm registry login ghcr.io` when the registry requires authentication.

Do not conflate Docker and PyPI; Helm chart publish runs on the same release and uses the app version from `pyproject.toml`.

Releases are automated with **Release Please**: [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) on `main` produce a Release PR (version bump in `pyproject.toml` only; no CHANGELOG.md). Merging that PR creates the tag, GitHub Release (with release notes), and triggers Docker Hub + GHCR (image), PyPI, and Helm chart (GHCR) publish. No direct push to `main` is required.

## Commands

| Task | Command |
|------|---------|
| Install deps | `uv sync` |
| Run bot | `uv run pibot` |
| Local Valkey (Compose) | `docker compose up -d valkey` |
| Lint (fix auto-fixable) | `uv run ruff check --fix .` |
| Lint (report only) | `uv run ruff check .` |
| Format | `uv run ruff format .` |
| Type check | `uv run ty check` (add `--fix` to apply fixes) |
| Regenerate API docs | `uv run --group docs sphinx-apidoc -f -o docs/source src/pibot` |
| Build HTML docs (strict) | `uv run --group docs sphinx-build -T -n -W -b html docs docs/_build/html` |
| Build package (sdist/wheel) | `uv build` |
| Publish to PyPI | `uv publish` |
| Docker build (local tag) | `docker build -t pibot:local .` |
| Docker run (local tag) | `docker run --env-file .env pibot:local` |
| Docker run (GHCR image) | `docker run --env-file .env ghcr.io/<owner-lowercase>/pibot:<tag>` |
| Docker publish (multi-arch; manual) | Via release; local: `docker buildx build --platform linux/amd64,linux/arm64 --push -t tobiasgoetz/pibot .` (also tags `ghcr.io/<owner-lowercase>/pibot`) |
| Helm install (chart from GHCR OCI) | `helm install <release-name> oci://ghcr.io/<owner-lowercase>/helm-charts/pibot --version <version>` |

Ruff/`ty` config: `[tool.ruff]` and dev dependency group in `pyproject.toml`.

## Docs

Every change must check whether documentation is affected and update it when relevant.

- If packages or modules were added, removed, or renamed, regenerate API docs (`sphinx-apidoc`). Do not hand-edit those generated `docs/source/*.rst` pages.
- If public APIs, docstrings, config, env vars, or user-facing setup changed, update the matching narrative docs (`README.md`, `.env.example`, and this file). Helm chart docs should stay independent of app credential key names and point at the README environment table.
- After docs-relevant changes, verify the strict HTML build succeeds.

## Commits

Agents must write every commit message and PR title to the [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/) specification. Release Please uses these messages for version bumps.

- Format: `<type>[optional scope][!]: <description>`
- `feat` → minor, `fix` → patch; other types (`docs`, `refactor`, `chore`, …) still use the same format
- Breaking changes: append `!` before the colon and/or add a `BREAKING CHANGE:` footer → major
- Description: imperative, no trailing period

## Environment

- Config via `.env` or Helm (`secretRef.name` for credentials, `pibot:` in `charts/pibot/values.yaml` for non-secrets); see `.env.example`. All env vars use the `PIBOT_` prefix.
- Requires `PIBOT_DISCORD_TOKEN`, `PIBOT_MONGODB_URI`, `PIBOT_VALKEY_URI`, and bot-level feature credentials (`PIBOT_SUMMARIZE_GATEWAY_*`, `PIBOT_TRANSLATIONS_DEEPL_API_KEY`). Per-guild feature options (prefix, limits, `enabled`, etc.) are configured via `/<feature> settings` slash commands (e.g. `/summarize settings set`, `/general settings view`). See `pibot/config.py`.

## Conventions

- Prefer `uv run` for all Python/tool invocations in this repo.
- For active development, run with `uv run pibot`. Docker and PyPI are publish targets, not for day-to-day dev.
- Entry point is `pibot:run` (see `pyproject.toml`).
