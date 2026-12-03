# Contributing

Create a branch from `main` and keep related changes together. Run the checks in the [README](README.md#development) before opening a pull request. Describe the behavior you changed and how you verified it. Include a screenshot for visual changes and identify any Raspberry Pi or Spotify checks that still need hardware or credentials.

## Commit messages

Use `type(scope): short imperative summary` for new commits. Include a body when the change needs context or migration instructions.

| Type | Use | Example |
| --- | --- | --- |
| `feat` | Add user-facing behavior | `feat(weather): accept a fixed forecast location` |
| `fix` | Correct existing behavior | `fix(spotify): clear the previous track when playback stops` |
| `refactor` | Reorganize code | `refactor(ui): share weather data between panels` |
| `docs` | Change documentation | `docs: document dashboard setup` |
| `test` | Add or update tests | `test(ui): cover shutdown during a refresh` |
| `ci` | Change automated checks | `ci: run dashboard tests offscreen` |
| `chore` | Maintain project tooling or files | `chore: ignore local Spotify credentials` |
