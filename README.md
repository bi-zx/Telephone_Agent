# Telephone Agent System

一个边打电话边操作电脑的双智能体系统，实现"一心二用"的智能协作。系统由电话Agent和电脑Agent协同工作，通过语音对话获取用户信息并自动在网页上执行操作。

## 🌟 特性

- 🎤 **实时语音交互**：基于ASR + LLM + TTS的语音对话系统
- 🖥️ **智能网页操作**：基于browser-use框架的自动化浏览器操作
- 🤝 **双Agent协同**：电话Agent与电脑Agent实时通信协作
- ⚡ **并行处理**：电话对话与网页操作同时进行，无互相阻塞
- 🔧 **多Provider支持**：支持多种ASR、LLM、TTS服务提供商
- 🌐 **WebSocket通信**：Agent间通过WebSocket实现实时双向通信
- 📊 **实时监控**：支持延迟监控和日志记录

## 🏗️ 系统架构

```
User ←→ Phone Agent ←→ WebSocket ←→ Computer Agent ←→ Browser
          ↓                            ↓
       ASR+LLM+TTS                 browser-use
```

### 组件说明

#### 电话Agent (Phone Agent)
- **技术栈**：Node.js + WebSocket
- **功能**：语音识别、自然语言理解、语音合成、用户对话管理
- **支持的Provider**：
  - ASR: OpenAI Whisper, SenseVoice (Siliconflow)
  - LLM: OpenAI GPT-4o, OpenRouter GPT-4o/Gemini, ARK Doubao
  - TTS: Fish Audio (Siliconflow)

#### 电脑Agent (Computer Agent)
- **技术栈**：Python + browser-use
- **功能**：网页自动化操作、元素识别与交互、表单填写
- **支持操作**：点击、输入、截图、页面导航等

#### 前端界面 (Frontend)
- **技术栈**：Next.js + React + TypeScript
- **功能**：语音录制、音频播放、实时通信界面

## 📁 项目结构

```
Telephone_Agent/
├── phone_agent/           # 电话Agent（Node.js）
│   ├── server.js         # WebSocket服务器
│   ├── config.js         # 配置文件
│   ├── utils/            # 工具库
│   │   ├── providers/    # ASR/LLM/TTS提供商
│   │   ├── vad.js       # 语音活动检测
│   │   └── ...
│   └── package.json
├── computer_agent/       # 电脑Agent（Python）
│   ├── main.py          # 主程序
│   ├── agent_core.py    # Agent核心逻辑
│   ├── browser_controller.py # 浏览器控制器
│   ├── .env             # 环境变量
│   └── requirements.txt
├── frontend/             # 前端界面（Next.js）
│   ├── pages/           # 页面组件
│   ├── components/      # UI组件
│   └── package.json
├── browser-use/          # browser-use框架（子模块）
├── logs/                # 日志目录
├── start_all.bat        # Windows启动脚本
├── start_all.sh         # Linux/Mac启动脚本
└── README.md
```

## 🚀 快速开始

### 环境要求

- Node.js 16+
- Python 3.11+
- 现代浏览器（支持WebAudio API）
- API密钥（至少一组ASR+LLM+TTS）

### 1. 克隆项目

```bash
git clone [repository-url]
cd Telephone_Agent
```

### 2. 安装依赖

```bash
# 安装电话Agent依赖
cd phone_agent
npm install

# 安装前端依赖
cd frontend
npm install

# 安装电脑Agent依赖
conda create -n telephone_agent python=3.11 -y
conda activate telephone_agent
cd computer_agent
pip install -r requirements.txt

# 下载Silero VAD模型
cd phone_agent/models
wget https://huggingface.co/deepghs/silero-vad-onnx/resolve/main/silero_vad.onnx
```

## ⚙️ 配置说明

### 1. 配置环境变量

创建环境变量文件或设置系统环境变量：

```bash
# OpenAI服务
export OPENAI_API_KEY="your-openai-api-key"

# OpenRouter服务
export OPENROUTER_API_KEY="your-openrouter-api-key"

# ARK(豆包)服务
export ARK_API_KEY="your-ark-api-key"

# Siliconflow服务
export SILICONFLOW_API_KEY="your-siliconflow-api-key"
```

### 2. 配置电话Agent

复制并编辑配置文件：

```bash
cd phone_agent
cp config.js.example config.js
```

编辑 `phone_agent/config.js`：

```javascript
const config = {
  // API Keys
  OPENAI_API_KEY: process.env.OPENAI_API_KEY || 'your-openai-api-key-here',
  OPENROUTER_API_KEY: process.env.OPENROUTER_API_KEY || 'your-openrouter-api-key-here',
  ANTHROPIC_API_KEY: process.env.ANTHROPIC_API_KEY || 'your-anthropic-api-key-here',
  ARK_API_KEY: process.env.ARK_API_KEY || 'your-ark-api-key-here',
  SILICONFLOW_API_KEY: process.env.SILICONFLOW_API_KEY || 'your-siliconflow-api-key-here',
  
  // Provider Selection
  ASR_PROVIDER: 'siliconflow', // 'openai' or 'siliconflow'
  LLM_PROVIDER: 'ark', // 'openai', 'openrouter-gpt4o', 'openrouter-gemini', 'ark'
  TTS_PROVIDER: 'siliconflow', // 'siliconflow' (keep current)
};
```

### 3. 配置电脑Agent

复制并编辑环境变量文件：

```bash
cd computer_agent
cp .env.example .env
```

编辑 `computer_agent/.env`：

