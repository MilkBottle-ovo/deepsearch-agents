
from pathlib import Path

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend


path = Path('./agent_file').resolve()
path.mkdir(parents=True,exist_ok=True)

agent_file = FilesystemBackend(
  root_dir=path,
  virtual_mode=True
)

create_deep_agent(
  model=llm,
  backend=agent_file,
  
)