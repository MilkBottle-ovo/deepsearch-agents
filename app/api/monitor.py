
import asyncio
import builtins
import datetime
from enum import Enum
from typing import Any, Literal, Optional

from fastapi import WebSocket

from app.api.context import get_thread_context


#如何将消息通过websocket传给前端

class ToolMonitor:
  _insance = None
  
  #指向唯一一个实例对象 全局唯一监控
  def __new__(cls):
    if cls._insance == None:
      cls._insance = super(ToolMonitor,cls).__new__(cls)
      cls._insance.websocker_manger = None
    return cls._insance

  def set_websocket_manger(self,manger:"ConnectionManger"):
    # Fastapi 连接 websocker
    self.websocker_manger = manger
  
  #核心代码 
  def _emit(self,
            evnet_type:str,
            message:str,
            data:Optional[dict[str,Any]]=None):
    payload={
      'type':'monitor_event',
      'event_type':evnet_type,
      'message':message,
      'data':data or {},
      'timestamp':datetime.datetime.now().isoformat()
    }
    
    if self.websocker_manger:
      try:
        thread_id = get_thread_context()
        websocker_loop = self.websocker_manger.loop
        self._send_to_websocker(payload,thread_id,websocker_loop)
      except Exception as e:
        print(f'[Montior] webscoker send filed:{e}')
    
    #之行Agent运行时候的脚本
    if hasattr(builtins,'runtime') and hasattr(builtins.runtime,'stream_write'):
      try:
        builtins.runtime.stream_write(payload)
      except Exception:
        pass
    
    print(f'\n[Monitor:{evnet_type}]:{message} ')
      
  def _send_to_websocker(self,payload:dict[str,Any],thread_id:str,websocker_loop:asyncio.AbstractEventLoop):
    #获取任务调度器
    try:
      current_loop = asyncio.get_running_loop()
    except RuntimeError:
      current_loop = None
    
    coroutine = self.websocker_manger.send_to_thread(payload,thread_id)
    if current_loop and current_loop == websocker_loop:
      #任务调度器里创建一个新任务
      current_loop.create_task(coroutine)
    else:
      #创建一个websocker的任务
      asyncio.run_coroutine_threadsafe(coroutine,websocker_loop)

  def report_tool(self,tool_name:str,args:Optional[dict[str,Any]]=None):
    self._emit(
      "tool_start",
      f"开始执行工具{tool_name}",
      {"tool_name":tool_name,"args:":args})
    
  def report_assistant(
        self,
        assistant_name: str,
        args: Optional[dict[str, Any]] = None,
    ) -> None:
        """报告正在调用某个子智能体"""
        self._emit(
            "assistant_call",
            f"正在调用助手: {assistant_name}",
            {"assistant_name": assistant_name, "args": args},
        )

  def report_task_result(self, result: str) -> None:
      """报告任务最终结果"""
      self._emit("task_result", "任务执行完成", {"result": result})

  def report_session_dir(self, path: str) -> None:
      """报告当前任务工作目录"""
      self._emit("session_created", f"工作目录已创建: {path}", {"path": path})

  def report_task_cancelled(self):
    self._emit("task_cancelled", "任务已取消")
  
    
monitor = ToolMonitor()
    
class ConnectionManger:
  def __init__(self):
    self.active_connection:dict[str,WebSocket]={}
    self.loop:Optional[asyncio.AbstractEventLoop]=None
  
  def set_loop(self,loop:asyncio.AbstractEventLoop):
    #绑定Fastapi的事件循环 并同步到monitor
    self.loop = loop
    monitor.set_websocket_manger(self)
  
  async def connect(self,websocker:WebSocket,thread_id:str):
    await websocker.accept()
    self.active_connection[thread_id] = websocker
    print(f"websocker conncet by f{thread_id}")
  
  def disconnct(self,websocket:WebSocket,thread_id:str):
    if self.active_connection.get(thread_id) is websocket:
      del self.active_connection[thread_id]
      print(f"Client disconnected: {thread_id}")
    else:
      print(f"Stale websocket disconnected, current connection kept: {thread_id}")
    
  async def send_personal_message(self,websokcet:WebSocket,message:str):
    websokcet.send_text(message)
  
  async def send_to_thread(self,message:Optional[dict[str,Any]],thread_id:str):
    if thread_id in self.active_connection:
      websocket = self.active_connection[thread_id]
      await websocket.send_json(message)
      
manager = ConnectionManger()