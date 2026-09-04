
import os

from dotenv import find_dotenv, load_dotenv
from langchain_core.tools import tool
from mysql.connector import Error, connect

from app.api.monitor import monitor

load_dotenv(find_dotenv())

def get_db_config():
  config = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DATABASE"),
    "charset": os.getenv("MYSQL_CHARSET", "utf8mb4"),
    "collation": os.getenv("MYSQL_COLLATION", "utf8mb4_unicode_ci"),
    "autocommit": True,
    "sql_mode": os.getenv("MYSQL_SQL_MODE", "TRADITIONAL"),
  }
  config = {k:v for k,v in config.items() if v is not None}
  
  required_key =  ['user','password','database']
  
  miss_key = [key for key in required_key if key not in config]
  
  if miss_key:
    raise ValueError(f"缺少核心字段 [{','.join(miss_key)}]")

  return config
    


@tool
def list_sql_tables()->str:
  """
  查询当前数据库中所有可用表

  作用：让模型先识别真实可用的表名，方便后续预览表结构和编写自定义 SQL。
  :return: 有表：可用的表有：表1,表2,表3...
  没有表：没有可用的表
  出现异常：查询出现异常：异常信息
  """
  
  monitor.report_tool(tool_name="数据库表名查询工具：list_sql_tables", args={})
  config = get_db_config()
  try:
    
    with connect(**config) as conn:
      with conn.cursor() as cursor:
        sql = 'show tables'
        cursor.execute(sql)
        tables = cursor.fetchall()
        tables = [table[0] for table in tables]
        if not tables:
          return '没有表:没有可用的表'
        
        return f"有表: {','.join(tables)}"
  except Error as e:
    print(f"出现异常:{str(e)}")


@tool 
def get_table_data(table_name:str)->str:
  """
    查询指定表的前 100 行数据

    当前工具调用之前，应先调用 list_sql_tables 完成表名校验。
    此工具的作用：
    1. 完成单表样例数据查询
    2. 为多表查询提供表结构信息和数据格式参考
    :param table_name: 表名
    :return: CSV 格式数据
             1. 第一行是列信息，列之间使用英文逗号分隔
             2. 第二行开始是表数据，值之间也使用英文逗号分隔
             3. 行和行之间使用 \n 分隔
             4. 至多查询 100 条表数据
             例如：
                id,name,age\n -> 列头
                1,张三,18\n
                1,张三,18\n
                1,张三,18\n -> 至多查询 100 条
  """
  monitor.report_tool(tool_name='get_table_data',args={'table_name':table_name})
  config = get_db_config()
  
  try:
    with connect(**config)as conn:
        with conn.cursor() as cursor:
          # 为了安全，移除表名中的特殊字符，并只取第一个单词作为表名
          safe_tabel_name = table_name.replace('`','').replace(';','').split()[0]
          sql = f'select * from {safe_tabel_name} limit 100'
          cursor.execute(sql)
          
          description = cursor.description
          if not description:
            return f"数据表 {table_name} 暂无数据。"
    
          columns = [des[0] for des in description]
          results = cursor.fetchall()
          rows = [','.join(map(str,row)) for row in results]
              
          header_str = ",".join(columns)
          data_str = "\n".join(rows)
          return header_str+'\n'+data_str
  except Error as e:
    return f"查询出现异常：{str(e)}"
  
@tool
def execute_sql_query(query:str)->str:
  """
    执行自定义 SQL 查询

    切记：执行之前，需要通过 list_sql_tables 明确表名，
    再通过 get_table_data 明确表结构和数据格式。
    适合多表关联、筛选、聚合、排序等复杂查询。
    :param query: 要执行的自定义 SQL 语句
    :return: CSV 格式数据
            1. 第一行是列信息，列之间使用英文逗号分隔
            2. 第二行开始是表数据，值之间也使用英文逗号分隔
            3. 行和行之间使用 \n 分隔
            例如：
              id,name,age\n -> 列头
              1,张三,18\n
              1,张三,18\n
  """
  start_query = query.split()[0]
  if start_query.lower() not in ['select','show']:
    return f"为了数据安全 只有只读模式 请用 select和 show 开头{query}"
  
  monitor.report_tool(tool_name='execute_sql_query',args={'query':query})
  config = get_db_config()
  
  try:
    with connect(**config) as conn:
      with conn.cursor() as cursor:
        
        description = cursor.description
        if not description:
          return f"执行自定义 SQL 语句没有查询结,SQL 为：{query}"
        
        columns = [des[0] for des in description]
        results = cursor.fetchall()
        rows = [','.join(map(str,row)) for row in results]
        
        header_str = ",".join(columns)
        data_str = "\n".join(rows)
        
        return f"{header_str}'\n'{data_str}"
  except Error as e:
    return f"查询出现异常：{str(e)}"

if __name__ == '__main__':
  # try:
  #   print(get_db_config())
  # except ValueError as e:
  #   print(e)
  # get_table_data.invoke({'table_name' : 'drugs'})
  
  # print(list_sql_tables.invoke({}))
  # print(get_table_data.invoke('drugs; select * from inventory'))
  
  print(
    execute_sql_query.invoke(
      {
          "query": "SELECT * FROM `drugs` dgs join sales_records srd on dgs.drug_id = srd.drug_id"
      }
    )
  )