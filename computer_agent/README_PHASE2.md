# Phase 2 Browser Operations Guide

## 概述

Phase 2 为Computer Agent添加了强大的浏览器操作能力，实现了设计文档中规划的所有增强功能。这些功能大大提升了Agent处理复杂网页交互的能力。

## 核心增强功能

### 1. 增强表单填写 (`advanced_fill_form`)

**功能描述**: 支持多种表单字段类型的智能填写

**支持的字段类型**:
- `text` - 文本输入框
- `select` - 下拉选择框
- `radio` - 单选按钮
- `checkbox` - 复选框
- `file` - 文件上传

**使用示例**:
```python
form_data = {
    "name": {
        "type": "text",
        "value": "张三"
    },
    "gender": {
        "type": "radio", 
        "value": "male"
    },
    "interests": {
        "type": "checkbox",
        "value": ["sports", "music", "reading"]
    },
    "country": {
        "type": "select",
        "value": "China"
    },
    "avatar": {
        "type": "file",
        "value": "/path/to/image.jpg"
    }
}

result = await browser_controller.fill_form(form_data)
```

**WebSocket消息格式**:
```json
{
  "type": "action",
  "data": {
    "action": "advanced_fill_form",
    "form_data": {
      "name": {"type": "text", "value": "张三"},
      "gender": {"type": "radio", "value": "male"}
    }
  }
}
```

### 2. 智能点击 (`smart_click`)

**功能描述**: 支持多种点击类型和智能元素查找

**支持的点击类型**:
- `single` - 单击（默认）
- `double` - 双击
- `right` - 右键点击
- `hover` - 悬停

**特性**:
- 自动滚动到元素位置
- 智能等待元素可点击
- 多种查找策略

**使用示例**:
```python
# 单击
result = await browser_controller.smart_click("submit button")

# 双击
result = await browser_controller.smart_click("file item", "double")

# 右键点击
result = await browser_controller.smart_click("context menu", "right")

# 悬停
result = await browser_controller.smart_click("dropdown menu", "hover")
```

### 3. 页面状态检测 (`check_page_status`)

**功能描述**: 全面检测页面加载和错误状态

**检测项目**:
- 页面加载状态
- 网络请求完成情况  
- 错误页面识别
- 页面标题和URL
- 内容完整性

**返回信息**:
```python
{
    "is_loaded": True,
    "status": "loaded",  # "loading", "loaded", "error_page"
    "url": "https://example.com",
    "title": "Example Page",
    "is_error_page": False,
    "timestamp": 1642521600.0
}
```

### 4. 页面内容提取 (`extract_page_content`)

**功能描述**: 提取多种类型的页面内容

**支持的内容类型**:
- `all` - 所有内容（默认）
- `basic` - 基本信息（URL、标题）
- `text` - 页面文本内容
- `html` - HTML源码
- `forms` - 表单信息
- `links` - 链接信息

**使用示例**:
```python
# 提取所有内容
all_content = await browser_controller.extract_page_content("all")

# 只提取表单信息
forms = await browser_controller.extract_page_content("forms")

# 只提取链接
links = await browser_controller.extract_page_content("links")
```

**表单信息格式**:
```json
{
  "forms": [
    {
      "index": 0,
      "action": "/submit",
      "method": "POST",
      "inputs": [
        {
          "type": "text",
          "name": "username",
          "id": "user-input",
          "placeholder": "Enter username",
          "required": true
        }
      ]
    }
  ]
}
```

### 5. 智能等待 (`wait_for_element`)

**功能描述**: 等待特定元素出现或状态变化

**特性**:
- 可配置超时时间
- 智能元素查找
- 状态变化监控

**使用示例**:
```python
# 等待元素出现（默认10秒）
result = await browser_controller.wait_for_element("submit button")

# 自定义超时时间
result = await browser_controller.wait_for_element("loading spinner", timeout=30000)
```

### 6. 页面滚动 (`scroll_page`)

**功能描述**: 智能页面滚动功能

**滚动方向**:
- `up` - 向上滚动
- `down` - 向下滚动
- `left` - 向左滚动  
- `right` - 向右滚动

**滚动量**:
- `page` - 一页（默认）
- `element` - 直到新内容可见
- `pixels` - 指定像素数

**使用示例**:
```python
# 向下滚动一页
result = await browser_controller.scroll_page("down", "page")

# 向上滚动到新内容
result = await browser_controller.scroll_page("up", "element")
```

### 7. 对话框处理 (`handle_alert_dialog`)

**功能描述**: 处理JavaScript对话框

**支持的对话框类型**:
- `alert` - 警告框
- `confirm` - 确认框
- `prompt` - 提示框

**操作类型**:
- `accept` - 接受/确定
- `dismiss` - 取消/关闭

**使用示例**:
```python
# 接受警告框
result = await browser_controller.handle_alert_dialog("accept")

# 取消确认框
result = await browser_controller.handle_alert_dialog("dismiss")

# 在提示框中输入文本并确定
result = await browser_controller.handle_alert_dialog("accept", "用户输入的文本")
```

### 8. 表单验证 (`verify_form`)

**功能描述**: 验证表单填写完成度和正确性

**验证项目**:
- 必填字段是否已填写
- 字段值是否正确
- 表单状态检查

**使用示例**:
```python
form_data = {
    "name": "张三",
    "email": "zhang@test.com",
    "phone": "13812345678"
}

verification = await browser_controller.verify_form_completion(form_data)
```

## Phone Agent集成

### 工具函数定义

Phone Agent中需要添加的工具函数：

