# 阶段三开发基线与验收环境

根仓库基线为 `6fad75f`，前端仓库基线为 `d777545`，两边工作区均包含阶段二现有改动。阶段二业务库从只读连接核对为 `phase2_002`，与当前迁移头一致。

## 本地配置

后端和前端分别参考各自的 `.env.example`。本地已有 `.env` 时按需补充配置。PowerShell 环境变量优先于文件中的同名值。

- 后端默认从 `fastApiUserTest` 目录读取 `user_items.db`、`auth_user.db` 和 `images`。可分别用 `BUSINESS_DATABASE_URL`、`AUTH_DATABASE_URL` 和 `IMAGE_DIRECTORY` 指向隔离数据。
- 开发环境默认允许 `http://localhost:9000` 和 `http://127.0.0.1:9000`。若前端使用其他端口或局域网地址，把浏览器地址栏中的来源加入 `CORS_ORIGINS`，以逗号分隔。
- 生产环境设置 `APP_ENV=production`、独立生成的 `JWT_SECRET` 和实际的 HTTPS 前端来源。启动报错会指出需要修正的配置键。
- 前端通过 `VITE_BASE_URL` 指定后端地址，默认 `http://localhost:8000`。浏览器端地图配置按前端示例填写。AI 配置仅放后端。真实高德和 AI 凭据应在有权限的环境中联调，本轮验收未覆盖这两项。

## 回归检查

从 `fastApiUserTest` 目录执行以下命令。回归用例使用临时库。

```powershell
.\.venv\Scripts\python.exe config.py
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m unittest test_phase2 test_phase2_extended test_phase3_config
```

从 `xhl_project` 目录执行以下命令。如果 `node --version` 遇到 NVM shim 错误，在当前终端把 `D:\develop\nvm\v22.22.0` 加到 PATH 首位。

```powershell
node --version
npm.cmd run lint:check
npm.cmd run build
```

## 隔离启动

在新的 PowerShell 终端进入 `fastApiUserTest`。以下命令为本次运行单独创建认证库、业务库和上传目录，并关闭可选 AI 调用。

```powershell
$phase3Data = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ("bigtask03-" + [guid]::NewGuid()))
$phase3Path = $phase3Data.FullName.Replace('\', '/')
$env:APP_ENV = 'development'
$env:BUSINESS_DATABASE_URL = "sqlite:///$phase3Path/business.db"
$env:AUTH_DATABASE_URL = "sqlite+aiosqlite:///$phase3Path/auth.db"
$env:IMAGE_DIRECTORY = Join-Path $phase3Data.FullName 'images'
$env:JWT_SECRET = [guid]::NewGuid().ToString('N')
$env:CORS_ORIGINS = 'http://localhost:9000,http://127.0.0.1:9000'
$env:AI_BASE_URL = ' '
$env:AI_API_KEY = ' '
$env:AI_MODEL = ' '
.\.venv\Scripts\python.exe config.py
if ($LASTEXITCODE -ne 0) { throw '后端配置校验失败' }
.\.venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw '业务库迁移失败' }
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

用另一个终端启动前端，使用临时注册的账号验收。`/openapi.json` 可以检查后端是否正常启动。关闭专用终端即可清除本次设置的环境变量，测试数据路径为 `$phase3Data.FullName`。
