# Developer guide: LibreChat look and feel

How the LibreChat demo is branded for the agency it runs for (today: the FDA), and how to change it. Everything lives in `branding/`. LibreChat still runs from its official, unmodified image (AGENTS.md §3).

Checked against LibreChat **v0.8.9**, the version pinned in `docker-compose.yml`. Recheck it when you upgrade (see [Upgrading LibreChat](#upgrading-librechat)).

## What is customized

| What | Where it shows | File |
|---|---|---|
| Sidebar, menus, dialogs, login page: navy, with white text | Everywhere outside the chat area | `APP_COLORS` in `agent/librechat_config.py` (written to `interface.theme`) |
| Primary buttons and borders | Login button, send button, borders | `APP_COLORS` (dominant and accent colors) |
| Chat area: white, with dark text | Chat and new-chat pages (messages, tables, the message box, the bar above) | `CHAT_COLORS` in `agent/librechat_config.py`, copied into `branding/theme.css` |
| Code boxes: light blue, with dark code text | Code in answers (for example the SQL the agent ran) | `CHAT_COLORS` (`rgb-surface-code`, `rgb-syntax-*`) |
| Links and focus rings in answers | Links in answers, the focused message box | `CHAT_COLORS` (dominant color) |
| Login-page logo | Top of the login page | `branding/logo.svg` (white version of the logo, for the navy background) |
| Agent icon | Model menu, new-chat screen, next to each answer | `branding/icon.svg` (the logo on a white circle) |
| Application title | Browser tab, login page | `APP_TITLE` in `docker-compose.yml` |
| Welcome text | New-chat screen | `customWelcome` in `agent/librechat_config.py` |

The FDA palette (the comment above `APP_COLORS` repeats it):

| Role | Share | Color | Used for |
|---|---|---|---|
| Dominant | 60% | `#007cba` | Primary buttons, links and focus rings; pale tints of it for your own messages, table headers and cards |
| Secondary | 30% | `#222c67` | Sidebar, menus, dialogs, login page |
| Accent | 8% | `#a0a0a3` | Borders |
| (chat area) | | `#ffffff` | The page behind messages, so answers, tables and code are easy to read |
| (code boxes) | | `#9196b3` | The secondary navy lightened 50% toward white |

Text is white on the navy areas and near-black (`#212529`) in the chat area. Every syntax color in code boxes has at least 4.5:1 contrast on `#9196b3`. The brand look is the same in LibreChat's light and dark modes. The two **high-contrast** modes (the half-circle button on the login page and in Settings) are deliberately left as LibreChat ships them, for accessibility.

## How it works

**Colors.** LibreChat v0.8.9 has a supported color theme, `interface.theme` in `librechat.yaml`. `agent/librechat_config.py` writes it from `APP_COLORS`, the same palette for light and dark mode. LibreChat validates it at startup, serves it in `/api/config`, and applies it as inline CSS variables on the page's `<html>` element.

A theme has one value per color for the whole app, but our app has two looks: navy with white text, and a white chat area with dark text. So the theme carries the navy look, and `branding/theme.css` repaints the chat area. LibreChat writes **every** theme color on `<html>` (the ones we name, ones it derives from ours, and its stock palette for the rest), so the chat-area block must set every color that differs there, not only the obvious ones. That is `CHAT_COLORS`, 70 colors, all named explicitly so that light and dark mode look the same. `tests/test_librechat.py` checks that `theme.css` matches it.

**Logo, icon and the chat-area stylesheet.** LibreChat has no setting for a logo, so:

1. `docker-compose.yml` mounts `./branding` read-only into the `librechat` container at `/opt/glassbox/branding`. It also replaces the container's command with `sh /opt/glassbox/branding/apply.sh`.
2. On every start, `branding/apply.sh`:
   - copies `logo.svg` over LibreChat's own `assets/logo.svg`;
   - copies `icon.svg` to `assets/glassbox-icon.svg` and `theme.css` to `assets/glassbox-theme.css`;
   - adds `<link rel="stylesheet" href="assets/glassbox-theme.css?v=<hash>">` to `index.html`, just before `</head>`;
   - runs the image's normal command, `npm run backend`.
3. LibreChat reads `index.html` once, at startup, and serves every page from that copy. The stylesheet's rules are on the chat area's `<main>`, an element inside `<html>`, so they win over the theme's values there.
4. The Glass Box FDA model spec's `iconURL` (`SPEC_ICON_URL` in `agent/librechat_config.py`) points at `/assets/glassbox-icon.svg`.

Details that matter:
- The copies go into the container's own writable layer, never into the image. `apply.sh` always edits a pristine backup (`index.html.orig`), so restarts don't stack up links.
- The `?v=<hash>` changes whenever `theme.css` changes, so browsers fetch the new stylesheet instead of keeping a cached one.
- `start.sh` restarts a running LibreChat when it rewrites `librechat.yaml` with different content. After changing only `branding/`, run `docker compose restart librechat`.

## Making changes

### Change a color

Colors are `"R G B"` strings with spaces and no commas: `#007cba` is `"0 124 186"`. One way to convert: `printf '%d %d %d\n' 0x00 0x7c 0xba`. LibreChat rejects hex, and one bad value makes it drop the whole theme (the tests catch this).

- **Outside the chat area** (sidebar, menus, dialogs, login page, buttons): edit `APP_COLORS` in `agent/librechat_config.py`, then run `./start.sh`. It rewrites `librechat.yaml` and restarts LibreChat.
- **Inside the chat area:** edit `CHAT_COLORS`, then paste the output of this into the block in `branding/theme.css`, and run `docker compose restart librechat`:

  ```bash
  docker compose run --rm --no-deps jupyter python -c \
    "from agent.librechat_config import chat_area_css; print(chat_area_css())"
  ```

  If you add a color to `APP_COLORS`, check whether the chat area needs a different value for it, and add it to `CHAT_COLORS` too.

Reload the page afterwards. There is no need to clear the browser cache for the stylesheet.

Keep text readable: aim for a contrast ratio of at least 4.5:1 between text and its background (WCAG AA). Check with any WCAG contrast checker.
- White on `#007cba` (the buttons) is about 4.6:1, so don't make the dominant color any lighter.
- The code-box color is a mid-tone, which is the hardest background for colored text. If you change `rgb-surface-code`, recheck the `rgb-syntax-*` colors next to it; they were darkened just enough to pass on `#9196b3`.

**The chat area is a separate block.** The block in `theme.css`, `html:not(.high-contrast) main:has(#prompt-textarea)`, applies only inside the chat page's main area, the one that contains the message box. It doesn't affect the sidebar, menus, dialogs or the login page, which also uses a `<main>` but has no message box. Menus and dialogs opened from the chat are drawn outside that `<main>`, so they stay navy.

### Change the logo or agent icon

- **Login page:** replace `branding/logo.svg`. It appears about 40 px tall on the secondary (navy) background, so use a light or reversed version of the logo. Any aspect ratio works.
- **Agent icon:** replace `branding/icon.svg`. LibreChat shows it small (about 20 px) and crops it to a circle, so use a square image with the mark centered and some padding. The current file is the logo path, centered in a 540 × 540 `viewBox` on a white circle.
- Restart LibreChat as above.
- Browsers cache images for up to 2 days (LibreChat's `STATIC_CACHE_MAX_AGE`), so force-reload (Ctrl+Shift+R) to see a new logo right away.

The browser-tab icons (favicons) are still LibreChat's. To brand them too, add `favicon-16x16.png`, `favicon-32x32.png` and `apple-touch-icon-180x180.png` to `branding/`, and copy each one over the file of the same name in `$dist/assets/` in `apply.sh`. LibreChat's offline cache can keep showing the old icon to earlier visitors for a while.

SVG is preferred. A PNG works too: keep the file names `logo.svg` and `icon.svg` (or update `apply.sh`, `SPEC_ICON_URL` and the test). LibreChat serves these files to every visitor, so use only plain image files from a trusted source. An SVG must not contain scripts or links to outside resources.

### Change other parts of the interface

Every color in LibreChat's interface comes from a theme token, and each token `rgb-<name>` becomes the CSS variable `--<name>`. To restyle something not covered yet:

1. In the browser, right-click the element and choose **Inspect**. Its classes name the variables it uses. For example, `bg-surface-composer` uses `--surface-composer` (token `rgb-surface-composer`), and `text-text-secondary` uses `--text-secondary`.
2. Add the token to `APP_COLORS`, `CHAT_COLORS` or both, as above.

v0.8.9 has about 170 tokens, with a role for most surfaces: for example `rgb-surface-sidebar`, `rgb-surface-composer` (the message box), `rgb-surface-user-message`, `rgb-table-header-fill`, `rgb-surface-code-inline` and `rgb-button-primary`. To list them, and the appearance settings (corner radii, fonts, shadows) a theme can also set:

```bash
docker compose exec librechat grep -o "'rgb-[a-z0-9-]*'" /app/packages/data-provider/src/theme.ts
```

LibreChat's theme documentation describes the format. To see what LibreChat makes of a palette, including the colors it derives, run its own resolver in the image: `resolveTheme` and `describeResolvedTheme` from `librechat-data-provider`.

### Rebrand for a different agency

Replace the two SVGs, the colors in `APP_COLORS` and `CHAT_COLORS` (and paste the new chat block into `theme.css`). Then update `APP_TITLE` in `docker-compose.yml`, plus the spec label, description and welcome text in `agent/librechat_config.py` if they name the agency. Restart, and check the screens below.

## Checking a change

Look at these screens in both light and dark mode. Switch with the sun/moon button on the login page, or in Settings → General → Theme.
- **Login page:** the logo is visible, typed text in the fields is readable, and the button is on brand.
- **New-chat screen:** the agent icon, the conversation starters and the message box.
- **A conversation:** an answer with a table and a code block (text, table and code readable on the white chat area), and the `ask_user_question` form for an ambiguous question.
- **Open menus:** the model menu (click **Glass Box FDA**), the account menu and Settings.

Then select high contrast and confirm it still looks like stock LibreChat (pure black or white).

The automated checks are in `tests/test_librechat.py`:
- `test_branding_files_are_where_apply_sh_copies_them` (offline) checks that every branding file exists, that `apply.sh` copies it where the configuration expects it, and that the spec uses the icon.
- `test_theme_colors_are_valid_tokens` and `test_theme_is_the_app_palette_in_both_modes` (offline) check every color is a well-formed `rgb-` token with an `"R G B"` value, and that light and dark mode use the same palette.
- `test_theme_css_paints_the_chat_area_with_chat_colors` (offline) checks that the block in `theme.css` is exactly `CHAT_COLORS`.
- `test_live_branding_is_the_branding_files` (needs the stack) checks that LibreChat links the stylesheet and serves exactly the current files in `branding/`. If it fails, restart LibreChat.
- `test_live_theme_is_served` (needs the stack) checks that LibreChat accepted the whole theme: it serves it in `/api/config` unchanged.

```bash
docker compose exec jupyter pytest tests/test_librechat.py
```

## Upgrading LibreChat

`interface.theme` is a supported, validated setting. What still depends on LibreChat internals: the `assets/logo.svg` path, the `</head>` tag in `index.html`, the `#prompt-textarea` id, and which tokens differ inside the chat area. After changing the image tag:

1. Update `CONFIG_VERSION` in `agent/librechat_config.py` to the version the new image ships with: `docker compose exec librechat grep -n "CONFIG_VERSION = " /app/packages/data-provider/src/config.ts`.
2. Run `./start.sh`, then `pytest tests/test_librechat.py`. Check the LibreChat log (`docker compose logs librechat`) for `Ignoring interface.theme` (the whole theme was dropped) and `names tokens this version ignores` (some tokens were dropped).
3. Go through [Checking a change](#checking-a-change). New tokens appear between versions; a part of the chat area that turns navy usually means one to add to `CHAT_COLORS`.
4. Check that the image's command is still `npm run backend`: `docker image inspect <image> --format '{{json .Config.Cmd}}'`. `apply.sh` ends by running it.
5. A new version may migrate LibreChat's MongoDB data on first start, so going back to the old image can need a fresh `mongodata` volume (see `docs/librechat-0.8.9-upgrade-plan.md`, rollback).
