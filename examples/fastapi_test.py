from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class Item(BaseModel):
    title: str
    timestamp: datetime
    description: str | None = None


app = FastAPI()


@app.put("/items/{id}")
def update_item(id: str, item: Item):
    json_compatible_item_data = jsonable_encoder()
    return JSONResponse(content=json_compatible_item_data)
  
class DeepClass:
  def __init__(self,a:str):
    self.a = a
  
  def __call__(self, p:str=""):
    if not p:
      return 'p is none'
    else:
      return f'p is {p}'

deep_class = DeepClass('abc')

@app.get('/test')
def kksk(f:Annotated[str,Depends(deep_class)]):
  return {'f':f'f is {f}'}