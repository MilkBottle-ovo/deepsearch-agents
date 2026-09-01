from contextvars import ContextVar, Token
from typing import Optional

#提供身份
_session_dir_ctx:ContextVar[Optional[str]] = ContextVar(
  'session_dir',
  default = None,
)

_thread_id_ctx:ContextVar[Optional[str]] = ContextVar(
  'thread_id',
  default = None,
)

def set_session_context(path:str)->Token[Optional[str]]:
  return _session_dir_ctx.set(path)

def get_session_context()->Optional[str]:
  return _session_dir_ctx.get()

def set_thread_context(thread_id:str)->Token[Optional[str]]:
  return _thread_id_ctx.set(thread_id)

def get_thread_context()->Optional[str]:
  return _thread_id_ctx.get()

def reset_session_context(
  session_token:Token[Optional[str]],
  thread_token:Optional[str],#可能为None 原因：用户提出的问题没必要存在thread
):
  _session_dir_ctx.reset(session_token)
  if thread_token is not None:
    _thread_id_ctx.reset(thread_token)

if __name__ == '__main__':
  set_thread_context('0x1234')
  print(type(get_thread_context()))