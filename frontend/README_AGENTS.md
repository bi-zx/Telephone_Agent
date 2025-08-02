# Frontend - 双智能体界面集成

## Phase 1 完成的功能

### ✅ 已实现的功能

1. **双Agent状态显示组件** - 实时显示Phone Agent和Computer Agent连接状态
2. **Agent间通信显示** - 在聊天界面中显示Computer Agent消息
3. **连接状态指示器** - 顶部状态栏和各面板中的连接状态
4. **三列布局** - Chat History、Agent Status、Logs三列显示
5. **移动端适配** - 响应式设计，支持标签页切换

### 🎨 界面变更

#### 1. 顶部状态栏
```typescript
// 新增系统状态概览
<div className="mb-4 bg-white rounded-lg p-3 shadow-sm">
  <div className="flex items-center justify-between">
    <h1>双智能体协同系统</h1>
    <div className="flex items-center gap-3">
      <Phone /> Phone Agent <StatusDot />
      <Monitor /> Computer Agent <StatusDot />
    </div>
    <div>🟢 系统正常 / 🟡 部分在线 / 🔴 系统离线</div>
  </div>
</div>
```

#### 2. Agent状态卡片
```typescript
// Phone Agent状态卡片
<AgentStatusCard
  title="Phone Agent"
  icon={<Phone />}
  status={phoneAgentStatus}
  details={{ 模式: 'WebSocket', 端口: '3001' }}
/>

// Computer Agent状态卡片
<ComputerAgentStatusCard 
  status={{
    connected: boolean,
    port: number,
    queuedMessages: number,
    pendingRequests: number,
    reconnectAttempts: number
  }}
/>
```

#### 3. 增强的聊天消息显示
```typescript
// 支持Computer Agent消息
{message.role === 'system' && message.source === 'computer_agent' ? (
  <div className="bg-purple-50">
    <Monitor className="text-purple-600" />
    [FROM_COMPUTER_AGENT] 消息内容
  </div>
) : (
  // 其他消息类型...
)}
```

#### 4. 三列响应式布局
```typescript
// 桌面端：三列并排显示
<div className="flex flex-col lg:flex-row">
  <div className="lg:w-1/3">Chat History</div>
  <div className="lg:w-1/3">Agent Status</div>
  <div className="lg:w-1/3">Logs</div>
</div>

// 移动端：标签页切换
<TabButton active={activeTab === 'agents'}>Agents</TabButton>
```

### 📱 新增接口和类型

```typescript
// Agent状态接口
interface AgentStatus {
  connected: boolean;
  status: string;
  lastUpdate?: number;
}

interface ComputerAgentStatus {
  connected: boolean;
  port: number;
  queuedMessages: number;
  pendingRequests: number;
  reconnectAttempts: number;
}

// 扩展的聊天消息
interface ChatMessage {
  role: 'user' | 'assistant' | 'transcript' | 'system';
  content: string;
  isFinal?: boolean;
  source?: 'computer_agent' | 'phone_agent';
}

// 扩展的日志类型
interface LogEntry {
  timestamp: number;
  message: string;
  type: 'info' | 'error' | 'latency' | 'llm' | 'agent' | 'tool';
}
```

### 🔄 WebSocket消息处理

#### 新增消息类型处理
```typescript
case 'tool_call':
  addLog(`🔧 工具调用: ${jsonData.tool} - ${jsonData.action}`, 'tool');
  break;

case 'tool_result':
  const icon = jsonData.success ? '✅' : '❌';
  addLog(`${icon} 工具结果: ${jsonData.message}`, 'tool');
  break;

case 'computer_agent_status':
  setComputerAgentStatus(prev => ({ ...prev, ...jsonData.status }));
  addLog(`🖥️ Computer Agent状态更新`, 'agent');
  break;

case 'phone_agent_status':
  setPhoneAgentStatus(prev => ({ ...prev, status: jsonData.status }));
  break;
```

#### 连接状态管理
```typescript
// WebSocket连接时更新状态
websocketRef.current.onopen = () => {
  setPhoneAgentStatus(prev => ({
    ...prev,
    connected: true,
    status: 'connected',
    lastUpdate: Date.now()
  }));
};

// WebSocket断开时更新状态
websocketRef.current.onclose = () => {
  setPhoneAgentStatus(prev => ({
    ...prev,
    connected: false,
    status: 'disconnected',
    lastUpdate: Date.now()
  }));
};
```

