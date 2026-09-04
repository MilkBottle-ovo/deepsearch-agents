import os

from deepagents import create_deep_agent
from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model
from pydantic import json

from app.agent.subagents.database_query_agent import database_query_agent
from app.agent.subagents.network_search_agent import network_search_agent
from app.tools.tavily_tool import internet_search

from langchain.agents.middleware import wrap_tool_call

# (AIMessageChunk(
#   content='', 
#   additional_kwargs={}, 
#   response_metadata={'model_provider': 'openai'}, 
#   id='lc_run--01a064d5-a09b-7770-b27d-f334263ea7b8', 
#   tool_calls=[], 
#   invalid_tool_calls=[{'name': None, 'args': ': ', 'id': None, 'error': None, 'type': 'invalid_tool_call'}], 
#   tool_call_chunks=[{'name': None, 'args': ': ', 'id': None, 'index': 1, 'type': 'tool_call_chunk'}]), 
  
#  {'ls_integration': 'langchain_chat_model', 
#   'versions': {'deepagents': '0.5.7'}, 
#   'lc_agent_name': None, 
#   'langgraph_step': 5, 
#   'langgraph_node': 'model', 
#   'langgraph_triggers': ('branch:to:model',), 
#   'langgraph_path': ('__pregel_pull', 'model'), 
#   'langgraph_checkpoint_ns': 'model:fbd3675e-9de5-eac4-c5bc-e4c4537fe0a5', 
#   'checkpoint_ns': 'model:fbd3675e-9de5-eac4-c5bc-e4c4537fe0a5', 
#   'ls_provider': 'openai', 
#   'ls_model_name': 'deepseek-v4-pro', 
#   'ls_model_type': 'chat', 
#   'ls_temperature': None, 
#   'lc_versions': {'langchain-core': '1.5.3', 'langchain': '1.2.17'}})

load_dotenv(find_dotenv())

model_a = init_chat_model(
  model = os.getenv("LLM_QWEN_1"),
  model_provider='openai'
)
model_b = init_chat_model(
  model = os.getenv("LLM_QWEN_2"),
  model_provider='openai'
)
model_c = init_chat_model(
  model = os.getenv("LLM_QWEN_3"),
  model_provider='openai'
)

# model = model_a.with_fallbacks([model_b,model_c])
model = model_a

if __name__ == "__main__":
  @wrap_tool_call
  def tool_call(request,handler):
    if request.tool_call['name'] == 'task':
      print(f"run: {request.tool_call['name']} args: {request.tool_call['args']}")
    result = handler(request)
    # print("handler funish")
    return result
  
  agent = create_deep_agent(
      model=model,
      subagents=[network_search_agent],
      tools=[internet_search],
      middleware=[tool_call]
    )
  
  for result in agent.stream(
    {
        "messages": [
            {
                "role": "user",
                "content": "调用子agent 并且调用子agent的工具用于测试 调用所有工具 传入参数合理即可"
            }
        ]
    },
    stream_mode="messages",
  ):
    message,metadata = result
    if metadata['langgraph_node'] == 'model':
      if message.content:
        print(f"模型运行最终结果:{message.content[:100]}")
    