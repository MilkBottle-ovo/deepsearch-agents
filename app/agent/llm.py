import os

from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model


load_dotenv(find_dotenv())

model = init_chat_model(
  model = os.getenv("LLM_DEEPSEEK_V4_PRO"),
  model_provider='openai'
)