# Light Map Frontend

React + TypeScript + Vite web application providing the GM control dashboard, interactive SVG schematic canvas, calibration wizards, and the `/player` tactical dashboard.

## Interface

- Package scripts (`[package.json:scripts]`):
  - `npm run dev`: Starts Vite development server (`vite`).
  - `npm run build`: Type-checks and builds production bundle (`tsc -b && vite build`).
  - `npm run lint`: Runs ESLint with zero-warning threshold (`eslint . --report-unused-disable-directives --max-warnings 0`).
  - `npm run format`: Formats files with Prettier (`prettier --write .`).
  - `npm run preview`: Serves the built bundle (`vite preview`).
  - `npm test` / `npm run test:watch`: Runs Vitest unit tests (`vitest run` / `vitest`).
- Build & test configuration:
  - Vite config (`[vite.config.ts:default]`): Enables `@vitejs/plugin-react` and production `build.sourcemap: true`.
  - Vitest config (`[vitest.config.ts:default]`): Merges `vite.config.ts` with `jsdom` environment, globals enabled, `./src/test/setup.ts`, and excludes `e2e/` and `dist/`.
  - Playwright config (`[playwright.config.ts:default]`): Configures Chromium E2E tests in `./e2e` against `http://127.0.0.1:${PORT || 5173}` with an auto-managed `npm run dev` webServer.

### Subpackages

| Subpackage | Interface Summary |
| --- | --- |
| [src](./src/README.md) | React application entrypoint (`main.tsx`, `App.tsx`) and all frontend modules (`apps`, `components`, `hooks`, `services`, `types`, `utils`). |

## Invariants

- Production builds enforce TypeScript project compilation (`tsc -b`) before Vite bundling (`[package.json:scripts]`).
- Vitest excludes `./e2e/**` so unit tests and Playwright E2E specs remain isolated (`[vitest.config.ts:default]`).
- In CI (`process.env.CI`), Playwright sets `forbidOnly: true`, `retries: 2`, `workers: 1`, and `reuseExistingServer: false` (`[playwright.config.ts:default]`).

## Side Effects

- Playwright E2E runs spawn `npm run dev -- --port ${PORT || 5173} --host 127.0.0.1` and emit an HTML test report (`[playwright.config.ts:default]`).

## Verification

```bash
cd frontend && npm test && npm run build
```

______________________________________________________________________

## React + TypeScript + Vite Notes

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Babel](https://babeljs.io/) (or [oxc](https://oxc.rs) when used in [rolldown-vite](https://vite.dev/guide/rolldown)) for Fast Refresh
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/) for Fast Refresh

### React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

### Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
]);
```

You can also install [eslint-plugin-react-x](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x';
import reactDom from 'eslint-plugin-react-dom';

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
]);
```
