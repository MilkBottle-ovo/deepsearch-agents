

# from pathlib import Path


# str = "workflow/session_id/report.md"
# print(str.lstrip('/'))
# path = Path(str).resolve()
# parts = path.parts
# for index in range(len(parts)):
#   print(parts[index])

import asyncio
import datetime


# async def test():
#   try:
#     # 假设里面要运行3秒 假设有for循环运行了3秒
#     print("test begin")
#     await asyncio.sleep(2)
#   except asyncio.CancelledError:
#     print("task cancelled")
    
# def fun(a):
#   print('callback')

# async def main():
#   loop = asyncio.get_event_loop()
#   task = loop.create_task(test())
#   task.add_done_callback(fun)
#   await asyncio.sleep(1)
#   task.cancel()
  
#   await asyncio.sleep(5)

# asyncio.run(main())

print(datetime.time())
dict_t = {
  'a':'a',
  'b':'b'
}
print(*dict_t)
print(**dict_t)