# Phone Agent - Computer Agent 集成文档

## Phase 1 完成的功能

### ✅ 已实现的功能

1. **Computer Agent WebSocket连接管理** (`utils/computerAgentConnection.js`)
2. **LLM工具函数** - `send_message_to_computer_agent`
3. **消息历史集成** - 支持Computer Agent消息
4. **WebSocket服务端** - 在端口3002接受Computer Agent连接
5. **集成测试** - Phone Agent与Computer Agent通信测试

### 🏗️ 架构变更

```
Phone Agent (Node.js)
├── server.js (主服务器)
│   ├── ConnectionHandler (增强)
│   │   ├── Computer Agent 连接管理
│   │   ├── LLM 工具函数支持
│   │   └── 消息历史集成
│   └── WebSocket Server (端口3001 - Frontend)
│
└── ComputerAgentConnection (新增)
    └── WebSocket Server (端口3002 - Computer Agent)
```

## 使用指南

### 1. 启动测试环境

#### 方法一：自动化测试
```bash
# 运行完整的集成测试
cd phone_agent
node test_computer_agent_integration.js

# 运行交互式测试模式
node test_computer_agent_integration.js --interactive
```

#### 方法二：手动测试
```bash
# 终端1：启动Phone Agent
cd phone_agent
node server.js

# 终端2：启动Computer Agent (CLI模式测试)
cd computer_agent
python main.py --mode cli

# 终端3：启动Computer Agent (WebSocket模式)
cd computer_agent  
python main.py --mode websocket --phone-agent-url ws://localhost:3002/computer-agent
```

### 2. 测试功能

#### LLM工具调用测试
Phone Agent现在支持以下Computer Agent工具：

```javascript
// 可用的工具函数
send_message_to_computer_agent({
  action: "navigate",
  data: { url: "https://google.com" }
})

send_message_to_computer_agent({
  action: "fill_form", 
  data: { 
    form_data: { name: "John", email: "john@example.com" },
    target_url: "https://example.com/form"
  }
})

send_message_to_computer_agent({
  action: "click_element",
  data: { element_description: "submit button" }
})

send_message_to_computer_agent({
  action: "take_screenshot",
  data: {}
})

send_message_to_computer_agent({
  action: "general_task",
  data: { task: "Search for Python tutorials on Google" }
})
```

#### WebSocket消息格式

**Phone Agent → Computer Agent:**
```json
{
  "id": "unique_id",
  "timestamp": 1642521600000,
  "from_agent": "phone_agent",
  "to_agent": "computer_agent", 
  "type": "action",
  "data": {
    "action": "navigate",
    "url": "https://google.com"
  }
}
```

**Computer Agent → Phone Agent:**
```json
{
  "id": "unique_id",
  "timestamp": 1642521600000,
  "from_agent": "computer_agent",
  "to_agent": "phone_agent",
  "type": "response", 
  "data": {
    "request_id": "original_request_id",
    "success": true,
    "message": "已成功导航到 https://google.com"
  }
}
```

### 3. 系统提示增强

Phone Agent的系统提示现在包含Computer Agent信息：

```
你现在与一个电脑智能体协同工作。电脑智能体可以帮你操作浏览器完成各种任务。

电脑智能体状态: 已连接/未连接

当用户需要网页操作时，你可以使用以下工具：
- send_message_to_computer_agent: 发送指令给电脑智能体

请根据用户需求，在适当时机调用电脑智能体来协助完成任务。
```

### 4. 错误处理

- **连接失败**: 消息会被队列化，等待重连后发送
- **超时处理**: 30秒超时机制
- **错误反馈**: Computer Agent错误会显示在对话历史中

### 5. 状态监控

```javascript
// 获取Computer Agent连接状态
const status = computerAgentConnection.getStatus();
console.log(status);
// {
//   connected: true,
//   port: 3002,
//   queuedMessages: 0,
//   pendingRequests: 1,
//   reconnectAttempts: 0
// }
```

## 测试场景

### 场景1：基本连接测试
1. 启动Phone Agent
2. 启动Computer Agent (WebSocket模式)
3. 验证连接状态
4. 测试心跳消息

### 场景2：工具调用测试
1. 通过LLM触发Computer Agent操作
2. 验证消息传递
3. 检查响应处理
4. 确认消息历史更新

### 场景3：错误处理测试
1. 断开Computer Agent连接
2. 发送操作指令
3. 验证消息队列机制
4. 重连后验证消息处理

### 场景4：并发操作测试
1. 同时发送多个操作指令
2. 验证请求/响应匹配
3. 检查超时处理
4. 确认状态一致性

## 故障排除

### 常见问题

1. **Computer Agent连接失败**
   ```bash
   # 检查端口是否被占用
   netstat -an | findstr :3002
   
   # 检查防火墙设置
   # 确保Computer Agent指向正确的WebSocket URL
   ```

2. **工具调用超时**
   ```javascript
   // 增加超时时间 (computerAgentConnection.js)
   const timeout = setTimeout(() => {
     // 从30秒增加到60秒
   }, 60000);
   ```

3. **消息格式错误**
   ```javascript
   // 检查工具调用参数格式
   console.log(toolCall.function.arguments);
   ```

## 下一步开发

Phase 2 计划：

1. **前端集成** - 显示Computer Agent状态
2. **高级错误处理** - 重试机制和错误恢复
3. **性能优化** - 消息批处理和缓存
4. **安全增强** - 认证和授权机制
5. **监控和日志** - 详细的操作日志

## API参考

### ComputerAgentConnection类

#### 构造函数
```javascript
new ComputerAgentConnection(port = 3002)
```

#### 方法
- `sendMessage(type, data, waitForResponse)` - 发送消息
- `sendAction(action, data)` - 发送操作指令
- `getStatus()` - 获取连接状态
- `close()` - 关闭连接

#### 便捷方法
- `navigate(url)` - 导航到URL
- `fillForm(formData, targetUrl)` - 填写表单
- `clickElement(description)` - 点击元素
- `takeScreenshot()` - 截图
- `executeTask(description)` - 执行通用任务

这个集成为Phase 2的进一步开发奠定了坚实的基础！