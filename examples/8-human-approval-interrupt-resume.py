import os

from deepagents import create_deep_agent
from dotenv import find_dotenv, load_dotenv
from langchain.chat_models import init_chat_model
from langchain.tools import tool

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from langchain.agents.middleware import ModelCallLimitMiddleware

load_dotenv(find_dotenv())

llm = init_chat_model(
    model=os.getenv('LLM_QWEN_MAX'),
    model_provider='openai'
)

@tool
def delete_database(table_name: str):
    """
    删除数据库表

    这是高风险动作，所以会在 interrupt_on 中配置为执行前中断
    示例只返回模拟结果，不会真的删除数据库表
    """
    print(f"调用 delete_database 工具，准备删除 {table_name} 表")
    return f"已删除表：{table_name}"


@tool
def delete_file(file_name: str):
    """
    删除文件

    这是高风险动作，所以会在 interrupt_on 中配置为执行前中断
    示例只返回模拟结果，不会真的删除本地文件
    """
    print(f"调用 delete_file 工具，准备删除 {file_name} 文件")
    return f"已删除文件：{file_name}"


@tool
def select_database(table_name: str):
    """
    查询数据库表数据

    查询动作属于低风险读操作，本示例不会对它做人工审批
    """
    print(f"调用 select_database 工具，查询 {table_name} 表数据")
    return f"已查询表 {table_name} 的数据"
    
checkpointer = InMemorySaver()
thread_config = {
    'configurable':{
        'thread_id':"hitl-approval-demo"
    }
}
# main_agent = create_deep_agent(
#     model=llm,
#     tools=[delete_database, delete_file, select_database],
#     checkpointer=checkpointer,
#     system_prompt="""
#     你是一个负责执行数据库和文件操作的智能助手
#     请根据用户需求调用合适的工具，并使用中文回复执行结果
#     """,
#     # interrupt_on 用工具名配置哪些动作需要人工审批
#     # True 表示使用默认审批选项：approve、edit、reject
#     # False 表示该工具不需要中断，可以直接执行
#     interrupt_on={
#         "delete_database": True,
#         "delete_file": True,
#         "select_database": False,
#     },
# )

main_agent = create_deep_agent(
    model=llm,
    tools=[delete_database, delete_file, select_database],
    checkpointer=checkpointer,
    system_prompt="""
    你是一个负责执行数据库和文件操作的智能助手
    请根据用户需求调用合适的工具，并使用中文回复执行结果
    """,
    # interrupt_on 用工具名配置哪些动作需要人工审批
    # True 表示使用默认审批选项：approve、edit、reject
    # False 表示该工具不需要中断，可以直接执行
    middleware=[
      ModelCallLimitMiddleware(
          thread_limit=1,
          run_limit=1,
          exit_behavior='error'
      )  
    ],
    interrupt_on={
        "delete_database": False,
        "delete_file": False,
        "select_database": False,
    },
)

result = main_agent.invoke(
    {'messages':[
        {
            'role':'user',
            'content':'先查询 product 表的数据，再删除 user 表，最后删除 zhaoweifeng.txt 文件'
        }
    ]},
    config=thread_config
    )

print(result)
decisions=[]
interrupts = result.get('__interrupt__',[])
if interrupts:
    action_requests = interrupts[0].value['action_requests']
    for action_request in action_requests:
        print(action_request['name'])
        if action_request['name'] == 'delete_database':
            decisions.append({
                'type':'reject'
            })
        elif action_request['name'] == 'delete_file':
            decisions.append({
                'type':'approve'
            })

result_2 = main_agent.invoke(
    Command(
        resume={
            'decisions':decisions
        }
    ),
    config=thread_config
)