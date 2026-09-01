import asyncio
import shutil
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, List

import uvicorn
from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.agent.main_agent import run_deep_agent
from app.api.monitor import monitor,manager


@asynccontextmanager
async def lifespan(_app:FastAPI):
  loop = asyncio.get_running_loop()
  manager.set_loop(loop)
  print(f"[Server] WebSocket Manager bound to loop: {id(loop)}")
  yield

app = FastAPI(title="DeepAgents API",lifespan=lifespan)

active_tasks:dict[str,asyncio.Task] = {}

current_path = Path(__file__).resolve().parent
project_path = current_path.parent

output_dir = project_path / 'output'
output_dir.mkdir(exist_ok=True,parents=True)

updated_dir = project_path / 'updated'
updated_dir.mkdir(exist_ok=True,parents=True)

app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

class TaskRequest(BaseModel):
  thread_id:str=None
  query:str

def _forget_task(thread_id:str,task:asyncio.Task):
  if active_tasks.get(thread_id) is task:
    active_tasks.pop(thread_id,None)
  
@app.post('/api/task')
async def run_task(request:TaskRequest):
  thread_id = request.thread_id or str(uuid.uuid4())
  
  old_task = active_tasks.get(thread_id)
  if old_task and not old_task.done():
    old_task.cancel()
  
  task = asyncio.create_task(run_deep_agent(request.query,thread_id))
  active_tasks[thread_id] = task
  task.add_done_callback(lambda finish_task:_forget_task(thread_id,finish_task))
  
  return{'status':'started','thread_id':thread_id}


@app.post("/api/task/{thread_id}/cancel")
async def cancel_task(thread_id: str):
  task = active_tasks.get(thread_id)
  if not task or task.done():
    print(123)
    active_tasks.pop(task,None)
    raise HTTPException(status_code=404,detail="任务不存在或已结束")
  
  print(456)

  task.cancel()
  
  try:
    asyncio.wait_for(task,1.0)
  except asyncio.CancelledError:
    _forget_task(thread_id,task)
    return {'status':'cancelled','thread_id':thread_id}
  except asyncio.TimeoutError:
    return {'status':'cancelling','thread_id':thread_id}
  except Exception as e:
    _forget_task(thread_id,task)
    return {'status':'cancelled','thread_id':thread_id,'message':str(e)}
  
  _forget_task(thread_id,task)
  return {'status':'cancelled','thread_id':thread_id}

@app.post("/api/updated")
async def update_files(files:List[UploadFile],thread_id:str):
  target_dir = updated_dir / f"session_{thread_id}"
  target_dir.mkdir(parents=True,exist_ok=True)
  
  saved_files = []
  for file in files:
    file_path = target_dir/file.filename
    with file_path.open('wb') as buffer:
      shutil.copyfileobj(file_path,buffer)
    saved_files.append(file.filename)
  
  return {"status": "uploaded", "files": saved_files}

@app.post('/api/files')
async def list_files(path:str):
  abs_path = Path(path).resolve()
  output_abs = output_dir.resolve()
  
  try:
    if not abs_path.is_relative_to(output_dir):
      print(f"[ERROR] 拒绝访问: {abs_path} 不在 {output_abs} 目录下")
      return {"error": "拒绝访问: 只能访问输出目录下的文件"}
  except Exception as e:
      print(f"[ERROR] 路径解析失败: {e}")
      return {"error": f"路径无效: {e}"}
  
  if not abs_path.exists():
    return {"error": "目录不存在"}
  
  files=[]
  try:
    for file_path in  abs_path.rglob("*"):
      if file_path.is_file():
        stat = file_path.stat()
        files.append({
          'name':file_path.name,
          'type':'path',
          'path':str(abs_path),
          'size':stat.st_size,
          'mtime':stat.st_mtime,
        })
  except Exception as e:
    print(f"[ERROR] 遍历文件失败: {e}")
    return {"error": str(e)}
  
  files.sort(key=lambda x:x.get('mtime',0),reverse=True)
  return {'fles':files}

@app.post('/api/download')
async def download_file(path:str):
  abs_path = Path(path).resolve()
  output_abs = output_dir.resolve()
  
  try:
    if not abs_path.is_relative_to(output_abs):
        print(f"[ERROR] 拒绝访问: {abs_path} 不在 {output_abs} 目录下")
        return {"error": "拒绝访问: 只能访问输出目录下的文件"} 
  except Exception as e:
    print(f"[ERROR] 路径解析失败: {e}")
    return {"error": f"路径无效: {e}"}
  
  if not abs_path.exists():
    return {'error':'文件不存在'}
  
  if not abs_path.is_file():
    return {'error':'文件错误'}
  
  return FileResponse(path=abs_path,filename=abs_path.name)
    

@app.websocket('/ws/{thread_id}')
async def websocket_endpoint(websocket:WebSocket,thread_id:str):
  print(f"会话向我们发起了请求，要求建立连接：{thread_id} 对应：{websocket}")
  
  await manager.connect(websocket,thread_id)
  
  try:
    while True:
      data = await websocket.receive_text()
      await manager.send_to_thread({
        'type':'pong',
        'message':f'服务器收到消息{data}'
      },thread_id)
      monitor._emit('okkkk','114514',{'kksk':123})
  except WebSocketDisconnect:
    manager.disconnct(websocket,thread_id)
    print(f'[Websocket] 客户端断开 ')
  
  except Exception as e:
    print(f"[WebSocket] 连接异常: {e}")
    manager.disconnct(websocket, thread_id)
    
@app.post('/api/list')
async def lists(p:Annotated[list,Query()]):
  return {'list':p}
    

