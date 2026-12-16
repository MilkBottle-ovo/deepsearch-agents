
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, Security, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm, SecurityScopes
import jwt
from pwdlib import PasswordHash
from pydantic import BaseModel

SECRET_KEY = "7a6507b646ac95a196707b6622f02227ee15779b6d8dc7429d09cdb389a50386"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

password_hash = PasswordHash.recommended()

DUMMY_HASH = password_hash.hash('dummyhash')

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='token',scopes={'me':'this is me','items':'this is items'})

app = FastAPI()

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "$argon2id$v=19$m=65536,t=3,p=4$wagCPXjifgvUFBzq4hqe3w$CYaIb8sB+wtD+Vu/P4uod1+Qof8h+1g7bbDlBID48Rc",
        "disabled": False,
    }
}

class Token(BaseModel):
  access_token:str
  token_type:str

class TokenData(BaseModel):
  username:str
  scopes:list[str]

class User(BaseModel):
  username: str
  email: str | None = None
  full_name: str | None = None
  disabled: bool | None = None
  
class UserDB(User):
  hashed_password:str

def verify_password(password,hash_password):
  return password_hash.verify(password,hash_password)

def get_password_hash(password:str):
  return password_hash.hash(password)

def get_user(db,username:str):
  if username in db:
    user = db[username]
    return UserDB(**user)

#验证用户密码和用户名 密码获得用户信息
def authenticate_user(db,username,password):
  user = get_user(db,username)
  if not user:
    verify_password(password,DUMMY_HASH)
    return False
  if not verify_password(password,user.hashed_password):
    return False
    
  return user

#创建jwt
def create_access_token(data:dict,exprice_time:timedelta):
  to_encode = data.copy()
  
  if exprice_time:
    exprice = datetime.now(timezone.utc)+exprice_time
  else:
    exprice = datetime.now(timezone.utc)+timedelta(minutes=15)
  
  to_encode.update({'exp':exprice})
  
  across_token = jwt.encode(to_encode,SECRET_KEY,ALGORITHM)
  
  return across_token

#验证用户token 获得用户信息
def get_current_user(security_scopes:SecurityScopes,token:Annotated[str,Depends(oauth2_scheme)]):
  if security_scopes.scopes:
    authenticate_value = f'Bearer scopes="{security_scopes.scope_str}"'
  else: 
    authenticate_value = 'Bearer'
  
  credentials_exception = HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Could not validate credentials",
      headers={"WWW-Authenticate": authenticate_value},
  )
  try:
    
    payload = jwt.decode(token,SECRET_KEY,ALGORITHM)
    username = payload.get('sub')
    if not username:
          raise credentials_exception
    
    token_scope = payload.get('scope',"").split(' ')
    token_data = TokenData(username=username,scopes=token_scope)
    
  except jwt.InvalidTokenError:
    raise credentials_exception

  user = get_user(fake_users_db,token_data.username)
  if not user:
    raise credentials_exception
  for scope in security_scopes.scopes:
    if scope not in token_data.scopes:
      raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not enought permissions",
        headers={"WWW-Authenticate":authenticate_value}
      )
  
  return user

async def get_current_active_user(
    current_user: Annotated[User, Security(get_current_user,scopes=['me'])],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
  
@app.post("/token")
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    user = authenticate_user(fake_users_db, form_data.username, form_data.password)
    if not user:
      raise HTTPException(
          status_code=status.HTTP_401_UNAUTHORIZED,
          detail="Incorrect username or password",
          headers={"WWW-Authenticate": "Bearer"},
      )
    print(form_data.scopes)
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        {"sub": user.username,"scope":" ".join(form_data.scopes)}, access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")


@app.get("/users/me/")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    return current_user


@app.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[User, Security(get_current_active_user,scopes=['items'])],
):
    return [{"item_id": "Foo", "owner": current_user.username}]
    

## 总结
## 密码获得了token
## token用于获得用户的一些信息 
## 这样更安全 不用频繁的密码获得用户信息 只需要一个随时可以过期的凭证获取信息