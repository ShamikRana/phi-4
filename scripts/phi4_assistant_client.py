"""
Phi-4 Mini Assistant Client

Simple client to send messages to the running server.

Usage:
    python phi4_assistant_client.py "What is the capital of France?"
    python phi4_assistant_client.py "Explain quantum computing" --temperature 0.5
"""

import argparse
import sys
from typing import Optional

import requests


DEFAULT_SERVER_URL = "http://127.0.0.1:8000"


def chat(
    message: str,
    server_url: str = DEFAULT_SERVER_URL,
    system_prompt: Optional[str] = None,
    max_new_tokens: int = 200,
    temperature: float = 0.7,
    top_p: float = 0.9,
    top_k: int = 40,
) -> None:
    """Send a message to the assistant and print the response."""

    # Check if server is running
    try:
        health_response = requests.get(f"{server_url}/health", timeout=2)
        if health_response.status_code != 200:
            print("Error: Server responded with status", health_response.status_code)
            return
    except requests.exceptions.ConnectionError:
        print(f"Error: Could not connect to server at {server_url}")
        print("Make sure the server is running:")
        print(f"  python phi4_assistant_server.py")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print(f"Error: Server at {server_url} is not responding")
        sys.exit(1)

    # Prepare request
    payload = {
        "message": message,
        "max_new_tokens": max_new_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "top_k": top_k,
    }

    if system_prompt:
        payload["system_prompt"] = system_prompt

    # Send request
    print("Sending request to server...\n")

    try:
        response = requests.post(
            f"{server_url}/chat",
            json=payload,
            timeout=120
        )

        if response.status_code == 200:
            result = response.json()
            print("Response:")
            print("-" * 60)
            print(result["response"])
            print("-" * 60)
            print(f"Tokens generated: {result['tokens_generated']}")

        else:
            print(f"Error: {response.status_code}")
            print(response.text)

    except requests.exceptions.Timeout:
        print("Error: Request timed out. The model took too long to generate a response.")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"Error: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Chat with the Phi-4 Mini Assistant Server"
    )

    parser.add_argument(
        "message",
        type=str,
        help="Message to send to the assistant"
    )

    parser.add_argument(
        "--server-url",
        type=str,
        default=DEFAULT_SERVER_URL,
        help=f"Server URL (default: {DEFAULT_SERVER_URL})",
    )

    parser.add_argument(
        "--system-prompt",
        type=str,
        default=None,
        help="Custom system prompt",
    )

    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=200,
        help="Maximum number of new tokens (default: 200)",
    )

    parser.add_argument(
        "--temperature",
        type=float,
        default=0.7,
        help="Sampling temperature (default: 0.7)",
    )

    parser.add_argument(
        "--top-p",
        type=float,
        default=0.9,
        help="Nucleus sampling probability (default: 0.9)",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=40,
        help="Top-K sampling (default: 40)",
    )

    args = parser.parse_args()

    chat(
        message=args.message,
        server_url=args.server_url,
        system_prompt=args.system_prompt,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        top_p=args.top_p,
        top_k=args.top_k,
    )


if __name__ == "__main__":
    main()
