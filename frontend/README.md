# Genius Tutor — Frontend

React (Vite) + Tailwind CSS UI for the Genius Tutor API. One page: paste a
concept, pick a mode, read the result.

## Run

```bash
npm install
npm run dev        # http://localhost:5173
```

The backend is expected at `http://localhost:8000`. To point elsewhere:

```bash
cp .env.example .env   # then edit VITE_API_URL
```

Start the API separately:

```bash
cd ../backend && uvicorn main:app --reload
```

## Structure

```
src/
  App.jsx                  page composition + request lifecycle
  api.js                   POST /transform client
  constants.js             mode list, word limit, word counter
  index.css                base styles, .card / .control / .skeleton
  components/
    Header.jsx             wordmark + how-it-works popover
    InputSection.jsx       textarea + live word counter
    ModeSelector.jsx       four mode buttons (clicking one runs the request)
    OutputCard.jsx         card shell + ELI5 body
    MindMapViewer.jsx      Mermaid render, zoom/pan, PNG export
    SocraticChat.jsx       teacher/student bubbles
    RapBattle.jsx          two-column verses
    EmptyState.jsx         pre-generation placeholder
    SkeletonLoader.jsx     per-mode loading shapes
    CopyButton.jsx         copy → check for 2s
```

## Design system

Tokens live in `tailwind.config.js`. Neutral zinc greys only:

| Token       | Value     | Used for                              |
| ----------- | --------- | ------------------------------------- |
| `base`      | `#0a0a0b` | page background                       |
| `surface`   | `#131316` | cards, textarea                       |
| `elevated`  | `#1f1f22` | hover fills, teacher bubbles          |
| `line`      | `#232326` | all borders and dividers              |
| `primary`   | `#f4f4f5` | primary text                          |
| `secondary` | `#a1a1aa` | secondary text, icons                 |
| `accent`    | `#71717a` | active mode button, student bubble    |
| `ok`        | `#22c55e` | copy confirmation only (2s)           |

No gradients, glows, glassmorphism, or hover scaling. Interactions are colour
changes over 150ms; results fade in over 200ms with a 4px rise. Content is
capped at 720px and the layout collapses to a 2×2 mode grid and stacked rap
columns below 640px.

## Behaviour notes

- **No submit button.** Clicking a mode runs the transformation; switching modes
  aborts the in-flight request so a slow response can't overwrite a newer one.
- **Ctrl/Cmd + Enter** re-runs the current mode from the textarea.
- The word counter mirrors the backend's 500-word cap; modes disable past it.
- When the API reports `fallback_used`, the card says so rather than passing
  cached content off as fresh.
- PNG export rasterises the Mermaid SVG through a canvas at 2×; if a browser
  refuses to export a canvas drawn from `foreignObject`, the SVG is downloaded
  instead.
