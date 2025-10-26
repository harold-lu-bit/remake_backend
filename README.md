# Flask 后端项目

这是一个简化的Flask后端项目框架。

## 项目结构

```
backend/
├── app.py              # Flask应用主文件
├── config.py           # 配置文件
├── requirements.txt    # 依赖包列表
├── run.py             # 启动脚本
├── env.example        # 环境变量示例
├── README.md          # 项目说明
└── app/               # 应用包
    ├── __init__.py    # 包初始化文件
    └── routes.py      # 路由定义
```

## 安装和运行

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 运行应用：
```bash
python app.py
# 或者
python run.py
```

应用将在 http://localhost:4689 启动

## API接口

### 基础接口
- `GET /` - 主页

### API接口
- `GET /api/profile` - 获取用户画像
- `PUT /api/profile` - 更新用户画像（使用LLM处理并保存到文件）
- `GET /api/todo/priority` - 获取代办优先级列表
- `PUT /api/todo/priority` - 更新代办优先级
- `GET /api/test` - 测试接口
- `POST /api/ai/process` - AI代办总结接口（处理消息并生成代办列表）

## 功能特性

- 简化的Flask应用结构
- CORS支持
- JSON API响应
- 错误处理
- AI模型集成（支持OpenAI）
- 模拟响应（无AI配置时）
- 环境配置管理

## AI处理功能

### AI代办总结功能

#### 处理消息并生成代办列表
```javascript
const response = await fetch('http://localhost:4689/api/ai/process', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        source: '微信',
        content: '明天下午2点开会讨论项目进度，请准备相关材料'
    })
});

const result = await response.json();
console.log(result.todos); // 生成的代办列表
```

**返回的代办列表格式：**
```json
[
    {
        "source": "微信",
        "content": "准备明天下午2点项目进度会议材料",
        "priority": 0
    }
]
```

**优先级说明：**
- `priority: 0` - 最高优先级（紧急重要任务）
- `priority: 1` - 中等优先级（重要但不紧急）
- `priority: 2` - 最低优先级（一般任务）

**支持的消息来源：**
- QQ、微信等聊天应用
- 邮件
- 钉钉、飞书等办公软件
- 网站新闻等

### 用户画像管理

#### 获取用户画像
```javascript
const response = await fetch('http://localhost:4689/api/profile');
const profile = await response.json();
console.log(profile.profile); // 用户画像的自然语言描述
```

#### 更新用户画像（使用LLM处理并保存到文件）
```javascript
const response = await fetch('http://localhost:4689/api/profile', {
    method: 'PUT',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        interests: ['技术', '编程', '人工智能'],
        preferences: {
            language: '中文',
            theme: '深色',
            notifications: true
        },
        behavior_tags: ['活跃用户', '技术爱好者'],
        demographics: {
            age_range: '25-35',
            location: '北京',
            occupation: '软件工程师'
        }
    })
});

const result = await response.json();
console.log(result.profile); // LLM处理后的用户画像数据
```

**功能特点：**
- 所有前端共享一个用户画像
- LLM处理后的用户画像自动保存到 `用户画像.txt` 文件
- 文件内容为自然语言描述，便于阅读和理解
- 支持获取和更新用户画像
- 基于消息记录和交互记录进行智能分析
- 支持代办优先级调整等交互行为分析

**相关文件：**
- `用户画像.txt` - 存储用户画像的自然语言描述
- `消息记录.txt` - 存储用户的消息记录（QQ、微信、邮件等）
- `交互记录.txt` - 存储用户的交互记录（代办优先级调整等）

**内存数据：**
- `todo_priorities` - 代办优先级列表（存储在内存中）

### 代办优先级管理

#### 获取代办优先级列表
```javascript
const response = await fetch('http://localhost:4689/api/todo/priority');
const data = await response.json();
console.log(data.priority_list); // 代办优先级列表
```

#### 更新代办优先级
```javascript
const response = await fetch('http://localhost:4689/api/todo/priority', {
    method: 'PUT',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        todo_id: 'todo_001',
        new_priority: 1,
        old_priority: 0
    })
});

const result = await response.json();
console.log(result.message); // 更新结果
```

**代办优先级说明：**
- `priority_0`: 优先级0（按照导入时间顺序排序）
- `priority_1`: 优先级1
- `priority_2`: 优先级2（按照时间顺序排序）

**功能特点：**
- 自动记录交互操作到 `交互记录.txt`
- 支持代办在不同优先级间移动
- 按时间顺序维护代办列表

**返回的用户画像数据包含：**
- `profile_description`: 自然语言描述的用户画像
- `processed_interests`: LLM处理后的兴趣标签
- `processed_preferences`: LLM处理后的偏好设置
- `behavior_analysis`: 行为分析结果
- `recommendations`: 个性化推荐列表
- `profile_summary`: 用户画像总结
- `confidence_score`: 置信度评分

### 配置AI服务
当前已配置使用阿里云百炼API服务：
- API Key: `sk-d72a0370b6ba43899285027c1e5b97ef`
- 模型: `qwen-plus`
- 基础URL: `https://dashscope.aliyuncs.com/compatible-mode/v1`

如需修改API配置，请编辑 `app.py` 文件中的 `client` 初始化部分。

## 开发说明

这是一个基础的Flask框架，可以根据具体需求添加更多功能：
- 数据库集成
- 用户认证
- 数据验证
- 日志记录
- 测试用例
