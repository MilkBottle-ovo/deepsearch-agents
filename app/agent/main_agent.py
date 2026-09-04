import asyncio
import shutil
from pathlib import Path

from deepagents import create_deep_agent
from langgraph.checkpoint.memory import InMemorySaver

from langchain.agents.middleware import wrap_tool_call

from app.agent.llm import model
from app.agent.prompts import main_agent_content
from app.agent.subagents.database_query_agent import database_query_agent
from app.agent.subagents.knowledge_base_agent import knowledge_base_agent
from app.agent.subagents.network_search_agent import network_search_agent
from app.api.context import (
    reset_session_context,
    set_session_context,
    set_thread_context,
)
from app.api.monitor import monitor

# 文件类工具由主智能体直接掌握，负责读取上传附件和生成最终交付文档
from app.tools.markdown_tools import generate_markdown
from app.tools.pdf_tools import convert_md_to_pdf
from app.tools.upload_file_read_tool import read_file_content

@wrap_tool_call
async def tool_call(request,handler):
  # print(f"run: {request.tool_call['name']} args: {request.tool_call['args']}")
  # result = handler(request)
  # print("handler funish")
  if request.tool_call['name'] == 'task':
    monitor.report_assistant(
        request.tool_call['args']['subagent_type'],
        request.tool_call['args']['description'],
    )
   
  result = await handler(request)
  return result

main_agent = create_deep_agent(
    model=model,
    system_prompt=main_agent_content["system_prompt"],
    tools=[generate_markdown, convert_md_to_pdf, read_file_content],
    checkpointer=InMemorySaver(),
    subagents=[database_query_agent, network_search_agent, knowledge_base_agent],
    middleware=[tool_call]
)


#先是对文件目录处理 对会话id处理 对于用户问题处理
async def run_deep_agent(task_query, session_id):
  
  project_path = Path(__file__).parents[1].resolve()
  
  session_dir = project_path / 'output' / f"session_{session_id}"
  session_dir.mkdir(exist_ok=True,parents=True)
  
  sesson_dir_str = str(session_dir).replace('\\','/')
  relative_session_dir_str = str(session_dir.relative_to(project_path)).replace('\\','/')
  

  updated_dir = project_path / 'updated' / f"session_{session_id}"
  updated_info_prompt = ""
  if updated_dir.exists():
    files = [f.name for f in updated_dir.iterdir() if f.exists()]
    if files:
      for filename in files:
        #复制原因: 前端展示文件目录 仅需展现 output/session_{session_id}/...
        shutil.copy2(updated_dir / filename,session_dir / filename )
    
    updated_info_prompt=(
      "\n    [已上传文件] 已加载到工作目录:\n"
      + "\n".join([f"    - {f}" for f in files])
      + "\n    请优先使用工具（read_file_content）读取并参考这些文件。"
    )    
  
  session_dir_token = set_session_context(sesson_dir_str)
  session_id_token = set_thread_context(session_id)
  
  monitor.report_session_dir(sesson_dir_str)
  
  path_instruction = f"""
   【工作环境指令】
    工作目录: {relative_session_dir_str}
    {updated_info_prompt}

    规则：
    1. 新生成文件必须保存到工作目录：'{relative_session_dir_str}/filename'
    2. 读取已上传的文件时，请直接将文件名（例如：'开篇.txt'）作为 filename 参数传入（read_file_content）读取工具，不要带上任何目录前缀。
    3. 使用相对路径，禁止使用绝对路径
    4. 若存在上传文件，请先分析内容
  """
  # print(path_instruction)
  
  config = {
    'configurable':{
      'thread_id':session_id
    }
  }
  
  try:
    # async for chunk in main_agent.astream(
    #   {'messages':[{
    #     'role':'user',
    #     'content': task_query + path_instruction
    #   }]},
    #   config=config,
    #   stream_mode="messages",
    # ):
    #   for node_name,state in chunk.items():
    #     if not state or 'messages' not in state:
    #       continue
        
    #     messages = state['messages']
        
    #     if messages and isinstance(messages,list):
    #       last_msg = messages[-1]
    #       # print(last_msg)
    #       if node_name == 'model':
    #         if last_msg.tool_calls:
    #           for tool_call in last_msg.tool_calls:
    #             if tool_call['name'] == 'task':
    #               monitor.report_assistant(tool_call['args']['subagent_type'],{'description':tool_call['args']['description']})
    #         elif last_msg.content:
    #           print(f'模型运行最终结果:f{last_msg.content[:100]}')
    #           monitor.report_task_result(last_msg.content)
    async for result in  main_agent.astream(
      {'messages':[{
        'role':'user',
        'content': task_query + path_instruction
      }]},
      config=config,
      #用于测试 可注释 stream_mode
      stream_mode="messages",
    ):
      message,metadata = result
      if metadata['langgraph_node'] == 'model':
          if message.content:
            print(f'模型运行最终结果:f{message.content[:100]}')
            monitor.report_task_result(f'data: {message.content} \n\n')
  except asyncio.CancelledError:
    monitor.report_task_cancelled()
  except Exception as e:
    monitor._emit("error", f"执行主智能体发生异常信息：{str(e)}")
  finally:
    reset_session_context(session_dir_token,session_id_token)
    
  
# if __name__ == '__main__':
  # for chunk in main_agent.stream(
  #   {
  #     'messages':{
  #       'role':'user',
  #       'content':'查询女同性恋性别取向是什么原因造成的'
  #     }
  #   }
  # ):
  #   print(chunk)
  
if __name__ == "__main__":
    

    asyncio.run(
        run_deep_agent(
            "使用内部RAG数据全球电商行业 2024-2025 年的市场规模、主要国家排名和增长趋势是什么？，并生成Markdown文件",
            "test_session_001"
        )
    )
    # graph = main_agent.get_graph()
    # print(graph.draw_ascii())