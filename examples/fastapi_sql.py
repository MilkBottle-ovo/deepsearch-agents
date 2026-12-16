from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Query
from sqlmodel import Field, SQLModel, Session, create_engine, select


class HeroBase(SQLModel):
  name:str = Field(index=True)
  age:int|None = Field(default=None,index=True)

class Hero(HeroBase,table=True):
  id:int|None = Field(default=None,primary_key=True)
  secrect_name:str
  
class HeroPublic(HeroBase):
  id:int
  
class HeroCreate(HeroBase):
  secrect_name:str

class HeroUpdate(HeroBase):
  secrect_name:str
  
sql_filename='database_db'
sql_url = f'sqlite:///{sql_filename}'
engine = create_engine(sql_url,connect_args={'check_same_thread':False})

def create_sql():
  SQLModel.metadata.create_all(engine)
  
def get_session():
  with Session(engine) as session:
    yield session

SessionDep = Annotated[Session,Depends(get_session)]

@asynccontextmanager
async def lifespan(app:FastAPI):
  create_sql()
  yield

app = FastAPI(lifespan = lifespan)

router = APIRouter(
  prefix='/heroes',
  tags=['heroes'],
  dependencies=SessionDep,
  
)

@app.post('/heroes',response_model=HeroPublic)
async def create_hero(hero:HeroCreate,session:SessionDep):
  hero = Hero.model_validate(hero)
  session.add(hero)
  session.commit()
  session.refresh(hero)
  return hero
  
@app.get('/heroes',response_model=list[HeroPublic])
async def get_hero_list(session:SessionDep,offset:int=0,limit:Annotated[int,Query(le=100)] = 100):
  response_list = session.exec(select(Hero).offset(offset).limit(limit)).all()
  return response_list

@app.get('/heroes/{hero_id}',response_model=HeroPublic)
async def get_hero(session:SessionDep,hero_id:int):
  hero = session.get(Hero,hero_id)
  return hero

@app.patch('/heros/{hero_id}',response_model=HeroPublic)
async def patch_hero(hero_id:int,hero:HeroUpdate,session:SessionDep):
  hero_old = session.get(Hero,hero_id)
  hero = hero.model_dump(exclude_unset=True)
  hero_new = hero_old.sqlmodel_update(hero)
  session.add(hero_new)
  session.commit()
  session.refresh(hero_new)
  return hero_new

@app.delete('/hero/{hero_id}')
async def delete_hero(hero_id:int,session:SessionDep):
  hero = session.get(Hero,hero_id)
  session.delete(hero)
  session.commit()
  return{"delete":"True"}
