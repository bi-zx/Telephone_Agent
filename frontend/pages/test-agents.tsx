import React, { useState } from 'react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Monitor, Phone, Wifi, WifiOff, Settings, Play, Pause } from 'lucide-react';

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

export default function TestAgents() {
  const [phoneAgentStatus, setPhoneAgentStatus] = useState<AgentStatus>({
    connected: true,
    status: 'connected',
    lastUpdate: Date.now()
  });

  const [computerAgentStatus, setComputerAgentStatus] = useState<ComputerAgentStatus>({
    connected: true,
    port: 3002,
    queuedMessages: 0,
    pendingRequests: 2,
    reconnectAttempts: 0
  });

  const [logs, setLogs] = useState([
    { timestamp: Date.now() - 5000, message: '🚀 System started', type: 'info' },
    { timestamp: Date.now() - 4000, message: '📡 Phone Agent connected on port 3001', type: 'agent' },
    { timestamp: Date.now() - 3000, message: '🖥️ Computer Agent connected on port 3002', type: 'agent' },
    { timestamp: Date.now() - 2000, message: '🔧 工具调用: computer_agent - navigate', type: 'tool' },
    { timestamp: Date.now() - 1000, message: '✅ 工具结果: 已成功导航到 https://google.com', type: 'tool' },
    { timestamp: Date.now(), message: '[FROM_COMPUTER_AGENT] Navigation completed successfully', type: 'info' }
  ]);

  const [chatHistory, setChatHistory] = useState([
    { role: 'user', content: '请帮我打开Google搜索Python教程' },
    { role: 'assistant', content: '好的，我来帮您打开Google并搜索Python教程。' },
    { 
      role: 'system', 
      content: '[FROM_COMPUTER_AGENT] 已成功导航到 https://google.com',
      source: 'computer_agent'
    },
    { role: 'assistant', content: '已经成功打开Google。现在我来帮您搜索Python教程。' },
    { 
      role: 'system', 
      content: '[FROM_COMPUTER_AGENT] 已成功点击搜索框并输入"Python教程"',
      source: 'computer_agent'
    }
  ]);

  const togglePhoneAgent = () => {
    setPhoneAgentStatus(prev => ({
      ...prev,
      connected: !prev.connected,
      status: !prev.connected ? 'connected' : 'disconnected',
      lastUpdate: Date.now()
    }));
    
    setLogs(prev => [...prev, {
      timestamp: Date.now(),
      message: `📱 Phone Agent ${!phoneAgentStatus.connected ? '已连接' : '已断开'}`,
      type: 'agent'
    }]);
  };

  const toggleComputerAgent = () => {
    setComputerAgentStatus(prev => ({
      ...prev,
      connected: !prev.connected,
      reconnectAttempts: !prev.connected ? 0 : prev.reconnectAttempts + 1
    }));
    
    setLogs(prev => [...prev, {
      timestamp: Date.now(),
      message: `🖥️ Computer Agent ${!computerAgentStatus.connected ? '已连接' : '已断开'}`,
      type: 'agent'
    }]);
  };

  const simulateToolCall = () => {
    const actions = ['navigate', 'fill_form', 'click_element', 'take_screenshot'];
    const action = actions[Math.floor(Math.random() * actions.length)];
    
    setLogs(prev => [...prev, {
      timestamp: Date.now(),
      message: `🔧 工具调用: computer_agent - ${action}`,
      type: 'tool'
    }]);

    setTimeout(() => {
      setLogs(prev => [...prev, {
        timestamp: Date.now(),
        message: `✅ 工具结果: ${action} 执行成功`,
        type: 'tool'
      }]);

      setChatHistory(prev => [...prev, {
        role: 'system',
        content: `[FROM_COMPUTER_AGENT] ${action} 操作已完成`,
        source: 'computer_agent'
      }]);
    }, 1000);
  };

  const AgentStatusCard = ({ title, icon, status, details = null }) => (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          {icon}
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center gap-2">
          <div className={`w-3 h-3 rounded-full ${
            status.connected ? 'bg-green-500' : 'bg-red-500'
          }`} />
          <span className={`text-sm font-medium ${
            status.connected ? 'text-green-700' : 'text-red-700'
          }`}>
            {status.connected ? '已连接' : '未连接'}
          </span>
        </div>
        
        <div className="text-sm text-gray-600">
          状态: <span className="font-medium">{status.status}</span>
        </div>
        
        {status.lastUpdate && (
          <div className="text-xs text-gray-500">
            最后更新: {new Date(status.lastUpdate).toLocaleTimeString()}
          </div>
        )}
        
        {details && (
          <div className="space-y-1 pt-2 border-t border-gray-200">
            {Object.entries(details).map(([key, value]) => (
              <div key={key} className="flex justify-between text-xs">
                <span className="text-gray-500">{key}:</span>
                <span className="font-medium">{String(value)}</span>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );

  const ComputerAgentStatusCard = ({ status }) => (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          <Monitor className="w-5 h-5" />
          Computer Agent
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center gap-2">
          <div className={`w-3 h-3 rounded-full ${
            status.connected ? 'bg-green-500' : 'bg-red-500'
          }`} />
          <span className={`text-sm font-medium ${
            status.connected ? 'text-green-700' : 'text-red-700'
          }`}>
            {status.connected ? '已连接' : '未连接'}
          </span>
        </div>
        
        <div className="grid grid-cols-2 gap-2 text-sm">
          <div>
            <span className="text-gray-500">端口:</span>
            <span className="ml-1 font-medium">{status.port}</span>
          </div>
          <div>
            <span className="text-gray-500">队列:</span>
            <span className="ml-1 font-medium">{status.queuedMessages}</span>
          </div>
          <div>
            <span className="text-gray-500">请求:</span>
            <span className="ml-1 font-medium">{status.pendingRequests}</span>
          </div>
          <div>
            <span className="text-gray-500">重连:</span>
            <span className="ml-1 font-medium">{status.reconnectAttempts}</span>
          </div>
        </div>
        
        {!status.connected && status.reconnectAttempts > 0 && (
          <div className="text-xs text-amber-600 bg-amber-50 p-2 rounded">
            正在尝试重新连接... ({status.reconnectAttempts} 次尝试)
          </div>
        )}
      </CardContent>
    </Card>
  );

  return (
    <div className="min-h-screen bg-gray-100 p-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6 bg-white rounded-lg p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold text-gray-800">双智能体系统测试页面</h1>
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <Phone className="w-4 h-4" />
                <span className="text-sm">Phone Agent</span>
                <div className={`w-2 h-2 rounded-full ${
                  phoneAgentStatus.connected ? 'bg-green-500' : 'bg-red-500'
                }`} />
              </div>
              <div className="flex items-center gap-2">
                <Monitor className="w-4 h-4" />
                <span className="text-sm">Computer Agent</span>
                <div className={`w-2 h-2 rounded-full ${
                  computerAgentStatus.connected ? 'bg-green-500' : 'bg-red-500'
                }`} />
              </div>
            </div>
          </div>
        </div>

        {/* Control Panel */}
        <div className="mb-6 bg-white rounded-lg p-4 shadow-sm">
          <h2 className="text-lg font-semibold mb-4">测试控制面板</h2>
          <div className="flex gap-4">
            <Button onClick={togglePhoneAgent} variant="outline">
              {phoneAgentStatus.connected ? <Pause className="w-4 h-4 mr-2" /> : <Play className="w-4 h-4 mr-2" />}
              {phoneAgentStatus.connected ? '断开' : '连接'} Phone Agent
            </Button>
            <Button onClick={toggleComputerAgent} variant="outline">
              {computerAgentStatus.connected ? <Pause className="w-4 h-4 mr-2" /> : <Play className="w-4 h-4 mr-2" />}
              {computerAgentStatus.connected ? '断开' : '连接'} Computer Agent
            </Button>
            <Button onClick={simulateToolCall} disabled={!computerAgentStatus.connected}>
              <Settings className="w-4 h-4 mr-2" />
              模拟工具调用
            </Button>
          </div>
        </div>

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Chat History */}
          <Card>
            <CardHeader>
              <CardTitle>聊天历史</CardTitle>
            </CardHeader>
            <CardContent className="h-96 overflow-y-auto">
              <div className="space-y-4">
                {chatHistory.map((message, index) => (
                  <div
                    key={index}
                    className={`flex p-3 rounded-lg ${
                      message.role === 'assistant' ? 'bg-gray-50' : 
                      message.role === 'system' && message.source === 'computer_agent' ? 'bg-purple-50' :
                      'bg-white border'
                    }`}
                  >
                    <div className="w-8 h-8 rounded-full flex-shrink-0 mr-3">
                      {message.role === 'assistant' ? (
                        <div className="w-full h-full bg-green-600 rounded-full flex items-center justify-center text-white text-sm">
                          AI
                        </div>
                      ) : message.role === 'system' && message.source === 'computer_agent' ? (
                        <div className="w-full h-full bg-purple-600 rounded-full flex items-center justify-center text-white">
                          <Monitor className="w-4 h-4" />
                        </div>
                      ) : (
                        <div className="w-full h-full bg-gray-600 rounded-full flex items-center justify-center text-white text-sm">
                          U
                        </div>
                      )}
                    </div>
                    <div className="flex-1">
                      <p className="text-sm">{message.content}</p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Agent Status */}
          <div className="space-y-6">
            <AgentStatusCard
              title="Phone Agent"
              icon={<Phone className="w-5 h-5" />}
              status={phoneAgentStatus}
              details={{
                '模式': 'WebSocket',
                '端口': '3001'
              }}
            />
            <ComputerAgentStatusCard status={computerAgentStatus} />
          </div>

          {/* Logs */}
          <Card>
            <CardHeader>
              <CardTitle>系统日志</CardTitle>
            </CardHeader>
            <CardContent className="h-96 overflow-y-auto bg-gray-900 p-3">
              <div className="font-mono text-sm">
                {logs.map((log, index) => {
                  const time = new Date(log.timestamp).toLocaleTimeString();
                  const typeColors = {
                    info: 'text-gray-300',
                    agent: 'text-purple-400',
                    tool: 'text-orange-400',
                    error: 'text-red-400'
                  };
                  
                  return (
                    <div key={index} className={`mb-1 ${typeColors[log.type] || 'text-gray-300'}`}>
                      <span className="text-gray-500">[{time}]</span> {log.message}
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Connection Overview */}
        <div className="mt-6 bg-white rounded-lg p-4 shadow-sm">
          <h2 className="text-lg font-semibold mb-4">连接概览</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
              <span>Phone ↔ Frontend</span>
              <div className={`w-3 h-3 rounded-full ${
                phoneAgentStatus.connected ? 'bg-green-500' : 'bg-red-500'
              }`} />
            </div>
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
              <span>Phone ↔ Computer</span>
              <div className={`w-3 h-3 rounded-full ${
                computerAgentStatus.connected ? 'bg-green-500' : 'bg-red-500'
              }`} />
            </div>
            <div className="flex items-center justify-center p-3 bg-gray-50 rounded">
              <span className="text-sm">
                {phoneAgentStatus.connected && computerAgentStatus.connected ? 
                  '🟢 系统运行正常' : 
                  phoneAgentStatus.connected || computerAgentStatus.connected ?
                  '🟡 部分组件在线' : 
                  '🔴 系统离线'
                }
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}