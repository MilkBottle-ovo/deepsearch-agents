
from pathlib import Path
from typing import Annotated

from langchain_core.tools import tool

from app.api.context import get_session_context
from app.api.monitor import monitor
from app.utils.path_utils import resolve_path


@tool
def generate_markdown(
    content: Annotated[str, "要写入Markdown文档的文本内容"],
    filename: Annotated[str, "Markdown文档的文件名（不包含扩展名或包含.md）"],
    path: Annotated[str, "文件保存的绝对路径"] = "",
):
    """
    根据提供的文本内容生成 Markdown 文件

    :param content: 要写入 Markdown 文档的完整文本
    :param filename: 输出文件名，缺少 .md 后缀时会自动补全
    :param path: 可选保存路径；通常由运行时工作目录指令约束为相对路径
    :return: 文件生成结果说明
    """
    print(f"[MarkdownTool] 输入保存路径: {path or '当前会话目录'}")
    monitor.report_tool(tool_name='generate_markdown',args={'content':content,'filename':filename,'path':path})
    if not filename.endswith('.md'):
        filename+='.md'
    
    # print(path)
    if path and path != '.':
        full_name = str(Path(path) / filename)
    else:
        full_name = filename
    
    session_dir = get_session_context()
    
    file_path_str = resolve_path(file_name=full_name,session_dir=session_dir)
    file_path = Path(file_path_str)
    # print(f'\n===这里是generate_markdown tool 内部==== \n full_name:{full_name} \n session_dir:{session_dir}\n file_path:{file_path}\n')
    parent_dir = file_path.parent
    
    if not parent_dir.exists():
        parent_dir.mkdir(parents=True,exist_ok=True)
    
    file_path.write_text(data=content,encoding='utf-8')
    return f"Markdown文件 '{file_path}' 已成功生成并保存。"
    
    
if __name__ == "__main__":
    # 本地调试入口：直接运行本文件可验证 Markdown 写入和路径解析效果
    def get_session_context():
        return "./examples/test_docs"

    test_content = "# 测试文档\n这是 Markdown 生成工具的本地测试内容"
    test_filename = "测试文件"
    test_path = "sub_dir"

    print("===== 开始测试：Markdown 文件生成 =====")
    result = generate_markdown.invoke(
        {"content": test_content, "filename": test_filename, "path": test_path}
    )

    print(f"\n调用结果：{result}")
    if "已成功生成" in result:
        file_path = Path(result.split("'")[1])
        print(f"验证结果：文件 {file_path} {'存在' if file_path.exists() else '不存在'}")