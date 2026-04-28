# ParseItUp

This repository used to live in a folder named **`cd`**; it was **renamed to `compiler d`**. Open **`compiler d`** in VS Code / Cursor as your workspace—the old `cd` workspace is deprecated.

Interactive workbench for bottom-up parsing of arithmetic expressions (lexer, FIRST/FOLLOW, SLR/LALR, traces, AST).

## Project layout

- `backend/` — Python (FastAPI)
- `backend/frontend/` — React (Vite): **D3.js** `d3.tree` for AST / parse tree (simple SVG, not force-directed), teaching FIRST/FOLLOW/GOTO tables, token strip

The project folder can be named anything. **Always create the virtualenv inside this folder** after you clone or copy the project—do not copy `.venv` from another path.

---

## One-time setup

From the **project root** (the folder that contains `backend/`):

```bash
cd "/Users/shivanshgwari/Documents/compiler d"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r backend/requirements.txt
```

If your path differs, adjust the `cd` line (quote the path if the folder name has a space).

**Frontend (optional):**

```bash
cd backend/frontend && npm install && cd ../..
```

---

## Run the backend

From **project root**:

```bash
./api
```

From **`backend/`** (same script lives here too):

```bash
./api
```

Same thing, longer path:

```bash
./scripts/run-backend.sh
```

Or manually:

```bash
cd backend
../.venv/bin/python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Using `python -m uvicorn` avoids broken `uvicorn` script shebangs if `.venv` was ever moved or copied.

**First time only:** `chmod +x api` if your shell says “Permission denied.”

---

## Run the frontend

Second terminal:

```bash
cd backend/frontend
npm run dev
```

Open the URL Vite prints (e.g. `http://127.0.0.1:5173`).

---

## Verify everything works

1. **Backend health** — With the server running, open:
   - [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)  
   You should see JSON like `{"status":"ok"}`.

2. **API docs** — Open:
   - [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
   You should see the FastAPI Swagger UI.

3. **Parse endpoint** — In a **new** terminal (server still running):

   ```bash
   curl -s http://127.0.0.1:8000/health
   curl -s -X POST http://127.0.0.1:8000/parse \
     -H "Content-Type: application/json" \
     -d '{"input":"3+4*5","algorithm":"slr"}'
   ```

   The JSON should include `"value": 23` and an `"ast"` field.

4. **Frontend** — With `npm run dev` running, open the app URL and click **Parse** on an expression like `2+3`.

---

## Fix: `bad interpreter` or `.venv` pointing at another folder

If you see `bad interpreter: .../some-other-folder/.venv/bin/python3`, your `.venv` was copied or created in the wrong place. **Remove it and recreate** in this project root:

```bash
cd "/Users/shivanshgwari/Documents/compiler d"
rm -rf .venv
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r backend/requirements.txt
```

Never copy `.venv` between machines or projects.

---

## Supported input

Numbers, `+ - * /`, parentheses, optional spaces. Example: `(1+2)*3.5`.


## Team-
1) Aaditya Tyagi (Team Lead)
2) Adheeraj Lama
3) Shivansh Gwari
4) Yash Chauhan
