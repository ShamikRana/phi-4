"""
Background Phi-4 Mini Assistant Server

This script runs as a background service that loads the model once
and serves requests via a simple HTTP API.

Usage:
    # Start the server (runs on localhost:8000)
    python phi4_assistant_server.py

    # In another terminal, use the client:
    python phi4_assistant_client.py "What is AI?"
"""

import argparse
import logging
from pathlib import Path
from typing import Optional

import onnxruntime as ort

# Load CUDA/cuDNN DLLs before importing onnxruntime-genai.
ort.preload_dlls()

import onnxruntime_genai as og
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn


# =============================================================================
# Logging setup
# =============================================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

DEFAULT_MODEL_DIR = Path.cwd() / "models"

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful AI assistant. "
    "Answer clearly and accurately."
)

# Global model and tokenizer (loaded once at startup)
model = None
tokenizer = None


# =============================================================================
# Request/Response Models
# =============================================================================

class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str
    system_prompt: Optional[str] = DEFAULT_SYSTEM_PROMPT
    max_new_tokens: int = 200
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str
    tokens_generated: int


# =============================================================================
# Model functions
# =============================================================================

def check_cuda() -> None:
    """Verify CUDA is available."""
    providers = ort.get_available_providers()
    logger.info(f"ONNX Runtime: {ort.__version__}")
    logger.info(f"Providers: {providers}")

    if "CUDAExecutionProvider" not in providers:
        raise RuntimeError(
            "CUDAExecutionProvider is not available. "
            "This script is intended to run on the GPU."
        )


def load_model_fn(model_dir: Path):
    """Load Phi-4 model and tokenizer."""
    logger.info("Loading Phi-4 Mini...")

    config = og.Config(str(model_dir))
    config.clear_providers()
    config.append_provider("cuda")

    model_obj = og.Model(config)
    tokenizer_obj = og.Tokenizer(model_obj)

    try:
        logger.info(f"Device: {model_obj.device_type}")
    except Exception:
        logger.info("Device: CUDA")

    logger.info("Model loaded successfully.")
    return model_obj, tokenizer_obj


def build_prompt(message: str, system_prompt: str) -> str:
    """Build prompt in Phi-4 chat format."""
    prompt = (
        f"<|system|>\n{system_prompt}<|end|>\n"
        f"<|user|>\n{message}<|end|>\n"
        f"<|assistant|>\n"
    )
    return prompt


def generate_response(
    message: str,
    system_prompt: str,
    max_new_tokens: int,
    temperature: float,
    top_p: float,
    top_k: int,
) -> tuple[str, int]:
    """Generate response from model."""
    if model is None or tokenizer is None:
        raise RuntimeError("Model not loaded")

    prompt = build_prompt(message, system_prompt)
    input_ids = tokenizer.encode(prompt)

    params = og.GeneratorParams(model)
    params.set_search_options(
        max_length=len(input_ids) + max_new_tokens,
        do_sample=True,
        temperature=temperature,
        top_p=top_p,
        top_k=top_k,
    )

    generator = og.Generator(model, params)
    generator.append_tokens(input_ids)
    stream = tokenizer.create_stream()

    output = []
    token_count = 0

    while not generator.is_done():
        generator.generate_next_token()
        token_ids = generator.get_next_tokens()

        if token_ids:
            text = stream.decode(token_ids[0])
            output.append(text)
            token_count += 1

    response_text = "".join(output).strip()
    return response_text, token_count


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(
    title="Phi-4 Mini Assistant",
    description="Background AI assistant powered by Phi-4 Mini",
    version="1.0.0"
)


@app.on_event("startup")
async def startup_event():
    """Load model on server startup."""
    global model, tokenizer
    logger.info("Starting Phi-4 Assistant Server...")

    try:
        check_cuda()
        model_dir = Path(DEFAULT_MODEL_DIR)

        if not model_dir.exists():
            raise FileNotFoundError(
                f"Model directory not found:\n{model_dir}"
            )

        config_file = model_dir / "genai_config.json"
        if not config_file.exists():
            raise FileNotFoundError(
                f"genai_config.json not found in:\n{model_dir}"
            )

        model, tokenizer = load_model_fn(model_dir)
        logger.info("✓ Server ready to accept requests")

    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on server shutdown."""
    global model, tokenizer
    logger.info("Shutting down server...")
    model = None
    tokenizer = None


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Phi-4 Mini Assistant",
        "status": "running",
        "endpoints": {
            "chat": "POST /chat",
            "health": "GET /health"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_loaded": model is not None and tokenizer is not None
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process a chat message and return response.

    Args:
        request: ChatRequest with message and optional parameters

    Returns:
        ChatResponse with generated response and token count
    """
    if model is None or tokenizer is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Server may still be initializing."
        )

    try:
        logger.info(f"Processing: {request.message[:50]}...")

        response_text, token_count = generate_response(
            message=request.message,
            system_prompt=request.system_prompt,
            max_new_tokens=request.max_new_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            top_k=request.top_k,
        )

        return ChatResponse(
            response=response_text,
            tokens_generated=token_count
        )

    except Exception as e:
        logger.error(f"Generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Main
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Phi-4 Mini Assistant Background Server"
    )

    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Server host address (default: 127.0.0.1)",
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Server port (default: 8000)",
    )

    parser.add_argument(
        "--model-dir",
        type=str,
        default=str(DEFAULT_MODEL_DIR),
        help="Path to the Phi-4 model directory",
    )

    args = parser.parse_args()

    logger.info(f"Starting server on {args.host}:{args.port}")
    logger.info(f"Model directory: {args.model_dir}")
    logger.info("Press Ctrl+C to stop the server")

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