### 🎯 关键组件

#### 1. AgentStatusCard
显示单个Agent的状态信息，包括：
- 连接状态指示器
- 状态文本
- 最后更新时间
- 详细信息（端口、模式等）

#### 2. ComputerAgentStatusCard
专门显示Computer Agent状态，包括：
- 连接状态
- 端口信息
- 消息队列状态
- 待处理请求数
- 重连尝试次数

#### 3. 连接概览面板
显示系统整体连接状态：
- Phone ↔ Frontend 连接
- Phone ↔ Computer 连接  
- 整体系统状态

### 📋 日志增强

#### 新增日志类型和样式
```typescript
const typeClasses = {
  error: "text-red-400",
  latency: "text-cyan-400", 
  llm: "text-green-400",
  agent: "text-purple-400",    // 新增
  tool: "text-orange-400",     // 新增
  info: "text-gray-300"
};

const prefixColor = {
  computer: "text-purple-400", // 新增
  phone: "text-blue-400",      // 新增
  vad: "text-purple-400",
  asr: "text-yellow-400",
  server: "text-blue-400"
};
```

#### 智能日志分类
- `🔧 工具调用` - 橙色，工具调用相关
- `✅/❌ 工具结果` - 成功/失败状态
- `🖥️ Computer Agent` - 紫色，Computer Agent相关
- `📱 Phone Agent` - 蓝色，Phone Agent相关

### 🧪 测试页面

创建了专门的测试页面 `/test-agents`：

#### 功能特性
```typescript
// 模拟Agent连接状态切换
const togglePhoneAgent = () => { /* ... */ };
const toggleComputerAgent = () => { /* ... */ };

// 模拟工具调用
const simulateToolCall = () => {
  const actions = ['navigate', 'fill_form', 'click_element', 'take_screenshot'];
  // 随机执行一个操作并显示结果
};
```

#### 测试场景
1. **连接状态测试** - 切换Agent连接状态
2. **工具调用测试** - 模拟Computer Agent操作
3. **消息流测试** - 验证消息显示和分类
4. **响应式测试** - 不同屏幕尺寸下的布局

### 🚀 使用方法

#### 1. 开发环境启动
```bash
cd frontend
npm run dev
```

#### 2. 主界面访问
```
http://localhost:3000       # 主界面
http://localhost:3000/test-agents  # 测试界面
```

#### 3. 功能验证
1. **状态显示** - 观察顶部状态栏的连接指示器
2. **Agent面板** - 查看Agents标签页中的详细状态
3. **聊天增强** - 发送消息时观察Agent间通信
4. **日志分类** - 查看不同类型日志的颜色区分

### 📱 响应式特性

#### 桌面端 (≥1024px)
```
┌─────────────┬─────────────┬─────────────┐
│ Chat        │ Agent       │ Logs        │
│ History     │ Status      │             │
│             │             │             │
└─────────────┴─────────────┴─────────────┘
```

#### 移动端 (<1024px)
```
┌─────────────────────────────────────────┐
│ [Chat] [Agents] [Logs]                  │
├─────────────────────────────────────────┤
│                                         │
│          Active Tab Content             │
│                                         │
└─────────────────────────────────────────┘
```

### 🔮 未来扩展

Phase 2 计划增强：

1. **实时监控** - Agent性能指标图表
2. **操作历史** - Computer Agent操作时间线
3. **错误诊断** - 详细的错误信息和建议
4. **配置面板** - Agent参数实时调整
5. **录制回放** - 操作过程录制和回放

### 🎨 样式系统

#### 状态指示器颜色
- 🟢 `bg-green-500` - 正常连接
- 🔴 `bg-red-500` - 断开连接  
- 🟡 `bg-yellow-500` - 部分在线

#### Agent消息样式
- `bg-purple-50` - Computer Agent消息背景
- `text-purple-600` - Computer Agent图标颜色
- `border-purple-200` - Computer Agent边框

#### 日志类型颜色
- Agent: `text-purple-400`
- Tool: `text-orange-400` 
- Error: `text-red-400`
- Success: `text-green-400`

这个增强的Frontend为双智能体系统提供了直观、响应式和功能丰富的用户界面！