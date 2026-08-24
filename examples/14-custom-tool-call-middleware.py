import os

from deepagents import create_deep_agent
from dotenv import find_dotenv, load_dotenv
from langchain.agents.middleware import wrap_tool_call
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

@wrap_tool_call
def tool_call(request,handler):
  print(f"run: {request.tool_call['name']} args: {request.tool_call['args']}")
  result = handler(request)
  print("handler funish")
  return result
  

load_dotenv(find_dotenv())

llm = init_chat_model(
    model=os.getenv("LLM_QWEN_MAX"),
    model_provider="openai",
)

@tool
def number_add(a:int,b:int):
  """加法计算工具

  Args:
      a (int): 第一个加数
      b (int): 第二个加数

  Returns:
      _type_: a+b之和
  """
  return a+b

main_agent = create_deep_agent(
  model=llm,
  tools=[number_add],
  checkpointer=InMemorySaver(),
  middleware=[tool_call],
  system_prompt="你是计算助手 使用 number_add 计算"
)
main_agent.invoke({
  'messages':[{
    'role':'user',
    'content':"2+2等于几"
  }]
},config={
  'configurable':{
    'thread_id':"123"
  }
})