# 拾光阶段三运行与验收

阶段三业务库迁移头为 `phase3_001`。开发基线、环境变量和阶段二回归流程见[阶段三开发基线](phase3-baseline.md)。

## 现有安装升级

1. 停止后端及所有向 SQLite 写入的任务。在 `fastApiUserTest` 检查 `.env`，确定业务库、认证库和图片目录。若要在生产环境运行，填写独立 JWT 密钥与实际 HTTPS 来源。
2. 使用新的目录保存协调快照。快照包含业务库、认证库、图片目录和迁移版本清单。数据库使用 SQLite 一致性备份，图片随停写窗口一起复制。

   ```powershell
   .\.venv\Scripts\python.exe config.py
   .\.venv\Scripts\python.exe backup.py backup ..\..\quasar-snapshot-2026-12-16
   .\.venv\Scripts\python.exe -m alembic upgrade head
   ```

3. 使用[一键启动](../启动BigTask03.bat)或分别启动服务。双窗口脚本会先校验配置，再执行迁移，迁移失败的窗口会保留。确认 `/health/live` 和 `/health/ready`。就绪检查会验证认证库、业务库迁移和 outbox、图片目录与清理任务状态。AI 的 `configured` 表示有配置，地图由浏览器侧管理。
4. 使用需要审核权限的账号登录，将个人中心显示的账号 UUID 填入后端 `ADMIN_USER_IDS` 并重启。该账号可从右上角账号菜单进入内容管理。配置 `MODERATION_CONTACT_EMAIL` 可以在不可用提示中添加申诉邮箱。

## 恢复演练

在专用 PowerShell 终端执行以下命令，将恢复出的各项路径临时指向新目录。程序要求目标目录全新，停止服务后可使用同一份快照重复演练。

```powershell
.\.venv\Scripts\python.exe backup.py restore ..\..\quasar-snapshot-2026-12-16 ..\..\quasar-recovery-test
$recoveryPath = (Resolve-Path ..\..\quasar-recovery-test).Path.Replace('\', '/')
$env:BUSINESS_DATABASE_URL = "sqlite:///$recoveryPath/business.db"
$env:AUTH_DATABASE_URL = "sqlite+aiosqlite:///$recoveryPath/auth.db"
$env:IMAGE_DIRECTORY = "$recoveryPath/images"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

验证原测试账号能登录，账户 UUID 与业务资料关联、详情图片和通知可用，已有 SSE 游标可继续回放。旧备份应先恢复到新目录再升级。在恢复演练中使用相同的 JWT 配置才能复用已有测试令牌。

## 实时事件与保留

业务变更与 outbox 在同一事务提交。通知也在该事务生成，使用去重键。留言只推送必要的事件类型和记录编号，前端重新读取分页正文。留言和通知各有独立 SSE 连接，通知按登录账号隔离。

- `Last-Event-ID` 或 `after_id` 可继续回放。收到 `resync_required` 时重新查询当前内容并使用帧里的新游标。
- 单进程限制每个账号或访客 IP 六条连接、每个订阅目标 40 条、全局 100 条。空闲心跳间隔约 15 秒，浏览器关闭面板或进入后台时释放相应连接。
- 本机部署使用单一 Uvicorn worker。反向代理对 SSE 路径关闭响应缓冲，读取超时设为至少 60 秒。跨实例部署需另行验证认证、连接预算和事件分发。
- 默认保留事件 7 天、已读通知 180 天，未读通知保留。设置 `RETENTION_CLEANUP_INTERVAL_SECONDS=0` 可关闭自动清理，手动执行 `python -m sql_app.maintenance`。清理不删除上传文件。

## 匹配评测

固定文本评测集包含 9 个手工标注的匿名构造查询，其中 8 个有正例、1 个没有正例。非相关候选由同类型候选池和标签确定。P@3 使用固定分母 3，对全部查询取平均。Recall@3 与 MRR 对有正例的 8 个查询取平均。样例检验排序和降级路径，结果只说明该样例集的表现。

```powershell
.\.venv\Scripts\python.exe -m sql_app.evaluation --mode rules
.\.venv\Scripts\python.exe -m sql_app.evaluation --mode hybrid
```

输出 JSON 可作为报告导出，包含数据集和排序版本、样本量、模式分布、耗时和逐例排序。管理页保存各请求模式的最近一次结果。图文评测只读取 `EVALUATION_IMAGE_DIRECTORY` 中的 `q01.png` 至 `q09.png` 与 `item-1.png` 至 `item-8.png`。文件须为获准用于当前视觉服务的测试素材。缺少样本图片、配置或服务响应时，该查询按规则运行并计入降级比例。

## 可复现验收

后端与数据恢复从 `fastApiUserTest` 运行。两个命令使用临时数据。

```powershell
.\.venv\Scripts\python.exe -m unittest test_phase2 test_phase2_extended test_phase3_config test_phase3
.\.venv\Scripts\python.exe verify_phase3.py
```

浏览器验收先运行 `python verify_phase3.py --serve` 启动独立的测试 API，再将前端构建产物从端口 9000 提供。前端构建使用 `VITE_BASE_URL=http://localhost:8000`。浏览器脚本使用已安装的 Playwright 和 Chrome，可用 `PHASE3_PLAYWRIGHT_MODULE` 指向现有 Playwright 模块。不启动真实业务库。

```powershell
node xhl_project/scripts/phase3-browser-check.cjs
```

如保留了阶段二前端构建，可在端口 9011 提供，并设置 `PHASE3_BASELINE_URL=http://127.0.0.1:9011`。脚本将用同一测试库记录前后首页截图。重新跑完整浏览器流程前应重启测试 API，以清除上次的发布与举报。

## 演示顺序

用拾光的独立入口 `/#/big-task03`。账号 A 发布线索，账号 B 进入详情发留言并举报线索。回到账号 A，打开通知、确认未读数与详情。管理员处理队列中的举报，检查公开详情失效并从处理记录恢复。在智能找物中查看分项理由并更新反馈，在管理区查看评测版本、样本量和实际运行模式。用健康检查、重启回放和恢复演练记录收尾。
