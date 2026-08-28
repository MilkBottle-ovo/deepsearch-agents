
import os
from typing import Optional, Tuple

from dotenv import find_dotenv, load_dotenv


def _load_rag_config()->Tuple[Optional[str],Optional[str]]:
  """
  加载 rage_config
  使用 python-loadenv 查找 .env 
  :return: (api_key,base_url) 默认值为None
  """
  load_dotenv(find_dotenv())
  
  api_key = os.getenv("RAGFLOW_API_KEY")
  base_url = os.getenv("RAGFLOW_API_URL")
  
  return api_key,base_url