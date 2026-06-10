# 前端（团队待办 demo）

> 页面由后端 OpenAPI 契约约束：端点、字段和校验都以 `../spec/todo_api_spec.md` 与 `/openapi.json` 为准。

## 文件

- `index.html`：单页 demo 页面
- `styles.css`：页面样式
- `app.js`：调用 FastAPI 后端的交互逻辑

## 契约约束

| UI 行为 | 来自契约 |
|---|---|
| 创建用户 | `POST /users`，只发送 `{ username }` |
| 创建团队 | `POST /teams`，只发送 `{ name }` |
| 管理成员 | `/teams/{team_id}/members` |
| 团队待办 | `/teams/{team_id}/todos` |
| 待办筛选 | `status=all|active|done` |
| 输入长度 | 用户名 30、团队名 50、待办标题 100 |

## 运行

先启动后端：

```bash
cd code/backend
uvicorn app:app --reload
```

再启动前端静态服务：

```bash
./code/frontend/start_frontend.sh
```

浏览器打开 `http://127.0.0.1:5173`。默认 API 地址是 `http://127.0.0.1:8000`。

如需换端口：

```bash
FRONTEND_PORT=5174 ./code/frontend/start_frontend.sh
```
