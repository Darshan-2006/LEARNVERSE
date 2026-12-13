# LEARNVERSE Dynamic Setup & Troubleshooting

## Provider Configuration

LEARNVERSE requires an active AI provider (default: `gemini` with `gemini/gemini-3.5-flash-lite`) to synthesize open-ended 3D scenes, practice assessments, knowledge graphs, and tutor explanations.

- Configure `GEMINI_API_KEY` (or OpenAI / Anthropic / DeepSeek / Ollama credentials) in `backend/.env` or via **Settings -> Connected AI Providers**.
- If no provider is configured, LEARNVERSE explicitly communicates unconfigured status (`HTTP 424` / clear UI banner) instead of returning fake LLM answers. Pure wave/Fourier mathematical visualizations remain available deterministically via `sympy_parametric_math`.

## Common Checks

- **Backend schema out of date?**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m alembic upgrade head
  .\.venv\Scripts\python.exe -m alembic check
  ```
- **Localhost proxy issues (Windows)**:
  Keep `NO_PROXY="127.0.0.1,localhost"` set when running Playwright E2E tests, Uvicorn, or Vite dev servers.
- **WebGL / Headless browser mode**:
  If a headless or low-GPU browser lacks WebGL acceleration, click **2D Map** in the Interactive Lab to view the interactive schematic part grid safely.
