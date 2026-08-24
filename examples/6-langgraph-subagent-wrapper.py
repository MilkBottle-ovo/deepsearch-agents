

import os
from typing import Annotated, Literal, TypedDict

from deepagents import CompiledSubAgent, create_deep_agent
from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph, add_messages

load_dotenv(find_dotenv())

llm = init_chat_model(
  model = os.getenv("LLM_QWEN_MAX"), 
  model_provider = "openai")

class ResearchPlanState(TypedDict):
  messages:Annotated[list,add_messages]
  topic:str #主题
  depth:Literal['deep','quick']
  plain:list[str]

def enter(state:ResearchPlanState):
  task = state['messages'][-1].content
  
  depth = ('deep'
  if any(keyword in task for keyword in ['深度','详细','深入'])
  else 'quick')
  
  topic = task.replace('请帮我生成一份关于','').replace("的研究计划","").strip()
  
  messages = [
    AIMessage(
      content = f"已接收任务：生成一份关于 {topic} 的研究计划，要求深度为 {depth}。"
    )
  ]
  
  return{
    'depth': depth,
    'topic': topic,
    'messages': messages
  }
  

def deep(state:ResearchPlanState):
  
  plain = [
    '研究计划',
    f"主题：{state['topic']}",
    f"深度要求：{state['depth']}",
    "此为deep内容"
  ]
  
  messages = [
    AIMessage(
      content = f"完成深度为deep的 研究报告"
    )
  ]
  
  return{
    'messages':messages,
    'plain':plain
  }

def quick(state:ResearchPlanState):
  plain = [
    '研究计划',
    f"主题：{state['topic']}",
    f"深度要求：{state['depth']}",
    "此为quick内容"
  ]
  
  messages = [
    AIMessage(
      content = f"完成深度为quick的 研究报告"
    )
  ]
  
  return{
    'messages':messages,
    'plain':plain
  }

def plain(state:ResearchPlanState):
  plain_text = '/n'.join(f'{index}.{item}' for index , item in enumerate(state['plain']))
  
  return {
    'messages':plain_text
  }

def get_depth(state:ResearchPlanState):
  return state['depth']

workflow = StateGraph(ResearchPlanState)

workflow.add_node('enter', enter)
workflow.add_node('deep', deep)
workflow.add_node('quick', quick)
workflow.add_node('plain', plain)

workflow.add_edge(START, 'enter')
workflow.add_conditional_edges(
  'enter',
  get_depth,
  {
    'deep':'deep',
    'quick':'quick',
  }
)
workflow.add_edge('deep', 'plain')
workflow.add_edge('quick', 'plain')
workflow.add_edge('plain', END)

sub_graph = workflow.compile()

research_plan_agent = CompiledSubAgent(
  name = "research_plan_agent",
  description = "根据用户输入的研究主题和深度要求，生成一份研究计划。",
  runnable=sub_graph,
)

deep_agent = create_deep_agent(
  model = llm,
  subagents = [research_plan_agent],
  tools=[],
  system_prompt = """
  你是主agent 用户输入研究主题和深度要求，你需要调用 research_plan_agent 生成一份研究计划。"""
)

stream = deep_agent.stream(
  {"messages":[
      {
        "role":"user",
        "content":"请帮我生成一份关于人工智能在医疗领域应用的研究计划"
      }]
  })


for chunk in stream:
  print(chunk)