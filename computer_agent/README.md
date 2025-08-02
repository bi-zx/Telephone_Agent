# Computer Agent

🤖 基于browser-use框架的电脑智能体，支持浏览器自动化操作和与Phone Agent的协同工作。

## 功能特点

- 🌐 **浏览器自动化**: 基于browser-use框架的强大浏览器操作能力
- 🔗 **WebSocket通信**: 与Phone Agent实时双向通信
- 💻 **CLI独立模式**: 支持命令行独立运行，可脱离Phone Agent工作
- 📝 **表单填写**: 自动填写网页表单
- 🖱️ **元素交互**: 点击、导航、数据提取等操作
- 📸 **截图功能**: 页面截图和状态监控
- 🔄 **错误处理**: 完善的错误处理和重试机制

## 安装和设置

### 1. 安装依赖

```bash
# 安装Python依赖
pip install -r requirements.txt

# 安装Playwright浏览器
playwright install chromium --with-deps
```

### 2. 配置环境

```bash
# 复制配置文件模板
cp .env.example .env

# 编辑配置文件，设置你的OpenAI API密钥
nano .env
```

必需的配置项：
```env
OPENAI_API_KEY=your_openai_api_key_here
```

### 3. 验证安装

```bash
# 运行测试脚本验证功能
python test_browser_use.py

# 交互式测试
python test_browser_use.py interactive
```

## 使用方法

### WebSocket模式（与Phone Agent协同）

```bash
# 默认模式，连接到Phone Agent
python main.py

# 连接到自定义Phone Agent地址
python main.py --phone-agent-url ws://localhost:3001/computer-agent
```

### CLI独立模式

```bash
# 启动CLI模式
python main.py --mode cli
```

CLI模式支持的命令：
- `help` - 显示帮助信息
- `navigate <url>` - 导航到指定URL
- `fill <field>=<value>` - 填写表单字段
- `click <description>` - 点击元素
- `screenshot` - 截图
- `task <description>` - 执行通用任务
- `status` - 显示状态
- `quit` - 退出

### 命令行参数

```bash
python main.py --help
```

常用参数：
- `--mode {websocket,cli}` - 运行模式
- `--headless` - 无头浏览器模式
- `--model <model>` - OpenAI模型选择
- `--log-level {DEBUG,INFO,WARNING,ERROR}` - 日志级别

## 使用示例

### CLI模式示例

```bash
🤖 Computer Agent > navigate https://google.com
🌐 Navigating to: https://google.com
✅ 已成功导航到 https://google.com

🤖 Computer Agent > task "Search for Python tutorials"
🎯 Executing task: Search for Python tutorials
⏳ This may take a while...
✅ Task completed!

🤖 Computer Agent > screenshot
📸 Taking screenshot...
✅ 已成功截图: screenshot_20240102_143022.png

🤖 Computer Agent > fill name=John&email=john@example.com
📝 Filling form with: ['name', 'email']
✅ 已成功填写表单字段: name, email
```

### WebSocket模式示例

当作为Phone Agent的子系统运行时，Computer Agent会：
1. 自动连接到Phone Agent
2. 接收并执行来自Phone Agent的指令
3. 将操作结果反馈给Phone Agent
4. 支持实时状态监控和错误报告

## 消息协议

### 接收的消息类型

```json
{
  "type": "action",
  "data": {
    "action": "navigate",
    "url": "https://example.com"
  }
}
```

支持的操作类型：
- `navigate` - 页面导航
- `fill_form` - 表单填写
- `click_element` - 元素点击
- `extract_data` - 数据提取
- `take_screenshot` - 截图
- `general_task` - 通用任务

### 发送的消息类型

```json
{
  "type": "result",
  "data": {
    "success": true,
    "message": "操作成功完成",
    "result": "具体结果数据"
  }
}
```

## 项目结构

```
computer_agent/
├── main.py              # 主入口文件
├── agent_core.py        # 核心Agent逻辑
├── websocket_client.py  # WebSocket客户端
├── browser_controller.py # 浏览器控制器
├── message_handler.py   # 消息处理器
├── cli_interface.py     # 命令行接口
├── config.py           # 配置管理
├── test_browser_use.py # 测试脚本
├── requirements.txt    # 依赖列表
├── .env.example       # 配置模板
└── README.md          # 文档
```

## 开发和调试

### 启用调试模式

```bash
python main.py --log-level DEBUG
```

### 测试特定功能

```bash
# 测试所有功能
python test_browser_use.py

# 交互式测试
python test_browser_use.py interactive
```

### 查看日志

日志文件默认保存在 `computer_agent.log`，也会输出到控制台。

## 故障排除

### 常见问题

1. **OpenAI API错误**
   - 检查API密钥是否正确设置
   - 确认账户有足够余额
   - 验证网络连接

2. **Playwright安装问题**
   ```bash
   playwright install chromium --with-deps --force
   ```

3. **WebSocket连接失败**
   - 检查Phone Agent是否正在运行
   - 验证WebSocket URL是否正确
   - 检查防火墙设置

4. **浏览器启动失败**
   ```bash
   # 尝试无头模式
   python main.py --headless
   ```

### 环境变量

确保设置了必要的环境变量：
```bash
export OPENAI_API_KEY="your_api_key"
export PHONE_AGENT_WS_URL="ws://localhost:3001/computer-agent"
```

## 许可证

本项目遵循MIT许可证。

## 贡献

欢迎提交Issue和Pull Request来改进项目！