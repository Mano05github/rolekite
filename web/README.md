# Meridian career workspace

The live React and TypeScript workspace is in `src/live/`. The production bundle runs on the same origin as the FastAPI backend. Start the complete application with `./start.ps1` from the repository root.

For client development, start the backend on port 4180, then run `npm ci` and `npm run dev` in this directory. Vite proxies API requests to that backend. Run `npm run build` for TypeScript validation and the production assets.

The original sample-data design review is preserved in `../output/meridian-offline-design.html`. The live application stores candidate records on the server and presents all eight workspace tabs according to the signed-in user's role.

The original robot is modeled and animated in Three.js. Its static poster is bundled for WebGL fallback. Source Sans 3 is bundled locally, and the interface icons are from Lucide. The archived concept's Earth artwork used the [three-globe texture](https://github.com/vasturiano/three-globe/blob/master/example/img/earth-night.jpg).
