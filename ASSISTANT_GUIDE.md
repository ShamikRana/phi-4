# Phi-4 Mini Assistant Server Guide

A background AI assistant service running on your GPU using the Phi-4 Mini model.

## Quick Start

### Option 1: Simple Batch File (Recommended for Windows)

1. **Start the server:**
   ```
   scripts\start_assistant.bat
   ```
   This opens a new terminal window running the server.

2. **In another terminal, send messages:**
   ```
   python scripts\phi4_assistant_client.py "What is AI?"
   python scripts\phi4_assistant_client.py "Explain quantum computing"
   ```

3. **Stop the server:**
   Close the server terminal window or press `Ctrl+C`.

---

### Option 2: PowerShell Manager Script (Advanced)

This provides more control and better status monitoring.

**Start the server:**
```powershell
.\scripts\manage_assistant.ps1 start
```

**Check server status:**
```powershell
.\scripts\manage_assistant.ps1 status
```

**Send a message:**
```powershell
.\scripts\manage_assistant.ps1 chat "Your question here"
```

**Stop the server:**
```powershell
.\scripts\manage_assistant.ps1 stop
```

---

### Option 3: Python Direct

**Start the server:**
```bash
python scripts/phi4_assistant_server.py
```

**In another terminal, send messages:**
```bash
python scripts/phi4_assistant_client.py "What is machine learning?"
```

---

## Files Overview

### Server & Client
- **`phi4_assistant_server.py`** - Background HTTP server (loads model once, handles multiple requests)
- **`phi4_assistant_client.py`** - Command-line client to send messages to the server

### Management Scripts
- **`start_assistant.bat`** - Simple batch file to start the server on Windows
- **`manage_assistant.ps1`** - Advanced PowerShell manager for full control

### Original Scripts
- **`chat_phi4_gpu.py`** - Original interactive chat (for reference)

---

## How It Works

1. **Server Startup**
   - Loads the Phi-4 model into GPU memory (one-time, ~few seconds)
   - Starts an HTTP server on `localhost:8000`
   - Ready to accept requests

2. **Client Requests**
   - Send messages to the HTTP API
   - Server processes and generates responses
   - Returns results as JSON

3. **Benefits**
   - Model stays loaded in memory (no reload overhead)
   - Handle multiple requests without restarting
   - Easy integration with other applications
   - Can be kept running while you do other work

---

## API Endpoints

### GET `/`
Returns basic server information.

### GET `/health`
Health check endpoint.
```json
{
  "status": "healthy",
  "model_loaded": true
}
```

### POST `/chat`
Send a message and get a response.

**Request:**
```json
{
  "message": "What is AI?",
  "system_prompt": "You are helpful...",
  "max_new_tokens": 200,
  "temperature": 0.7,
  "top_p": 0.9,
  "top_k": 40
}
```

**Response:**
```json
{
  "response": "AI (Artificial Intelligence) is...",
  "tokens_generated": 45
}
```

### GET `/docs`
Interactive API documentation (Swagger UI).
Visit: `http://127.0.0.1:8000/docs`

---

## Command Line Options

### Server
```bash
python scripts/phi4_assistant_server.py \
  --host 127.0.0.1 \
  --port 8000 \
  --model-dir ./models
```

### Client
```bash
python scripts/phi4_assistant_client.py "Your question" \
  --server-url http://127.0.0.1:8000 \
  --max-new-tokens 200 \
  --temperature 0.7 \
  --top-p 0.9 \
  --top-k 40 \
  --system-prompt "Custom prompt..."
```

---

## Generation Parameters

Customize the AI's behavior:

- **`max_new_tokens`** (default: 200)
  - Max tokens in response
  - Higher = longer responses
  - Lower = faster responses

- **`temperature`** (default: 0.7, range: 0.0-2.0)
  - 0.0 = Deterministic (always same output)
  - 1.0 = Balanced
  - 2.0+ = Very creative/random

- **`top_p`** (default: 0.9, range: 0.0-1.0)
  - Nucleus sampling probability
  - Lower = more focused
  - Higher = more diverse

- **`top_k`** (default: 40)
  - Consider top-K most likely tokens
  - Lower = more focused
  - Higher = more diverse

---

## Examples

### Short, focused answer:
```bash
python scripts/phi4_assistant_client.py "What is Python?" \
  --max-new-tokens 100 \
  --temperature 0.3
```

### Creative/detailed answer:
```bash
python scripts/phi4_assistant_client.py "Write a short story about AI" \
  --max-new-tokens 500 \
  --temperature 1.2
```

### Custom system prompt:
```bash
python scripts/phi4_assistant_client.py "Hello" \
  --system-prompt "You are a pirate. Speak like a pirate."
```

---

## Troubleshooting

### Server won't start
1. Ensure Python environment is activated: `env\Scripts\activate.bat`
2. Check CUDA is available: `python -c "import onnxruntime_genai; print('CUDA OK')"`
3. Verify model files exist: Check `models/` folder has model files

### Client can't connect
1. Make sure server is running and ready (watch for "Model loaded" message)
2. Check server URL matches: Default is `http://127.0.0.1:8000`
3. Check if port 8000 is available

### Model is slow to respond
1. This is normal on first request (model initialization)
2. Reduce `max_new_tokens` for faster responses
3. Lower `temperature` for deterministic (faster) generation

### Running out of VRAM
1. Close other GPU-intensive applications
2. Reduce `max_new_tokens`
3. Use CPU model instead (see original `chat_phi4_gpu.py` for CPU option)

---

## Integration Examples

### Python Integration
```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/chat",
    json={"message": "What is AI?"}
)

print(response.json()["response"])
```

### PowerShell Integration
```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/chat" `
    -Method POST `
    -Body (ConvertTo-Json @{ message = "What is AI?" }) `
    -ContentType "application/json"

$result = $response.Content | ConvertFrom-Json
Write-Host $result.response
```

### Node.js Integration
```javascript
const response = await fetch('http://127.0.0.1:8000/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: 'What is AI?' })
});

const result = await response.json();
console.log(result.response);
```

---

## Notes

- The model loads on first request and stays in GPU memory
- Keep the server running for continuous use
- The server is single-threaded (processes requests sequentially)
- For production use, consider using multiple workers with a load balancer

---

## Getting Help

Check the API documentation at: `http://127.0.0.1:8000/docs`

View server logs:
- **Windows Batch:** Shown in the terminal window
- **PowerShell:** Check `assistant_server.log` in project root
- **Direct Python:** Shown in the terminal

---

**Happy chatting! 🤖**
