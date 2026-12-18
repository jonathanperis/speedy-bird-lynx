# Third-party notices

Speedy Bird's original source code (`src/`, `scripts/`, `android/`, `ios/`,
`docs/`) and generated artwork/audio (`assets/`, produced by
`scripts/generate-assets.py`) are licensed under the MIT License; see `LICENSE`.
Third-party packages and fonts retain their own license terms.

## Historical ancestry

- Gameplay is inspired by original *Flappy Bird* by Dong Nguyen.
- Early repository git history included an earlier Canvas recreation by
  [noanonoa/flappy-bird](https://github.com/noanonoa/flappy-bird), which has
  no license file. The application was subsequently rewritten in ReactLynx and
  TypeScript; no upstream code or assets remain in the current source tree.

## Website fonts (`docs/`)

The documentation website bundles three self-hosted typefaces from
[Fontsource](https://fontsource.org/). Each is licensed under the **SIL Open
Font License 1.1** and used unmodified. Their license texts are published under
`docs/public/licenses/fonts/`:

| Typeface | Package | License |
|---|---|---|
| Atkinson Hyperlegible Next | `@fontsource/atkinson-hyperlegible-next` | SIL Open Font License 1.1 |
| Barlow Condensed | `@fontsource/barlow-condensed` | SIL Open Font License 1.1 |
| JetBrains Mono | `@fontsource/jetbrains-mono` | SIL Open Font License 1.1 |

## Key runtime dependencies

| Package | License |
|---|---|
| `@lynx-js/lynx-core`, `@lynx-js/react`, `@lynx-js/web-core`, `@lynx-js/web-elements` | Apache-2.0 |
| `astro`, `@astrojs/sitemap`, `ultrahtml` | MIT |
