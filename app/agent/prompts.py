

from pathlib import Path
from typing import Any

import yaml


def load_yaml(file_path:str)->dict[str,Any]:
  with open(file_path,'r',encoding='utf-8') as f:
    return yaml.safe_load(f)
  
file_path = Path(__file__)
yaml_path = file_path.parents[1]/'prompt'/'prompts.yml'

prompt_yaml_content = load_yaml(yaml_path)

