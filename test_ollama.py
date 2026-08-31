import ollama


response = ollama.chat(
    model="gemma3:4b",
    messages=[
        {
            "role": "user",
            "content": "What is a meeting action item? Answer in one sentence."
        }
    ]
)


print("\nMODEL RESPONSE:\n")
print(response["message"]["content"])