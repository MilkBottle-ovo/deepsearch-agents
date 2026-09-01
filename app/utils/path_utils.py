import os
from pathlib import Path
from typing import Optional


def resolve_path(
  file_name:str,
  session_dir:Optional[str] = None,
):
  """
  去除文件的 /workflow /home/user /mnt/data
  updated/... 文件直接返回 工作目录/updated/...
  绝对路径
    ** 
      注意 
        1.mac/linux绝对路径从 '/' 开始 
        2.windows 是有盘符的 也就是 path.dirver 例: C:/promgame/... C就是
    **
    windows:
      file_name if path.dirver
      session_dirver/file_name if not path.dirver and is_unix
    
    Mac/Linux/Unix:
      file_name

  相对路径
    session_dir/file_name.name if session_name in file_name
    session_dir/file_name.name if 'output' in file_name[0]
    session_dir/fil_name else
  

  Args:
      file_name (str): _description_
      session_dir (Optional[str], optional): _description_. Defaults to None.

  Returns:
      _type_: _description_
  """
  path = Path(file_name)
  path_str = file_name.replace("\\","/")
  
  for prefix in ["/workflow","/home/user","/mnt/data"]:
    if path_str.startswith(prefix):
      cleaned = path_str[len(prefix):].lstrip('/')
      path = Path(cleaned)
      path_str = str(path).replace("\\","/")
      break
  
  if "updated/" in path_str:
    idx = path_str.find("updated/")
    relative_path = path_str[idx:]
    return str(Path(relative_path).resolve())
  
  if not session_dir:
    return str(path.resolve())
  
  #我是错的 老师是对的 这个session_dir 是一个绝对路径 直接 session_dir + file.name 就可以
  #相对工作目录拼接成完整目录 这里我个人认为存在争议 注释代码为源码
  session_path = Path(session_dir).resolve()#/Users/milkbottle/Documents/GitHub/deepsearch-agents/test_session_001
  # project_root = Path(__file__).resolve().parents[2]
  # session_path = (
  #   project_root
  #   / "app"
  #   / "output"
  #   / f"session_{session_dir}"
  # ).resolve()
  session_name = session_path.name
  is_unix_abs = path_str.startswith('/')
  # print(session_path)
  
  #对于绝对路径(Mac/Linux/window) or windows'/'开头的相对路径
  if path.is_absolute() or (is_unix_abs and os.name == 'nt'):
    # 对于win相对路径'/'开头的处理
    if not path.drive and os.name == 'nt' and is_unix_abs :
      full_path = session_path / path_str.lstrip('/')
    else:
      full_path = path.resolve()
      
    try:
      if session_path in full_path.parents or full_path == session_path:
        return _fix_nested_session_path(full_path, session_path, session_name)
    except Exception:
      pass
  
    return str(full_path)

  #对于相对路径 
  parts = path.parts
  # print(f'def resolve_path:\nsession_path:{session_path}\npath:{path}')
  
  if session_name in parts:
      return str(session_path / path.name)

  if parts and parts[0] == "output":
      return str(session_path / path.name)

  return str(session_path / path)


def _fix_nested_session_path(
  full_name:Path,
  session_path:Path,
  session_name:str
):
  parts = full_name.parts
  
  for index in range(len(parts) - 1):
    if parts[index] == session_name and parts[index + 1] == session_name:
      return str(session_path / full_name.name)
    
  return str(full_name)

if __name__ == "__main__":
  print(resolve_path("updated/upload/123.pdf"))