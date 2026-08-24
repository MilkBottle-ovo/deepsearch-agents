import os

from deepagents import create_deep_agent
from deepagents.backends import StoreBackend
from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model
from langgraph.store.memory import InMemoryStore
from langchain.agents.middleware import ModelCallLimitMiddleware


load_dotenv(find_dotenv())

llm = init_chat_model(
    model=os.getenv("LLM_QWEN_MAX"),
    model_provider="openai",
)

store = InMemoryStore()

deep_agent = create_deep_agent(
  model=llm,
  backend=StoreBackend,
  store=store,
  middleware=[
    ModelCallLimitMiddleware(
      thread_limit=1,
      run_limit=2,
      exit_behavior='end'
    ),
  ],
  system_prompt="""
    你是一个智能助手
    当用户提供重要个人信息时，请保存到 user_profile.txt
    当用户询问个人信息时，请从 user_profile.txt 中读取
    """,
)

config_a = {"configurable":{"thread_id":"thread-a"}}
config_b = {"configurable":{"thread_id":"thread-b"}}

result_a = deep_agent.invoke(
  {'messages':[
    {
      'role':'user',
      'content':"我是乌萨奇，我今年 16 岁",
    }
  ]},
  config=config_a
)
items = store.search(('filesystem',))

for item in items:
  print(f"key = {item.key}")
  print(f"value = {item.value}")

result_b = deep_agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "我叫什么，我的年龄是多少",
            }
        ]
    },
    config=config_b,
)

print(result_b['messages'][-1].content)