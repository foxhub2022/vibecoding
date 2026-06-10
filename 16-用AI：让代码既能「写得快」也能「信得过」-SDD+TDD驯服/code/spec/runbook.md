# 团队待办 Demo · 启动说明

> 本文档说明如何在本地启动团队待办 demo。后端默认监听 `http://127.0.0.1:8000`，前端默认调用这个地址。

## 1. 准备环境

在项目根目录执行：

```bash
source code/backend/activate_pyenv.sh
pip install -r code/backend/requirements.txt
```

## 2. 运行测试

在项目根目录执行：

```bash
python -m pytest code/tests -q
```

预期结果：

```text
20 passed
```

## 3. 启动后端

在项目根目录执行：

```bash
cd code/backend
uvicorn app:app --reload
```

启动后可访问：

- API 文档：`http://127.0.0.1:8000/docs`
- OpenAPI 契约：`http://127.0.0.1:8000/openapi.json`

后端运行数据默认写入：

```text
code/backend/todos.db
```

## 4. 启动前端

另开一个终端，在项目根目录执行：

```bash
./code/frontend/start_frontend.sh
```

浏览器打开：

```text
http://127.0.0.1:5173
```

如需换端口：

```bash
FRONTEND_PORT=5174 ./code/frontend/start_frontend.sh
```

## 5. Demo 操作顺序

1. 创建用户。
2. 创建团队。
3. 选择团队。
4. 添加团队成员。
5. 创建团队待办。
6. 勾选完成、筛选、编辑或删除团队待办。

## 6. 清空演示数据

停止后端后删除 SQLite 数据库：

```bash
rm code/backend/todos.db
```
