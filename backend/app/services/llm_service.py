from langchain_groq import ChatGroq
from app.config import settings

def get_llm(temperature: float = 0.0):
    """
    Initializes and returns the ChatGroq model instance.
    Raises ValueError if GROQ_API_KEY is not configured.
    """
    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY.strip() == "":
        raise ValueError(
            "GROQ_API_KEY is not configured in the backend environment. "
            "Please add GROQ_API_KEY to your .env file."
        )
    
    return ChatGroq(
        model_name=settings.GROQ_MODEL,
        temperature=temperature,
        groq_api_key=settings.GROQ_API_KEY
    )
