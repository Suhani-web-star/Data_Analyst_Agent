import os
import json
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
import requests

app = FastAPI()

AIPIPE_API_URL = "https://aipipe.org/openai/v1/chat/completions"
AIPIPE_MODEL = "gpt-4o-mini"
AIPIPE_TOKEN = os.getenv("AIPIPE_TOKEN")

# Load prompt.txt once at startup
with open("prompt.txt", "r", encoding="utf-8") as f:
    BASE_PROMPT = f.read()

@app.post("/api/")
async def process_file(file: UploadFile = File(...)):
    try:
        # Read uploaded file content
        user_input = await file.read()
        user_input = user_input.decode("utf-8", errors="ignore")

        # Combine base prompt + file contents
        full_prompt = f"{BASE_PROMPT}\n\nThe user's questions are:\n{user_input}"

        # Prepare request payload
        headers = {
            "Authorization": f"Bearer {AIPIPE_TOKEN}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": AIPIPE_MODEL,
            "messages": [{"role": "user", "content": full_prompt}],
            "tools": [],
            "tool_choice": "auto",
        }

        # Call AIPipe API
        resp = requests.post(AIPIPE_API_URL, headers=headers, json=payload, timeout=300)
        resp.raise_for_status()
        data = resp.json()

        # Extract code from model response
        code_block = None
        for choice in data.get("choices", []):
            content = choice.get("message", {}).get("content", "")
            if "```" in content:
                parts = content.split("```")
                for p in parts:
                    if p.strip().startswith("python"):
                        code_block = p.strip()[6:].strip()
                        break
                    elif p.strip() and not p.strip().startswith(("json", "bash")):
                        code_block = p.strip()
                        break
            else:
                code_block = content.strip()

        if not code_block:
            return JSONResponse(content={"error": "No Python code found in response"}, status_code=500)

        # Save to temp script
        with tempfile.NamedTemporaryFile(delete=False, suffix=".py", mode="w", encoding="utf-8") as tmp_file:
            tmp_file.write(code_block)
            tmp_path = tmp_file.name

        # Execute the script
        try:
            result = subprocess.run(
                ["python3", tmp_path],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes
            )
        except subprocess.TimeoutExpired:
            return JSONResponse(content={"error": "Execution timed out"}, status_code=500)

        # Check for execution errors
        if result.returncode != 0:
            return JSONResponse(content={"error": "Code execution error", "stderr": result.stderr}, status_code=500)

        # Parse stdout as JSON array
        try:
            output_json = json.loads(result.stdout.strip())
        except json.JSONDecodeError:
            return JSONResponse(content={"error": "Invalid JSON output", "stdout": result.stdout}, status_code=500)

        # Ensure it's exactly 4 elements
        if not isinstance(output_json, list) or len(output_json) != 4:
            return JSONResponse(content={"error": "Output is not a JSON array of length 4", "stdout": result.stdout}, status_code=500)

        return JSONResponse(content=output_json)

    except requests.RequestException as e:
        return JSONResponse(content={"error": "API request failed", "details": str(e)}, status_code=500)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)
