import argparse
import os
from pathlib import Path

import onnxruntime as ort

# Load CUDA/cuDNN DLLs before importing onnxruntime-genai.
ort.preload_dlls()

import onnxruntime_genai as og


# =============================================================================
# Default configuration
# =============================================================================

DEFAULT_MODEL_DIR = Path.cwd() / "models"

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful AI assistant. "
    "Answer clearly and accurately."
)


# =============================================================================
# CUDA check
# =============================================================================

def check_cuda() -> None:
    providers = ort.get_available_providers()

    print(f"ONNX Runtime : {ort.__version__}")
    print(f"Providers    : {providers}")

    if "CUDAExecutionProvider" not in providers:
        raise RuntimeError(
            "CUDAExecutionProvider is not available. "
            "This script is intended to run on the GPU."
        )


# =============================================================================
# Prompt formatting
# =============================================================================

def build_prompt(
    conversation: list[tuple[str, str]],
    system_prompt: str,
) -> str:
    """
    Convert conversation history into Phi-4 chat format.
    """

    prompt = f"<|system|>\n{system_prompt}<|end|>\n"

    for role, content in conversation:

        if role == "user":
            prompt += (
                f"<|user|>\n"
                f"{content}"
                f"<|end|>\n"
            )

        elif role == "assistant":
            prompt += (
                f"<|assistant|>\n"
                f"{content}"
                f"<|end|>\n"
            )

    prompt += "<|assistant|>\n"

    return prompt


# =============================================================================
# Model loading
# =============================================================================

def load_model(model_dir: Path):
    print("\nLoading Phi-4 Mini...")

    config = og.Config(str(model_dir))

    # Explicitly use CUDA.
    config.clear_providers()
    config.append_provider("cuda")

    model = og.Model(config)
    tokenizer = og.Tokenizer(model)

    try:
        print(f"Device: {model.device_type}")
    except Exception:
        print("Device: CUDA")

    print("Model loaded.\n")

    return model, tokenizer


# =============================================================================
# Generation
# =============================================================================

def generate_response(
    model,
    tokenizer,
    conversation: list[tuple[str, str]],
    system_prompt: str,
    max_new_tokens: int,
    temperature: float,
    top_p: float,
    top_k: int,
) -> str:

    prompt = build_prompt(
        conversation=conversation,
        system_prompt=system_prompt,
    )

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

    while not generator.is_done():

        generator.generate_next_token()

        token_ids = generator.get_next_tokens()

        if not token_ids:
            continue

        text = stream.decode(token_ids[0])

        output.append(text)

        print(text, end="", flush=True)

    print()

    return "".join(output).strip()


# =============================================================================
# Settings display
# =============================================================================

def show_settings(
    max_new_tokens: int,
    temperature: float,
    top_p: float,
    top_k: int,
) -> None:

    print("\nCurrent settings:")
    print(f"  Max new tokens : {max_new_tokens}")
    print(f"  Temperature    : {temperature}")
    print(f"  Top-P          : {top_p}")
    print(f"  Top-K          : {top_k}")
    print()


# =============================================================================
# Interactive chat
# =============================================================================

def chat(
    model,
    tokenizer,
    system_prompt: str,
    max_new_tokens: int,
    temperature: float,
    top_p: float,
    top_k: int,
) -> None:

    conversation: list[tuple[str, str]] = []

    print("=" * 65)
    print("Phi-4 Mini GPU Chat")
    print("=" * 65)

    print("Commands:")
    print("  /clear      Clear conversation history")
    print("  /settings   Show generation settings")
    print("  /exit       Exit")
    print()

    while True:

        try:
            user_input = input("You: ").strip()

        except KeyboardInterrupt:
            print("\nExiting...")
            break

        except EOFError:
            print("\nExiting...")
            break

        if not user_input:
            continue

        # ---------------------------------------------------------------------
        # Commands
        # ---------------------------------------------------------------------

        if user_input.lower() in {"/exit", "/quit"}:
            print("Goodbye.")
            break

        if user_input.lower() == "/clear":
            conversation.clear()
            print("Conversation history cleared.\n")
            continue

        if user_input.lower() == "/settings":
            show_settings(
                max_new_tokens,
                temperature,
                top_p,
                top_k,
            )
            continue

        # ---------------------------------------------------------------------
        # Add user message
        # ---------------------------------------------------------------------

        conversation.append(
            ("user", user_input)
        )

        print("\nAssistant: ", end="", flush=True)

        try:

            response = generate_response(
                model=model,
                tokenizer=tokenizer,
                conversation=conversation,
                system_prompt=system_prompt,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
            )

            # Save assistant response into conversation history.
            conversation.append(
                ("assistant", response)
            )

        except Exception as exc:

            print(
                f"\n\nGeneration error: {exc}\n"
            )

            # Remove the failed user message.
            conversation.pop()


# =============================================================================
# Main
# =============================================================================

def main():

    parser = argparse.ArgumentParser(
        description="Interactive Phi-4 Mini GPU chat"
    )

    parser.add_argument(
        "--model-dir",
        type=str,
        default=str(DEFAULT_MODEL_DIR),
        help="Path to the Phi-4 GPU model directory.",
    )

    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=200,
        help="Maximum number of new tokens generated.",
    )

    parser.add_argument(
        "--temperature",
        type=float,
        default=0.7,
        help="Sampling temperature. Lower = more deterministic.",
    )

    parser.add_argument(
        "--top-p",
        type=float,
        default=0.9,
        help="Nucleus sampling probability.",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=40,
        help="Top-K sampling.",
    )

    parser.add_argument(
        "--system-prompt",
        type=str,
        default=DEFAULT_SYSTEM_PROMPT,
        help="System prompt.",
    )

    args = parser.parse_args()

    # -------------------------------------------------------------------------
    # CUDA
    # -------------------------------------------------------------------------

    check_cuda()

    # -------------------------------------------------------------------------
    # Validate model directory
    # -------------------------------------------------------------------------

    model_dir = Path(args.model_dir)

    if not model_dir.exists():
        raise FileNotFoundError(
            f"Model directory not found:\n{model_dir}"
        )

    config_file = model_dir / "genai_config.json"

    if not config_file.exists():
        raise FileNotFoundError(
            f"genai_config.json not found in:\n{model_dir}"
        )

    # -------------------------------------------------------------------------
    # Load model
    # -------------------------------------------------------------------------

    model, tokenizer = load_model(model_dir)

    # -------------------------------------------------------------------------
    # Show settings
    # -------------------------------------------------------------------------

    show_settings(
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_p=args.top_p,
        top_k=args.top_k,
    )

    # -------------------------------------------------------------------------
    # Start chat
    # -------------------------------------------------------------------------

    chat(
        model=model,
        tokenizer=tokenizer,
        system_prompt=args.system_prompt,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_p=args.top_p,
        top_k=args.top_k,
    )


if __name__ == "__main__":
    main()