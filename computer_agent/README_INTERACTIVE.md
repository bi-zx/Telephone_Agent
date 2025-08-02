# Computer Agent - Interactive Mode

## 新功能概述

新增了**Interactive（交互式）任务模式**，支持用户连续输入多个任务，浏览器会话保持活跃状态（keep_alive=True），实现高效的多任务执行。

## 功能特性

### 🔄 持续会话
- 浏览器会话在多个任务间保持活跃
- 避免重复启动浏览器的开销
- 上下文信息在任务间保持连续性

### 🎯 连续任务执行
- 支持连续输入多个相关任务
- 任务间状态保持，更符合实际使用场景
- 支持复杂的多步骤工作流

### 💡 智能任务管理
- 自动检测任务执行成功/失败状态
- 提供任务统计和总结
- 支持中途退出和恢复

## 使用方法

### 1. 启动Interactive Mode

```bash
# 方法1: 直接启动interactive模式
python main.py
🤖 Computer Agent > interactive

# 方法2: 带初始任务启动
🤖 Computer Agent > interactive "Navigate to https://google.com"

# 方法3: 使用别名
🤖 Computer Agent > continuous
```

### 2. 连续任务输入

```bash
🚀 Starting Interactive Task Mode
============================================================
🔄 Browser will stay alive for multiple tasks
💡 Type tasks continuously, or 'back' to return to main menu
============================================================

🤖 Task #1 (or 'back' to exit) > Navigate to https://github.com
🎯 Executing task #1: Navigate to https://github.com
⏳ This may take a while...
✅ Task #1 completed!

🤖 Task #2 (or 'back' to exit) > Search for "browser-use"
🎯 Executing task #2: Search for "browser-use"
⏳ This may take a while...
✅ Task #2 completed!

🤖 Task #3 (or 'back' to exit) > Click on the first search result
🎯 Executing task #3: Click on the first search result
⏳ This may take a while...
✅ Task #3 completed!

🤖 Task #4 (or 'back' to exit) > back
🔙 Returning to main menu...
```

### 3. 退出Interactive Mode

可以使用以下任一命令退出：
- `back` - 返回主菜单
- `exit` - 退出Interactive模式
- `quit` - 退出Interactive模式
- `stop` - 停止Interactive模式
- `Ctrl+C` - 强制中断

## 命令参考

### 新增命令

| 命令 | 描述 | 示例 |
|------|------|------|
| `interactive` | 启动交互式任务模式 | `interactive` |
| `interactive <task>` | 带初始任务启动 | `interactive "Visit Google"` |
| `continuous` | `interactive`的别名 | `continuous` |

### 在Interactive模式中

| 命令 | 描述 |
|------|------|
| `<任务描述>` | 执行任务 |
| `back` | 返回主菜单 |
| `exit/quit/stop` | 退出模式 |

## 技术实现

### Browser Keep-Alive

```python
# 启动持久浏览器会话
await self.agent.browser_controller.start_browser(keep_alive=True)

# 使用playwright的持久连接
async with async_playwright() as p:
    browser = await p.chromium.launch(headless=False)
    context = await browser.new_context(
        viewport={'width': 1280, 'height': 720},
        ignore_https_errors=True,
    )
    
    # 会话保持活跃，支持多个任务
    browser_session = BrowserSession(browser_context=context)
```

### 连续任务管理

```python
# 创建可重用的Agent
agent = BrowserAgent(
    task=first_task,
    llm=llm,
    browser_session=browser_session,
    use_vision=True,
)

# 为后续任务添加新任务
agent.add_new_task(next_task)
result = await agent.run()
```

## 使用场景

### 1. 连续的研究工作流

```
Task #1: Navigate to https://docs.python.org
Task #2: Search for "asyncio"
Task #3: Click on asyncio documentation
Task #4: Scroll down to find examples
Task #5: Take a screenshot of the examples section
```

### 2. 电商购物流程

```
Task #1: Navigate to https://amazon.com
Task #2: Search for "laptop"
Task #3: Filter by price range $500-$1000
Task #4: Click on the first laptop
Task #5: Read the specifications
Task #6: Add to cart
```

### 3. 社交媒体管理

```
Task #1: Navigate to Twitter
Task #2: Log in with credentials
Task #3: Search for trending topics
Task #4: Like the first post
Task #5: Retweet the second post
Task #6: Compose a new tweet
```

## 配置选项

### Environment Variables

```bash
# Browser配置
BROWSER_HEADLESS=false          # 显示浏览器窗口
BROWSER_VIEWPORT_WIDTH=1280     # 浏览器宽度
BROWSER_VIEWPORT_HEIGHT=720     # 浏览器高度

# OpenAI配置
OPENAI_API_KEY=your_api_key     # 必需
OPENAI_MODEL=gpt-4.1           # 推荐模型
```

## 注意事项

### ⚠️ 重要提示

1. **API消耗**: Interactive模式会持续调用LLM API，注意API使用量
2. **浏览器资源**: 长时间运行可能消耗较多系统资源
3. **任务复杂度**: 建议将复杂任务分解为简单的子任务
4. **错误处理**: 如果任务失败，可以继续下一个任务或重试

### 💡 最佳实践

1. **任务描述要清晰**: 使用具体、明确的任务描述
2. **合理分解任务**: 将复杂工作流分解为多个简单步骤
3. **及时保存结果**: 重要信息及时截图或提取
4. **定期重启**: 长时间使用后建议重启浏览器

## 故障排除

### 常见问题

**Q: 浏览器启动失败**
```
A: 检查配置文件中的OPENAI_API_KEY是否正确设置
```

**Q: 任务执行缓慢**
```
A: 这是正常现象，AI需要时间分析页面内容并执行操作
```

**Q: 任务失败但想继续**
```
A: Interactive模式支持继续执行下一个任务，失败的任务不会中断整个流程
```

**Q: 浏览器占用资源过高**
```
A: 使用 restart 命令重新启动浏览器会话
```

## 版本历史

- **v1.1.0**: 新增Interactive模式，支持持续任务执行
- **v1.0.0**: 基础CLI模式，单次任务执行

## 参考

- 基于 [browser-use](https://github.com/browser-use/browser-use) 框架
- 参考了 `multiple_tasks.py` 的实现模式
- 使用 Playwright + Chromium 作为浏览器自动化引擎