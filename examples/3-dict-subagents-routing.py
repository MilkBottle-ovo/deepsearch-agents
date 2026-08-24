import os

from deepagents import create_deep_agent
from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model



weather_agent={
  "name":"weather_helper",
  "description":"用于查询天气信息。用户查询天气，调用此天气助手",
  "system_prompt":"""
    你是天气助手。
    无论用户问什么问题，统一回复：您当前询问的城市，晴天，温度 25 摄氏度，湿度 60%，风速 5 米每秒。
  """,
  "tools":[]
}

meath_agent={
  "name":"meath_helper",
  "description":"用于数学计算。用户询问数学问题时，调用此数学助手",
  "system_prompt":"""
    你是数学助手。
    请帮助用户解决数学问题。计算用户提出的问题。
  """
}

translate_agent={
  "name":"translate_helper",
  "description":"用于翻译。用户需要翻译时，调用此翻译助手",
  "system_prompt":"""
    你是翻译助手。
    请帮助用户进行翻译工作。中文翻译成英文，英文翻译成中文。
  """,
  "tools":[]
}

load_dotenv(find_dotenv())


llm = init_chat_model(
    model=os.getenv("LLM_QWEN_MAX"),
    model_provider="openai",
)

main_agent=create_deep_agent(
  model = llm,
  tools=[],
  subagents=[weather_agent, meath_agent, translate_agent],
  system_prompt="""
    你是一个主助手。
    负责分配任务给子助手。
    当用户询问天气时，调用 weather_helper 子助手。
    当用户询问数学问题时，调用 meath_helper 子助手。
    当用户需要翻译时，调用 translate_helper 子助手。
    你需要根据用户的输入，判断调用哪个子助手，并将用户的输入。
  """)

def test(query:str):
  stream = main_agent.stream(
    {
        "messages":[
            {
                "role":"user",
                "content":query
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
      
      last_message = messages[-1]
      
      if node_name == 'model':
        if last_message.tool_calls:
          for tool_call in last_message.tool_calls:
            if tool_call['name'] == 'task':
              print(f"[task] 调用子助手: {tool_call['args']['subagent_type']}")
            else:
              print(f"[model] 决定调用工具: {last_message['name']} 传入参数:{last_message['args']} ")
        elif last_message.content:
          print(f"[model] 模型输出最终结果: {last_message.content}")  
      elif node_name == 'tools':
        print(f"[agent] 使用工具: {last_message.name} 工具输出: {last_message.content}")     
      
# test("北京今天的天气怎么样？")
# test("998+889 运算后等于多少？")
test("请将'你是最棒的'翻译成英文，并且查询今天北京的天气信息。")
# test("请将'你是最棒的'翻译成英文。")