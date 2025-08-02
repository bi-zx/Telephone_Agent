/**
 * Integration test for Phone Agent and Computer Agent communication
 */

const WebSocket = require('ws');
const ComputerAgentConnection = require('./utils/computerAgentConnection');

// Mock Computer Agent for testing
class MockComputerAgent {
  constructor(port = 3002) {
    this.port = port;
    this.ws = null;
    this.isConnected = false;
  }

  async connect() {
    try {
      console.log('🤖 Mock Computer Agent: Connecting to Phone Agent...');
      this.ws = new WebSocket(`ws://localhost:${this.port}/computer-agent`);

      this.ws.on('open', () => {
        this.isConnected = true;
        console.log('✅ Mock Computer Agent: Connected to Phone Agent');
        
        // Send initial status
        this.sendMessage('status', {
          status: 'connected',
          message: 'Mock Computer Agent connected successfully'
        });
      });

      this.ws.on('message', (data) => {
        this.handleMessage(data);
      });

      this.ws.on('close', () => {
        this.isConnected = false;
        console.log('❌ Mock Computer Agent: Disconnected from Phone Agent');
      });

      this.ws.on('error', (error) => {
        console.error('❌ Mock Computer Agent WebSocket error:', error);
      });

      // Wait for connection
      await new Promise((resolve, reject) => {
        const timeout = setTimeout(() => {
          reject(new Error('Connection timeout'));
        }, 5000);

        this.ws.on('open', () => {
          clearTimeout(timeout);
          resolve();
        });

        this.ws.on('error', (error) => {
          clearTimeout(timeout);
          reject(error);
        });
      });

    } catch (error) {
      console.error('❌ Mock Computer Agent: Connection failed:', error);
      throw error;
    }
  }

  handleMessage(rawMessage) {
    try {
      const message = JSON.parse(rawMessage.toString());
      console.log(`📨 Mock Computer Agent: Received ${message.type} message`);

      if (message.type === 'action') {
        this.handleAction(message);
      }
    } catch (error) {
      console.error('❌ Mock Computer Agent: Error parsing message:', error);
    }
  }

  handleAction(message) {
    const { action, ...data } = message.data;
    console.log(`🎯 Mock Computer Agent: Executing action: ${action}`);

    // Simulate processing delay
    setTimeout(() => {
      let result;

      switch (action) {
        case 'navigate':
          result = {
            success: true,
            message: `已成功导航到 ${data.url}`,
            url: data.url
          };
          break;

        case 'fill_form':
          result = {
            success: true,
            message: `已成功填写表单字段: ${Object.keys(data.form_data).join(', ')}`,
            filled_fields: Object.keys(data.form_data)
          };
          break;

        case 'click_element':
          result = {
            success: true,
            message: `已成功点击: ${data.element_description}`,
            element: data.element_description
          };
          break;

        case 'take_screenshot':
          result = {
            success: true,
            message: '已成功截图: screenshot_test.png',
            filename: 'screenshot_test.png'
          };
          break;

        case 'general_task':
          result = {
            success: true,
            message: `已完成任务: ${data.task}`,
            task: data.task,
            result: 'Task completed successfully'
          };
          break;

        default:
          result = {
            success: false,
            error: `Unknown action: ${action}`
          };
      }

      // Send response back
      this.sendResponse(message.id, result);

    }, 1000 + Math.random() * 2000); // 1-3 second delay
  }

  sendMessage(type, data) {
    if (!this.isConnected || !this.ws) {
      console.error('❌ Mock Computer Agent: Not connected');
      return;
    }

    const message = {
      id: this.generateId(),
      timestamp: Date.now(),
      from_agent: 'computer_agent',
      to_agent: 'phone_agent',
      type: type,
      data: data
    };

    this.ws.send(JSON.stringify(message));
  }

  sendResponse(requestId, result) {
    this.sendMessage('response', {
      request_id: requestId,
      ...result
    });
  }

  generateId() {
    return Math.random().toString(36).substring(2, 15);
  }

  disconnect() {
    if (this.ws) {
      this.ws.close();
    }
  }
}

