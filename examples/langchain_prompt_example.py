"""Show LangChain prompt preparation and invoke-based rendering."""

from pathlib import Path

from qcypher import LangChainBackend


PROMPT_DIRECTORY = Path(__file__).parent / "prompts"


def main():
    backend = LangChainBackend(PROMPT_DIRECTORY)

    # The .chat extension selects ChatPromptTemplate explicitly:
    # chain = backend.execute("chat.chatanswer") | llm
    chat_template = backend.execute("chat.chatanswer")
    print(f"Prepared ChatPromptTemplate: {chat_template}")

    # The .prompt extension always selects PromptTemplate, even if its text
    # contains role-like strings.
    text_template = backend.execute("plain.answer")
    print(f"\nPrepared PromptTemplate: {text_template}")

    # LangChain owns template formatting and validates required variables.
    rendered = chat_template.invoke({
        "audience": "a new developer",
        "question": "What is qcypher?",
    })
    print("\nRendered prompt value:\n")
    print(rendered.to_string())


if __name__ == "__main__":
    main()
