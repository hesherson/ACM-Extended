# ACM-Extended
A massive overhaul to ACM.

## Current version

**Development build** · v1.3.3 (B416)

**Steam Workshop release** · v1.3.2 (B415) on both main and dev.

For the latest published changes, see the [main Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3749759934) or the [dev Workshop changelog](https://steamcommunity.com/sharedfiles/filedetails/changelog/3800798331).

## Branches and release builds

- The version compiled from this GitHub branch is defined in [script_version.hpp](addons/main/script_version.hpp). On `main`, standard ACE dragging and carrying are available.
- `dev` retains the experimental drag handle for `hemtt dev` or `hemtt launch` testing. Its build/release packages exclude the handle too.

Run these commands in PowerShell from your repository folder:

```powershell
git switch main
if ($LASTEXITCODE -ne 0) { throw 'Could not switch to main.' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed.' }
hemtt release
if ($LASTEXITCODE -ne 0) { throw 'HEMTT release failed.' }
```

## Release builds and experimental actions

`hemtt release` and `hemtt build` exclude Attach Drag Handle and Release Drag Handle, including when run from `dev`. The build hook removes the patient interactions, self interaction, medical menu rows and startup call before packaging. A release build fails if one of those entry points escapes filtering.

The experimental implementation remains on `dev`. Use `hemtt dev` or `hemtt launch` on that branch to test it. Standard ACE dragging and carrying remain available in release builds.

After rebuilding, replace the installed mod with the new release output and restart Arma.

## Patch notes

- [Changelog for this source branch](CHANGELOG.md)
- [Discord posts and detailed patch records](docs/patch-notes/README.md)
