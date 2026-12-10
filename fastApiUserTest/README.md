# FastAPI 失物招领后端开发说明

## SQLite 数据文件

后端使用两个 SQLite 文件，均在启动 FastAPI 时的当前工作目录创建/读取：

- `auth_user.db`：FastAPI Users 认证账户、密码哈希和 JWT 用户 ID。
- `user_items.db`：业务资料、物品和图片元数据。认证 UUID 字符串作为 `users.uuid` 与业务对象关联。

开发时请从 `fastApiUserTest` 目录启动后端，保证文件位置稳定：

```powershell
.venv\Scripts\Activate.ps1
python main.py
```

依赖安装：

```powershell
python -m pip install -r requirements.txt
```

生产环境必须通过 `JWT_SECRET` 设置至少 32 字节的随机密钥；代码内默认值仅供本地开发。

API 文档默认在 `http://localhost:8000/docs`。前端默认服务地址可用 `VITE_BASE_URL` 覆盖；本地开发如后端运行在 8000 端口，应设置为 `http://localhost:8000`，如使用其他端口则填写对应端口。

> 两个数据库暂不合并。需要重置本地测试数据时，先停止后端，再备份后删除对应 `.db` 文件；不要将含有真实用户数据的数据库提交到版本库。
