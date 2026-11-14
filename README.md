# 喵家档案 · 视觉风格教学版

本项目复制自 `miaojia-archive`，后端沿用原项目接口。首页采用 Japanese Minimalist（日系极简）风格，并支持建立和查看多只猫咪的基本档案。

## 最终首页风格

本次首页采用 **Japanese Minimalist（日系极简）**：用自然留白、细线分隔和清晰字级呈现猫咪档案，保持安静、易读的感觉。

- 背景浅蓝灰：`#F2F5F8`
- 主色靛蓝：`#2B4C6F`
- 正文深灰：`#2C363F`
- 点缀蓝灰：`#5B82A6`、鼠尾草绿：`#7A9A8B`
- 分隔线：`#D3DEEA`

十种风格草稿、对应提示词、14 种现有风格简评和最终选择记录见 [`style-exploration/`](style-exploration/index.html)。首页保留原有导航、四类功能、三步开始、CTA 和后端连接状态；最终页面只呈现选定的日系极简风格。

## 猫咪档案功能

- 从首页进入猫咪列表，也可以直接开始创建档案。
- 添加多只猫咪，填写名字、照片、品种、生日、性别、体重、性格关键词和备注；名字为必填项。
- 体重可以不填。填写时只接受 0.1 到 15 kg，最多一位小数；空白可以保存，超出范围、负数或更多小数位会提示并阻止保存。
- 查看每只猫的完整资料，支持编辑和删除，也可以搜索名字或品种。
- 档案保存在当前浏览器的本地存储中，刷新或重新打开同一个本地网站地址后仍可查看。
- 表单会提示必填项、体重范围和照片问题；如果保存失败，会保留表单内容并显示提示。

### 目前的限制与下一步

当前版本把数据保存在本机浏览器，没有账号或云端数据库，所以不会自动同步到其他设备或浏览器。档案可以记下当前体重，并限制在 0.1 到 15 kg。后续可以增加后端数据库、家庭成员共享、体重变化记录，以及疫苗和就诊提醒。

## 本次作业提交

提交 GitHub 仓库链接，并附上截图或操作演示，展示新增档案、查看多只猫，以及重新打开网站后档案仍保留。提交时可以简单说明上述已实现功能和下一步计划。

### 实现方式

- `frontend/src/App.vue`：首页、猫咪列表、档案表单和详情页，以及浏览器本地保存逻辑。
- `frontend/src/themes/base.css`：最终选定的日系极简视觉样式和响应式布局。
- `frontend/public/welcome-cat.jpg`：首页使用的猫咪照片。

## 环境要求

- Node.js 20+
- Python 3.10+

## 安装与启动后端

### Windows PowerShell

在项目根目录打开 PowerShell：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### macOS / Linux

在项目根目录打开终端：

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

后端地址：<http://127.0.0.1:8000>

- 健康检查：<http://127.0.0.1:8000/api/health>
- 消息接口：<http://127.0.0.1:8000/api/message>
- Swagger API 文档：<http://127.0.0.1:8000/docs>

健康检查预期返回：

```json
{"status":"ok"}
```

消息接口预期返回：

```json
{"message":"喵家档案后端连接成功"}
```

## 安装与启动前端

另开一个终端，在项目根目录运行（Windows PowerShell、macOS 和 Linux 命令相同）：

```bash
cd frontend
npm ci
npm run dev
```

前端地址：<http://localhost:5173>

前端默认请求 `http://127.0.0.1:8000`。如需更换后端地址，可在 `frontend` 目录创建 `.env` 文件并设置：

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## 验证流程

1. 启动后端和前端。
2. 打开 <http://localhost:5173>，页脚的状态点应为绿色，并显示后端消息。
3. 在后端终端按 `Ctrl+C` 停止后端，刷新页面，页脚应显示"后端暂不可用"和"重试"按钮。
4. 重新运行后端启动命令，点击页脚的"重试"，页面应恢复显示成功消息。
5. 单独访问上面的健康检查和消息接口地址，检查 JSON 响应。

运行后端测试：

Windows PowerShell：

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

macOS / Linux：

```bash
cd backend
source .venv/bin/activate
python -m unittest discover -s tests -v
```
