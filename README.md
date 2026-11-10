# EduCut

A rubric-aware tool that helps university students check a recorded video assessment against its stated requirements (length, captions, structure) before they submit it. EduCut generates captions for the student to review and suggests edits. It never changes, adds or generates what the student says.

## Structure

| Folder | Purpose |
| --- | --- |
| `frontend/` | Web app — React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Vitest |

More parts (Python backend, CI) are added feature by feature. Progress is tracked with GitHub Issues and the project kanban board.

## Running the frontend

```bash
cd frontend
npm install
npm run dev    # http://localhost:5173
npm test       # unit tests
```

Set `VITE_USE_MOCK=true` in `frontend/.env.local` to use mock data without a backend.
