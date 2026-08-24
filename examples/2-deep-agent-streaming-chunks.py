import os
from typing import Literal

from deepagents import create_deep_agent
from dotenv import load_dotenv, find_dotenv
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from tavily import TavilyClient

# uv run examples/2-deep-agent-streaming-chunks.py

load_dotenv(find_dotenv())

tavily_key = os.getenv("TAVILY_API_KEY")

tavily_client = TavilyClient(api_key=tavily_key)

@tool
def search(
    query:str,
    max_results:int = 5,
    topic:Literal['new','finance','general'] = 'general',
    include_raw_content: bool = False,):
    """
    互联网搜索工具
    :param query: 搜索关键词
    :prame max_results: 最大放回结果数
    :param topic: 搜索主题 可选['new','finance','general']
    :param include_raw_content: 是否返回原是内容 True 为返回完整网页原文 False 为返回摘要内容
    :result: 返回Tavily搜索结果
    """
    return tavily_client.search(
        query=query,
        max_results=max_results,
        topic=topic,
        include_raw_content=include_raw_content
    )

llm = init_chat_model(
    model=os.getenv("LLM_QWEN_MAX"),
    model_provider="openai",
)

deep_agent = create_deep_agent(
    model=llm,
    tools=[search],
    subagents=[],
    system_prompt="""你是一名严谨的研究员，可以使用 internet_search 工具检索网络信息。
    请根据检索结果进行归纳、分析和交叉验证，生成一份结构清晰、信息可靠的中文报告。""",
)

stream = deep_agent.stream(
    {
        "messages":[
            {
                "role":"user",
                "content":"请查询机器人与深度学习相关的最新研究进展，并生成一份中文报告，要求内容结构清晰、信息可靠。"
            }
        ]
    }
)

for chunk in stream:
  for node_name,state in chunk.items():
    if not state or 'messages' not in state:
      continue
    
    messages = state['messages']
    
    if not messages or not isinstance(messages,list):
      continue
    
    last_msg = messages[-1]
    
    if node_name == 'model':
      if last_msg.tool_calls:
        for tool_call in last_msg.tool_calls:
          if tool_call['name'] == 'task':
            print(f"调用Agent: {tool_call['args']['subagent_type']}")
          else:
            print(f"调用工具: {tool_call['name']} 传入参数:{tool_call['args']} ")
      if last_msg.content:
        print(f"模型输出最终结果: {last_msg.content}")
    elif node_name == 'tools':
      print(f"工具名称:{last_msg.name} 输出结果: {last_msg.content[:50]+'...' if len(last_msg.content) > 50 else last_msg.content}")
    