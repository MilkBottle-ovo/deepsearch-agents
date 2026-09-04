import json

from langchain_core.tools import tool

from ragflow_sdk import Chat, RAGFlow

from app.api.monitor import monitor
from app.ragflow.rag_config import _load_rag_config

api_key,base_url = _load_rag_config()

ragflow_client = RAGFlow(api_key=api_key,base_url=base_url)

@tool
def get_assistant_list()->str:
  """
  查询 RAGFlow 中有哪些聊天助手，以及每个助手关联了哪些知识库

  作用：让模型先了解“哪个助手能回答哪类内部文档问题”，再决定后续要向哪个助手提问。
  调用 create_ask_delete 之前，应先调用本工具确认助手名称。
  :return: 有助手时返回助手名称、功能介绍、关联知识库；无助手或异常时返回中文提示
  """
  monitor.report_tool(tool_name='get_assistant_list')
  
  try:
    chat_list = ragflow_client.list_chats()
    
    if not chat_list:
      return "没有任何可用助手"
    
    count_chat_info = ""
    for chat in chat_list:
      # print(chat)
      kb_names = getattr(chat,'kb_names',[])or[]
      count_chat_info+= f"助手名称:{chat.name};功能介绍：{chat.description}; 关联的知识库：{','.join(kb_names)}\n\n"
      
    return count_chat_info
      
  except Exception as e:
    return f"查询助手信息异常，无可用助手,异常信息:{str(e)}"

  
@tool
def create_ask_delete(chat_name,question)->str:
  """
    向某个 RAGFlow 聊天助手创建临时会话并完成一次提问

    注意：调用此工具之前，必须先调用 get_assistant_list，明确可用助手名称和助手能力边界。
    :param chat_name: 助手名称，必须来自 get_assistant_list 返回结果
    :param question: 本次提问的问题
    :return: RAGFlow 返回的回答文本；异常时返回中文错误提示
  """
  try:
    monitor.report_tool(tool_name='create_ask_delete',args={'chat_name':chat_name,'question':question})
    chat = ragflow_client.list_chats(name=chat_name)
    use_chat = chat[0]
    
    session = use_chat.create_session(name='temp_session_ask')
    
    response = ragflow_client.post(
      f"/chats/{use_chat.id}/completions",
      {
        'messages':[{'role':'user','content':question}],
        'stream':True,
        'session_id':session.id
      },
      stream=True
    )
    
    result = ""
    
    for line in response.iter_lines(decode_unicode=True):
      if not line:
        continue
      
      line = line.removeprefix('data:').strip()
      
      if line == '[DONE]':
        break
      
      data = json.loads(line)
      chunk_data = data.get('data')
      
      if not isinstance(chunk_data,dict):
        continue
      
      answer = chunk_data.get('answer')
      
      if answer:
        if answer.startswith(result):
          result = answer
        else:
          result += answer
          
    return result
      
  except Exception as e:
    return f"提问失败，错误原因：{str(e)}"
  
  finally:
    use_chat.delete_sessions(ids=[session.id])
  
  

if __name__ == '__main__':
  assistant_list = get_assistant_list.invoke({})
  print(assistant_list)
  result = create_ask_delete.invoke({'chat_name':'金融行业助手','question':'2026 年全球投资展望里提到了哪些主要趋势？'})
  print(result)