```javascript
const phase2Tools = [
  {
    type: "function",
    function: {
      name: "advanced_fill_form",
      description: "使用增强功能填写表单，支持多种字段类型",
      parameters: {
        type: "object",
        properties: {
          form_data: {
            type: "object",
            description: "表单数据，支持字段类型定义"
          },
          target_url: {
            type: "string",
            description: "目标页面URL（可选）"
          }
        }
      }
    }
  },
  {
    type: "function", 
    function: {
      name: "smart_click",
      description: "智能点击元素，支持多种点击类型",
      parameters: {
        type: "object",
        properties: {
          element_description: {
            type: "string",
            description: "元素描述"
          },
          click_type: {
            type: "string",
            enum: ["single", "double", "right", "hover"],
            description: "点击类型"
          }
        }
      }
    }
  },
  {
    type: "function",
    function: {
      name: "check_page_status", 
      description: "检查当前页面状态",
      parameters: {
        type: "object",
        properties: {}
      }
    }
  },
  {
    type: "function",
    function: {
      name: "extract_page_content",
      description: "提取页面内容",
      parameters: {
        type: "object", 
        properties: {
          content_type: {
            type: "string",
            enum: ["all", "basic", "text", "html", "forms", "links"],
            description: "要提取的内容类型"
          }
        }
      }
    }
  },
  {
    type: "function",
    function: {
      name: "wait_for_element",
      description: "等待指定元素出现",
      parameters: {
        type: "object",
        properties: {
          element_description: {
            type: "string", 
            description: "元素描述"
          },
          timeout: {
            type: "number",
            description: "超时时间（毫秒）"
          }
        }
      }
    }
  }
];
```

### 使用场景示例

**场景1: 复杂表单填写**
```
用户: "请帮我注册一个新账户"
Phone Agent: 调用 advanced_fill_form 填写注册表单
Computer Agent: 识别并填写用户名、密码、邮箱、性别选择、兴趣复选框等
Phone Agent: "注册表单已填写完成，请确认信息是否正确"
```

**场景2: 页面状态监控**
```
用户: "页面是否加载完成了？"
Phone Agent: 调用 check_page_status 检查页面状态
Computer Agent: 返回页面加载状态、是否有错误等信息
Phone Agent: "页面已完全加载，没有检测到错误"
```

**场景3: 内容提取分析** 
```
用户: "这个页面有什么表单可以填写？"
Phone Agent: 调用 extract_page_content("forms") 提取表单信息
Computer Agent: 分析页面表单结构并返回详细信息
Phone Agent: "找到2个表单：登录表单和联系我们表单，包含用户名、密码等字段"
```

## 测试和验证

### 运行测试

```bash
# 运行完整的Phase 2功能测试
python test_phase2_features.py

# 运行演示脚本
python demo_phase2.py

# 交互式测试特定功能
python -c "
import asyncio
from browser_controller import BrowserController

async def test():
    browser = BrowserController()
    await browser.start_browser()
    result = await browser.check_page_status()
    print(result)
    await browser.stop_browser()

asyncio.run(test())
"
```

### 性能监控

Phase 2功能增加了详细的日志记录和性能监控：

```python
# 启用详细日志
import logging
logging.getLogger('browser_controller').setLevel(logging.DEBUG)

# 监控操作时间
result = await browser_controller.fill_form(form_data)
print(f"Form filling took: {result.get('execution_time', 'N/A')} ms")
```

## 最佳实践

### 1. 表单填写最佳实践

```python
# 推荐：使用类型定义
form_data = {
    "email": {"type": "text", "value": "user@example.com"},
    "gender": {"type": "radio", "value": "female"}, 
    "skills": {"type": "checkbox", "value": ["Python", "JavaScript"]}
}

# 不推荐：纯字符串（虽然仍然支持）
form_data = {
    "email": "user@example.com",
    "gender": "female"
}
```

### 2. 错误处理

```python
try:
    result = await browser_controller.smart_click("submit button")
    if not result["success"]:
        # 尝试替代方案
        fallback = await browser_controller.smart_click("提交", "single")
except Exception as e:
    logger.error(f"Click operation failed: {e}")
```

### 3. 状态检查

```python
# 在执行关键操作前检查页面状态
status = await browser_controller.check_page_status()
if status["is_loaded"] and not status["is_error_page"]:
    # 页面正常，执行操作
    result = await browser_controller.fill_form(form_data)
```

## 故障排除

### 常见问题

1. **表单字段无法识别**
   - 使用 `extract_page_content("forms")` 分析表单结构
   - 检查字段名称和类型是否正确
   - 尝试使用更具体的元素描述

2. **元素点击失败**
   - 使用 `wait_for_element` 确保元素已加载
   - 检查元素是否被其他元素遮挡
   - 尝试滚动到元素位置

3. **页面加载检测不准确**
   - 调整网络空闲等待时间
   - 使用 `wait_for_element` 等待特定内容

### 调试技巧

```python
# 启用详细日志
logging.getLogger('browser_controller').setLevel(logging.DEBUG)

# 在操作前后截图对比
await browser_controller.take_screenshot()  # 操作前
await browser_controller.fill_form(form_data)
await browser_controller.take_screenshot()  # 操作后

# 提取页面内容进行分析
content = await browser_controller.extract_page_content("all")
print(json.dumps(content, indent=2, ensure_ascii=False))
```

## 总结

Phase 2功能大大增强了Computer Agent的浏览器操作能力，使其能够处理复杂的网页交互场景。这些功能为实现"一心二用"的智能助手系统提供了强大的技术基础。

通过合理使用这些增强功能，Phone Agent可以更好地协调Computer Agent完成各种复杂的网页操作任务，为用户提供更加智能和高效的服务体验。