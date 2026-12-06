import os

from dotenv import load_dotenv
from google import genai


def main():
    # Load environment variables
    load_dotenv()

    # Get API key
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY was not found. Check your .env file."
        )

    # Create Gemini client
    client = genai.Client(api_key=api_key)

    # Send request
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Explain what an AI agent is in two simple sentences."
    )

    # Display response
    print("\nGemini response:\n")
    print(response.text)


if __name__ == "__main__":
    main()