// Test functions
async function testConnection() {
  console.log('🧪 Test 1: Computer Agent Connection');
  console.log('='.repeat(50));

  const computerAgent = new ComputerAgentConnection(3002);
  
  // Wait a moment for server to start
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  const status = computerAgent.getStatus();
  console.log('📊 Computer Agent Connection Status:', status);
  
  return computerAgent;
}

async function testMockComputerAgent(computerAgentConnection) {
  console.log('\n🧪 Test 2: Mock Computer Agent Connection');
  console.log('='.repeat(50));

  const mockAgent = new MockComputerAgent(3002);
  
  try {
    await mockAgent.connect();
    console.log('✅ Mock Computer Agent connected successfully');
    
    // Wait a moment for connection to stabilize
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    const status = computerAgentConnection.getStatus();
    console.log('📊 Updated Connection Status:', status);
    
    return mockAgent;
  } catch (error) {
    console.error('❌ Mock Computer Agent connection failed:', error);
    throw error;
  }
}

async function testActions(computerAgentConnection) {
  console.log('\n🧪 Test 3: Computer Agent Actions');
  console.log('=' * 50);

  const actions = [
    {
      name: 'Navigate',
      action: () => computerAgentConnection.navigate('https://google.com')
    },
    {
      name: 'Fill Form',
      action: () => computerAgentConnection.fillForm({
        name: 'Test User',
        email: 'test@example.com'
      })
    },
    {
      name: 'Click Element',
      action: () => computerAgentConnection.clickElement('search button')
    },
    {
      name: 'Take Screenshot',
      action: () => computerAgentConnection.takeScreenshot()
    },
    {
      name: 'General Task',
      action: () => computerAgentConnection.executeTask('Search for browser automation tutorials')
    }
  ];

  for (const { name, action } of actions) {
    try {
      console.log(`\n🎯 Testing ${name}...`);
      const result = await action();
      
      if (result.success) {
        console.log(`✅ ${name} successful: ${result.message}`);
      } else {
        console.log(`❌ ${name} failed: ${result.error}`);
      }
    } catch (error) {
      console.log(`❌ ${name} error: ${error.message}`);
    }
    
    // Wait between actions
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
}

async function runTests() {
  console.log('🚀 Starting Phone Agent - Computer Agent Integration Tests');
  console.log('='.repeat(70));

  let computerAgentConnection = null;
  let mockAgent = null;

  try {
    // Test 1: Connection setup
    computerAgentConnection = await testConnection();

    // Test 2: Mock Computer Agent connection
    mockAgent = await testMockComputerAgent(computerAgentConnection);

    // Test 3: Actions
    await testActions(computerAgentConnection);

    console.log('\n🎉 All tests completed successfully!');

  } catch (error) {
    console.error('\n❌ Tests failed:', error);
  } finally {
    // Cleanup
    if (mockAgent) {
      mockAgent.disconnect();
    }
    if (computerAgentConnection) {
      computerAgentConnection.close();
    }
  }
}

// Interactive test mode
async function interactiveTest() {
  console.log('🎮 Interactive Test Mode');
  console.log('This will start the Computer Agent connection and a mock agent.');
  console.log('You can then test the Phone Agent server by connecting to it.');
  console.log('='.repeat(70));

  const computerAgentConnection = new ComputerAgentConnection(3002);
  const mockAgent = new MockComputerAgent(3002);

  try {
    await mockAgent.connect();
    console.log('✅ Mock Computer Agent connected');
    console.log('📡 Computer Agent WebSocket server is now listening on port 3002');
    console.log('🌐 You can now start the Phone Agent server and test the integration');
    console.log('\nPress Ctrl+C to stop...');

    // Keep running
    process.on('SIGINT', () => {
      console.log('\n👋 Shutting down...');
      mockAgent.disconnect();
      computerAgentConnection.close();
      process.exit(0);
    });

    // Keep the process alive
    await new Promise(() => {});

  } catch (error) {
    console.error('❌ Interactive test failed:', error);
    process.exit(1);
  }
}

// Command line interface
if (require.main === module) {
  const args = process.argv.slice(2);
  
  if (args.includes('--interactive') || args.includes('-i')) {
    interactiveTest();
  } else {
    runTests();
  }
}

module.exports = {
  MockComputerAgent,
  testConnection,
  testMockComputerAgent,
  testActions,
  runTests
};