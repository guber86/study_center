import os
from llm.prompt_builder import build_prompt


def get_llm_response(chunks, user_query, mode="demo"):

    if not chunks:
        return "No information in DB for answer"
    elif mode == "demo":
        return f"[DEMO without generation]\n{chunks[0]}"
    elif mode == "gemini":
        from google import genai

        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI API key not set")

        prompt = build_prompt(chunks, user_query)
        model_name = os.getenv("GEMINI_MODEL_NAME" , "")

        if not model_name:
            raise ValueError("GEMINI model not set")

        with genai.Client(api_key=key, http_options={"timeout": 30000}) as client:
            response = client.models.generate_content(model=model_name, contents=prompt)
            answer = (response.text or "").strip()

        if not answer:
            raise ValueError("GEMINI didn't return the answer")
        else:
            return answer

    else:
        raise ValueError("Unknown mode")
