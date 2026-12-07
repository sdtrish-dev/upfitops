# UpfitOps Web

React + TypeScript + Vite + Tailwind + GSAP, deployed to Cloudflare Workers static assets.

```sh
npm install
npm run dev         # local dev server
npm run typecheck   # tsc
npm run lint        # oxlint
npm test            # vitest
npm run deploy      # build + wrangler deploy (needs `npx wrangler login` once; API URL from .env.production)
```
