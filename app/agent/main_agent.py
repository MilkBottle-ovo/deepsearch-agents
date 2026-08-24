
from deepagents import create_deep_agent
from app.agent.llm import model
from app.agent.prompts import main_agent_content

from app.agent.subagents.network_search_agent import network_search_agent

main_agent = create_deep_agent(
  model=model,
  system_prompt=main_agent_content["system_prompt"],
  tools=[],
  subagents=[network_search_agent],
)

if __name__ == '__main__':
  for chunk in main_agent.stream(
    {
      'messages':{
        'role':'user',
        'content':'查询苹果mac电脑自从2025年销售总额'
      }
    }
  ):
    print(chunk)