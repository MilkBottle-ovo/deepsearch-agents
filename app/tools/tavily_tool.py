import os
from typing import Literal

from dotenv import find_dotenv, load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient

from app.api.monitor import monitor

load_dotenv(find_dotenv())
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

@tool
def internet_search(
  query:str,
  topic:Literal['news','general','finance'] = 'general',
  max_results:int = 5,
  include_raw_content: bool = False,
):
  """根据用户问题进行网络搜索

  注意：本工具只用于外部公开网页、新闻、政策等信息，不用于查询业务数据库或 RAGFlow 私有知识库
    :param query: 搜索关键词或自然语言问题
    :param topic: 搜索主题，可选 news、finance、general
    :param max_results: 返回的最大结果数
    :param include_raw_content: 是否返回网页原文内容；False 返回摘要，True 尝试返回更完整正文
    :return: Tavily 返回的结构化搜索结果
  """
  monitor.report_tool(
    tool_name = "网络搜索工具",
    args={
      'query':query,
      'topic':topic,
      'max_results':max_results,
      'include_raw_content':include_raw_content
    }
  )
  
  return tavily_client.search(
    query=query,
    topic=topic,
    max_results=max_results,
    include_raw_content=include_raw_content,
  )

if __name__ == '__main__':
  results = internet_search.invoke({
    'query':"查询苹果mac电脑自从2025年销售总额"
  })
  for result in results['results']:
    print(result)