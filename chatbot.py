from fastapi import APIRouter
from pydantic import BaseModel
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])

# Initialize Groq
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Request model
class ChatRequest(BaseModel):
    query: str

# System prompt
SYSTEM_PROMPT = """
You are QuickFix AI Assistant.
You help users understand electrical sockets and where to buy them.
Keep answers short, clear, and helpful.
"""

@router.post("/ask")
async def ask_chatbot(data: ChatRequest):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": data.query},
        ],
        temperature=0.3
    )

    return {
        "response": response.choices[0].message.content
    }