```bash
# OpenAI配置（必需）
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4.1

# 电话Agent连接
PHONE_AGENT_WS_URL=ws://localhost:3002/computer-agent
CONNECTION_TIMEOUT=30
RETRY_ATTEMPTS=3

# 浏览器配置
BROWSER_HEADLESS=false
BROWSER_TIMEOUT=30000
BROWSER_VIEWPORT_WIDTH=1280
BROWSER_VIEWPORT_HEIGHT=720

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=computer_agent.log
```

### 4. 推荐配置组合

#### 低延迟配置（中国地区）
```javascript
ASR_PROVIDER: 'siliconflow',      // SenseVoice
LLM_PROVIDER: 'ark',              // 豆包
TTS_PROVIDER: 'siliconflow'       // Fish Audio
```

#### 高精度配置
```javascript
ASR_PROVIDER: 'openai',           // Whisper
LLM_PROVIDER: 'openrouter-gpt4o', // GPT-4o
TTS_PROVIDER: 'siliconflow'       // Fish Audio
```

## 🎯 启动系统

### 方式一：使用启动脚本（推荐）

#### Windows系统
```bat
conda activate telephone_agent

start_all.bat
```

#### Linux/Mac系统
```bash
conda activate telephone_agent

# 添加执行权限
chmod +x start_all.sh

# 运行脚本
./start_all.sh
```

启动脚本会按顺序启动：
1. 电话Agent (端口: 8848)
2. 前端界面 (端口: 3000)
3. 电脑Agent (连接到电话Agent)

### 方式二：手动启动

#### 1. 启动电话Agent
```bash
cd phone_agent
npm start
```

#### 2. 启动前端界面
```bash
cd frontend
npm run dev
```

#### 3. 启动电脑Agent
```bash
conda activate telephone_agent
cd computer_agent
python main.py
```

### 服务访问地址

- **前端界面**: http://localhost:3000
- **电话Agent WebSocket**: ws://localhost:8848
- **电脑Agent**: 通过WebSocket连接到电话Agent

## 🧪 测试系统

### 1. 测试Provider配置

```bash
cd phone_agent

# 测试所有配置的Provider
npm run test:providers

# 运行完整测试套件
node run-tests.js
```

### 2. 功能测试

1. 打开浏览器访问 http://localhost:3000
2. 点击"Start Recording"开始录音
3. 说话测试语音识别和回复
4. 观察电脑Agent是否正常连接和响应

## 📖 使用示例

### 典型工作流程

1. **用户启动系统**
   - 电话Agent主动问候："您好，我将帮助您填写表单，请问您的姓名是？"

2. **用户语音回答**
   - 用户："我叫张三"
   - 电话Agent回复："好的，正在为您填写姓名..."

3. **Agent间协作**
   - 电话Agent发送消息给电脑Agent：`[FROM_PHONE_AGENT] 用户姓名是张三`
   - 电脑Agent在网页中找到并填写姓名字段
   - 电脑Agent回复：`[FROM_COMPUTER_AGENT] 姓名已填写完成`

4. **继续对话**
   - 电话Agent："姓名已填好，请问您的手机号码是？"

### 异常处理

当电脑Agent遇到问题时：
```
电脑Agent → 电话Agent: [FROM_COMPUTER_AGENT] 找不到"下一步"按钮
电话Agent → 用户: "抱歉，页面上似乎没有找到下一步按钮，让我重新寻找一下"
```

## 🛠️ 开发指南

### Agent间通信协议

Agents通过WebSocket使用自然语言通信，消息格式：
```
[FROM_PHONE_AGENT] 用户消息内容
[FROM_COMPUTER_AGENT] 操作结果或错误信息
```

### 添加新的Provider

1. 在 `phone_agent/utils/providers/` 下添加新Provider实现
2. 在 `config.js` 中添加配置
3. 更新 `ASR_PROVIDERS`、`LLM_PROVIDERS` 或 `TTS_PROVIDERS` 配置

### 自定义系统提示词

编辑 `phone_agent/config.js` 中的 `SYSTEM_PROMPT` 字段。

## 🔧 故障排除

### 常见问题

1. **API密钥错误**
   - 检查环境变量是否正确设置
   - 确认API密钥有效且有足够额度

2. **WebSocket连接失败**
   - 确认电话Agent先启动
   - 检查端口是否被占用（默认8848）

3. **语音识别不工作**
   - 检查浏览器麦克风权限
   - 确认VAD模型文件已下载

4. **电脑Agent连接不上**
   - 检查WebSocket URL配置
   - 确认防火墙设置

### 性能优化

- **降低延迟**：使用Siliconflow ASR + ARK LLM
- **提高精度**：使用OpenAI ASR + OpenAI LLM
- **海外部署**：使用OpenRouter避免地域限制

## 📝 日志和监控

### 日志位置
- 电话Agent日志：控制台输出
- 电脑Agent日志：`computer_agent/computer_agent.log`
- 启动脚本日志：`logs/` 目录（Linux/Mac）

### 监控指标
- 语音识别延迟
- LLM响应时间
- TTS生成时间
- WebSocket连接状态

## 🤝 贡献

欢迎提交Issue和Pull Request来改进项目。

## 📄 许可证

MIT License

## 🙏 致谢

- [browser-use](https://github.com/browser-use/browser-use) - 浏览器自动化框架
- OpenAI - 语音和语言模型服务
- Siliconflow - 高效的ASR和TTS服务

---

如有问题，请查看文档或提交Issue获取帮助。