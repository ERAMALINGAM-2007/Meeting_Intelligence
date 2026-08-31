from services.llm import LLMService


llm = LLMService()

response = llm.generate(
    """
    Explain what a meeting minute is.
    Answer in two sentences.
    """
)

print("\nLLM RESPONSE:\n")
print(response)