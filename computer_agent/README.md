# Computer Agent

🤖 基于browser-use框架的电脑智能体，支持浏览器自动化操作和与Phone Agent的协同工作。

## 功能特点

### 核心功能
- 🌐 **浏览器自动化**: 基于browser-use框架的强大浏览器操作能力
- 🔗 **WebSocket通信**: 与Phone Agent实时双向通信
- 💻 **CLI独立模式**: 支持命令行独立运行，可脱离Phone Agent工作
- 🔄 **错误处理**: 完善的错误处理和重试机制

### Phase 2 增强功能
- 📝 **增强表单填写**: 支持文本输入、下拉框、单选框、复选框、文件上传
- 🖱️ **智能元素交互**: 智能点击、双击、右键、悬停等操作
- 📊 **页面状态检测**: 加载完成检测、错误页面识别、内容验证
- 📸 **高级截图**: 全页面截图、元素截图、状态监控
- 📄 **内容提取**: 提取文本、链接、表单、HTML等多种页面内容
- ⏳ **智能等待**: 等待元素出现、页面加载、状态变化
- 📜 **页面滚动**: 智能滚动、定位滚动、可见性检测
- 🚨 **对话框处理**: 处理alert、confirm、prompt等JavaScript对话框
- ✅ **表单验证**: 自动验证表单填写完成度和正确性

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
# 运行基础功能测试
python test_browser_use.py

# 运行Phase 2功能测试
python test_phase2_features.py

# 运行Phase 2演示
python demo_phase2.py

# 交互式测试
python test_browser_use.py interactive
```

## 使用方法

### WebSocket模式（与Phone Agent协同）

```bash
# 默认模式，连接到Phone Agent
python main.py

# 连接到自定义Phone Agent地址
python main.py --phone-agent-url ws://localhost:3002/computer-agent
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

### Phase 2 增强功能示例

```bash
# 增强表单填写（支持不同字段类型）
🤖 Computer Agent > advanced_fill name[text]=张三&email[text]=zhang@test.com&gender[radio]=male&interests[checkbox]=sports,music
📝 Enhanced form filling with field types...
✅ 已成功填写表单字段: name, email, gender, interests

# 智能点击（支持不同点击类型）
🤖 Computer Agent > smart_click "submit button" double
🖱️ Smart double-clicking: submit button
✅ 已成功double点击: submit button

# 页面状态检测
🤖 Computer Agent > check_status
📊 Checking page status...
✅ Page Status: loaded, URL: https://example.com, No errors detected

# 等待元素出现
🤖 Computer Agent > wait_element "loading spinner" 10000
⏳ Waiting for element: loading spinner (timeout: 10s)
✅ 元素已找到: loading spinner

# 提取页面内容
🤖 Computer Agent > extract_content forms
📄 Extracting page content: forms
✅ Found 2 forms with 8 input fields

# 页面滚动
🤖 Computer Agent > scroll down page
📜 Scrolling page: down by page
✅ 已成功滚动页面: down

# 表单验证
🤖 Computer Agent > verify_form name=张三&email=zhang@test.com
✅ Form verification completed - all fields filled correctly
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

**基础操作**:
- `navigate` - 页面导航
- `fill_form` - 基础表单填写
- `click_element` - 基础元素点击
- `extract_data` - 基础数据提取
- `take_screenshot` - 截图
- `general_task` - 通用任务

**Phase 2 增强操作**:
- `advanced_fill_form` - 增强表单填写（支持多种字段类型）
- `smart_click` - 智能点击（单击、双击、右键、悬停）
- `check_page_status` - 页面状态检测
- `wait_for_element` - 等待元素出现
- `extract_page_content` - 提取页面内容（文本、链接、表单、HTML）
- `scroll_page` - 页面滚动
- `handle_alert` - 处理JavaScript对话框
- `verify_form` - 表单验证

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
export PHONE_AGENT_WS_URL="ws://localhost:3002/computer-agent"
```

## 许可证

本项目遵循MIT许可证。

## 贡献

欢迎提交Issue和Pull Request来改进项目！