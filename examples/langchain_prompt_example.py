"""Show standalone prompt interpolation and LangChain template preparation."""

from pathlib import Path

from qcypher import LangChainBackend


PROMPT_DIRECTORY = Path(__file__).parent / "prompts"


def main():
    backend = LangChainBackend(PROMPT_DIRECTORY)

    # Role markers in the file make execute return a ChatPromptTemplate for:
    # chain = backend.execute("chat.answer") | llm
    chat_template = backend.execute("chat.answer")
    print(f"Prepared ChatPromptTemplate: {chat_template}")

    # A prompt file without role markers becomes a PromptTemplate.
    text_template = backend.execute("plain.answer")
    print(f"\nPrepared PromptTemplate: {text_template}")

    # With identifiers, execute returns the interpolated prompt text directly.
    rendered = backend.execute(
        "chat.answer",
        identifiers={
            "audience": "a new developer",
            "question": "What is qcypher?",
        },
    )
    print("\nRendered prompt:\n")
    print(rendered)


if __name__ == "__main__":
    main()
