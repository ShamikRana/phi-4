# Phi-4 Mini Instruct - GPU Assistant

A background AI assistant service powered by Phi-4 Mini running on GPU via ONNX Runtime.

## Features

✨ **Efficient GPU Inference** - Optimized ONNX model runs on NVIDIA CUDA

🔄 **Persistent Service** - Model loads once, handles multiple requests

⚡ **Fast Generation** - Streaming token generation with configurable parameters

🌐 **HTTP API** - Easy integration with any application

📋 **Interactive Docs** - Built-in Swagger UI for API exploration

## Quick Start

### 1. Setup (One-time)

```powershell
# Activate environment
env\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt
```

### 2. Start the Server

**Option A: Simple batch file**
```powershell
scripts\start_assistant.bat
```

**Option B: PowerShell manager**
```powershell
.\scripts\manage_assistant.ps1 start
```

**Option C: Direct Python**
```powershell
python scripts\phi4_assistant_server.py
```

### 3. Send Messages

In a new terminal:
```powershell
python scripts\phi4_assistant_client.py "What is artificial intelligence?"
```

## Scripts

### Core Assistant
- `phi4_assistant_server.py` — Background HTTP server (loads model on startup)
- `phi4_assistant_client.py` — Command-line client to send messages
- `chat_phi4_gpu.py` — Original interactive chat (for reference)

### Management Tools (Windows)
- `start_assistant.bat` — Simple one-click server start
- `manage_assistant.ps1` — Advanced PowerShell manager
  - `start` — Start server
  - `stop` — Stop server
  - `status` — Check server status
  - `chat "message"` — Send message directly

### Utilities
- `download_phi4_model.py` — Download model from Hugging Face

## Configuration

### Server Options

```bash
python scripts/phi4_assistant_server.py \
  --host 127.0.0.1 \
  --port 8000 \
  --model-dir ./models
```

### Client Options

```bash
python scripts/phi4_assistant_client.py "Your question" \
  --server-url http://127.0.0.1:8000 \
  --max-new-tokens 200 \
  --temperature 0.7 \
  --top-p 0.9 \
  --top-k 40
```

## Generation Parameters

- **max_new_tokens** (default: 200) — Response length
- **temperature** (default: 0.7) — Randomness (0=deterministic, >1=creative)
- **top_p** (default: 0.9) — Nucleus sampling
- **top_k** (default: 40) — Top-K sampling

## API Endpoints

### GET `/`
Server information

### GET `/health`
Health check

### POST `/chat`
Send message and get response

```json
{
  "message": "What is AI?",
  "max_new_tokens": 200,
  "temperature": 0.7,
  "top_p": 0.9,
  "top_k": 40
}
```

### GET `/docs`
Interactive API documentation (Swagger UI)

## Requirements

- Python 3.10+
- NVIDIA GPU with CUDA support
- CUDA Toolkit 12.x
- cuDNN 9.x

See `requirements.txt` for Python dependencies.

## Documentation

See [ASSISTANT_GUIDE.md](ASSISTANT_GUIDE.md) for:
- Detailed setup instructions
- Advanced usage examples
- Integration with other applications
- Troubleshooting guide

## Project Structure

```
.
├── README.md                          # This file
├── ASSISTANT_GUIDE.md                # Detailed guide
├── requirements.txt                  # Python dependencies
├── models/                           # ONNX model files
│   ├── model.onnx
│   ├── config.json
│   ├── tokenizer.json
│   └── ...
├── scripts/
│   ├── phi4_assistant_server.py      # Main server
│   ├── phi4_assistant_client.py      # Client CLI
│   ├── start_assistant.bat           # Windows batch start
│   ├── manage_assistant.ps1          # PowerShell manager
│   ├── chat_phi4_gpu.py              # Original interactive chat
│   └── download_phi4_model.py        # Model downloader
└── env/                              # Virtual environment
```

## Troubleshooting

**Server won't start:**
- Ensure CUDA is installed: `nvidia-smi`
- Check model files exist in `models/`
- Verify environment is activated

**Client can't connect:**
- Make sure server is running and ready
- Check server is on `http://127.0.0.1:8000`
- Verify port 8000 is available

**Slow responses:**
- Normal on first request (model initialization)
- Try reducing `max_new_tokens`
- Reduce `temperature` for deterministic generation

## Notes

- GPU-only implementation (see original scripts for CPU fallback)
- Model stays in GPU memory while server runs
- Single-threaded (processes requests sequentially)
- On Windows, Hugging Face cache avoids symlinks via `HF_HUB_DISABLE_SYMLINKS=1`

## License

See LICENSE file for details.
