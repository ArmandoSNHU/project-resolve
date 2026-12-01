# Screenshot evidence

These are real captures of the running React dashboard, **in demo mode** with synthetic fixtures. They do not show measured service metrics, enterprise SSO or completed training exercises. Both were visually inspected for layout and exposed secrets before copying from ignored raw artifacts.

| Capture | UTC capture time | Browser viewport | What it demonstrates |
|---|---|---|---|
| [Desktop overview](2026-12-01_phase-1_dashboard_demo_desktop.png) | 2026-12-01 21:38:15Z | 1440 × 1100, full-page capture | Operations layout, topology, ticket queue, explicit demo labels and zero verified runs |
| [Mobile overview](2026-12-01_phase-1_dashboard_demo_mobile.png) | 2026-12-01 21:38:25Z | 390 × 844, full-page capture | Responsive navigation/cards/topology and horizontally scrollable ticket table |

Method: Playwright browser screenshot tool. The requested Windows computer-use skill was read, but its mandatory `node_repl` runtime was absent from the available tools. Browser capture was used as a disclosed fallback; Windows computer-use capture is not claimed. No unrelated apps, credential fields or host desktop were captured.

Build provenance: uncommitted `feature/phase1-core` working build at capture time, served by the project NGINX container at `http://127.0.0.1:8088/#overview` after rebuild/reload. CSS asset `index-BbJG1Zs8.css`; JS asset `index-BZ9NEFKe.js`. Source SHA-256:

```text
frontend/src/App.tsx    532EFA7E9949859F155BD8AB1BEC3C85543E36736C5B03EBF798E20BA51F6570
frontend/src/api.ts     F8B2C9CED19CD435D920C2190B523131C7A1CFE24312847AD683C1F4D7955F78
frontend/src/styles.css 500443B68D1C0CD24338A0E0C625E5997D6268560E6F694CB1E4D7ED340E6491
```

No exercise run ID applies. Raw originals are retained under ignored `artifacts/screenshots/`. The current implementation's automated and live evidence is in [VERIFICATION.md](../VERIFICATION.md).
