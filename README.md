# AnnoLite - 简易数据标注工作台

一个轻量级的全栈文本标注平台，支持管理员上传文本、标注员协作标注情感标签（正面/负面/中性），并提供进度统计、一致性分析和数据导出功能。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI + SQLAlchemy + Alembic + SQLite |
| 前端 | React 18 + TypeScript + Vite + Zustand + ECharts |
| 认证 | JWT (httpOnly Cookie) + CSRF 双重提交 Cookie |
| 部署 | Docker Compose + Nginx 反向代理 |

## 快速开始

### Docker 部署（推荐）

1. 配置环境变量：

```bash
cp .env.example backend/.env
# 编辑 backend/.env，至少修改 JWT_SECRET_KEY
```

2. 启动服务：

```bash
docker compose up -d
```

3. 创建管理员账户：

```bash
docker compose exec backend python -m app.scripts.create_admin --username admin --password YourPass123
```

4. 访问 `http://localhost`。

### 本地开发

**后端：**

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env
# 编辑 .env，设置 JWT_SECRET_KEY

# 初始化数据库
alembic upgrade head

# 创建管理员
python -m app.scripts.create_admin --username admin --password Admin123456!

# 启动开发服务器 (http://localhost:8000)
uvicorn app.main:app --reload --port 8000
```

**前端：**

```bash
cd frontend
npm install
npm run dev    # http://localhost:5173，自动代理 /api 到后端
```

## 环境变量

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `JWT_SECRET_KEY` | 是 | - | JWT 签名密钥，生产环境必须使用强密钥 |
| `DATABASE_URL` | 否 | `sqlite:///./data/app.db` | 数据库连接字符串 |
| `JWT_EXPIRE_MINUTES` | 否 | `120` | Token 有效期（分钟） |
| `CORS_ORIGINS` | 否 | `["http://localhost:5173"]` | CORS 允许的源（JSON 数组） |
| `ENV` | 否 | `development` | 运行环境：`development` / `production` |

完整配置参见 [.env.example](.env.example)。

## 项目结构

```
AnnoLite/
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── api/routes/       # API 路由 (auth, projects, annotations, stats, exports)
│   │   ├── core/             # 配置、安全、常量、异常
│   │   ├── models/           # SQLAlchemy 数据模型
│   │   ├── schemas/          # Pydantic 请求/响应模型
│   │   ├── services/         # 业务逻辑层
│   │   ├── repositories/     # 数据访问层
│   │   ├── middleware/       # CSRF 中间件
│   │   ├── scripts/          # 管理脚本 (create_admin)
│   │   └── tests/            # pytest 测试
│   ├── alembic/              # 数据库迁移脚本
│   └── requirements.txt
├── frontend/                 # React 前端
│   ├── src/
│   │   ├── pages/            # 页面组件
│   │   ├── components/       # 通用组件
│   │   ├── api/              # Axios API 封装
│   │   ├── stores/           # Zustand 状态管理
│   │   ├── types/            # TypeScript 类型定义
│   │   └── utils/            # 工具函数
│   └── package.json
├── docker-compose.yml        # Docker 编排
└── .env.example              # 环境变量模板
```

## API 概览

所有 API 前缀为 `/api/v1`，认证通过 httpOnly Cookie 中的 JWT 实现。

| 模块 | 端点 | 说明 |
|------|------|------|
| 认证 | `POST /auth/login` | 登录 |
| | `POST /auth/logout` | 登出 |
| | `GET /auth/me` | 获取当前用户 |
| 用户管理 | `GET/POST /users` | 用户列表/创建（管理员） |
| 项目 | `GET/POST /projects` | 项目列表/创建 |
| | `GET/PUT /projects/{id}` | 项目详情/更新 |
| | `PATCH /projects/{id}/status` | 变更项目状态 |
| 文本上传 | `POST /projects/{id}/text-items/upload` | 上传 CSV/TXT |
| | `GET /projects/{id}/annotations/next` | 获取下一条待标注文本 |
| 标注 | `POST /projects/{id}/annotations` | 提交标注 |
| | `PUT /annotations/{id}` | 更新标注 |
| | `POST /projects/{id}/annotations/skip` | 跳过文本 |
| 统计 | `GET /projects/{id}/stats/progress` | 标注进度 |
| | `GET /projects/{id}/stats/label-distribution` | 标签分布 |
| | `GET /projects/{id}/stats/agreement` | 标注一致性 |
| 导出 | `GET /projects/{id}/exports/annotations.csv` | 导出 CSV |
| 健康检查 | `GET /health` | 服务健康状态 |

## 用户角色

- **管理员 (admin)**：创建项目、管理用户、上传文本、查看统计、导出数据
- **标注员 (annotator)**：浏览任务、标注文本、查看个人历史

## 测试

**后端测试：**

```bash
cd backend
pytest
```

**前端单元测试：**

```bash
cd frontend
npm test
```

**依赖安全审计：**

```bash
cd backend
pip install -r requirements-dev.txt
python -m pip_audit -r requirements.lock.txt

cd ../frontend
npm run audit
```

## 安全特性

- JWT 存储于 httpOnly Cookie，防止 XSS 窃取
- CSRF 双重提交 Cookie 防护
- bcrypt 密码哈希
- 登录接口限流（10次/分钟）
- Nginx 安全响应头（X-Frame-Options, CSP 等）
- Docker 容器以非 root 用户运行
- CSV 导出公式注入防护
- 后端生产依赖使用 `requirements.lock.txt` 和 `pip --require-hashes` 校验
- 前后端提供依赖漏洞扫描命令：`python -m pip_audit` 和 `npm run audit`

## 项目状态机

项目状态流转规则：

```
draft → active → paused ⇄ active
                active → completed → archived
                completed → archived
```

- 空项目（无文本）不允许激活
- 非活跃项目拒绝新标注

## License

MIT
