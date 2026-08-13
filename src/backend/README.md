# 本地简历服务

该服务将 PDF 简历存入当前选择的数据库 `resume_file` 表，而不是保存本机路径。上传后删除本地源文件仍可下载。

1. 复制 `.env.example` 为 `.env`，填写本机数据库连接字符串和随机会话密钥；`.env` 已被 Git 忽略。
2. 安装基础依赖：`python -m pip install -r requirements.txt`；PostgreSQL 模式额外安装 `psycopg`，SQL Server 模式额外安装 `pyodbc bcrypt`。
3. 分别对 PostgreSQL 或 SQL Server 执行对应的 `database/*/006_resume_file.sql`。
4. 启动：`python app.py`，浏览器打开 `http://127.0.0.1:5000`。

上传接口要求申请人登录；校验 PDF 扩展名、MIME、文件头与 10 MB 大小上限，并采用参数化查询。当前每位申请人仅保存一份最新简历，重复上传会替换旧文件。
