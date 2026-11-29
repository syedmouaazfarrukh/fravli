# Fravli marketing

Independent Next.js website for the local developer preview. The gateway serves these routes at `/`; studio links leave this app and open `/studio/new` on the same origin. This app has no dependency on the review API or model availability.

```sh
npm ci
npm run build
npm run typecheck
npm run start -- --port 18739
```

Port 18739 is for isolated marketing checks only. The complete application uses the root Compose gateway. The Docker build context is `apps/marketing`; its standalone runtime listens on port 3000 as UID 1001. `/health` reports the marketing process state.

The landing-page image is a labelled design concept from `documents/assets/fravli-studio-concept.png`, not a live review screenshot. All supporting UI is HTML/CSS. The original vector mark in `public/fravli-mark.svg` follows the project’s concept direction. There are no external fonts, analytics scripts or customer media in this build.

## Verification

`npm ci`, production build and TypeScript checks pass. Browser smoke checks covered all public routes, real internal navigation, studio CTA destinations, image loading, 320/390/768px overflow, 1440px layout and the health response. Screenshots were visually inspected; the local test server was stopped afterwards. Cross-application routing and Docker behavior are verified with the complete stack separately.

## 🔌 Connections needed

| Connection | Purpose | Verification enabled |
|---|---|---|
| Root gateway and studio | Serve the two applications under one origin | Studio CTA, refresh and framework asset routing |
| Live review profile and evaluation data | Real analysis remains separately configured | Provider processing and measured findings; no marketing accuracy claims yet |
| Chosen GCP project/domain | No public deployment exists | HTTPS and hosted navigation |
