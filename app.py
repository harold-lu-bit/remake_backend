from flask import Flask, jsonify, request
from flask_cors import CORS # type: ignore
from datetime import datetime
import os
import json
from openai import OpenAI
from typing import Dict, List

# 创建Flask应用
app = Flask(__name__)

# 基础配置
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['DEBUG'] = os.environ.get('FLASK_ENV') == 'development'
# Flask 2.2+ 使用 JSON_AS_ASCII 配置
app.json.ensure_ascii = False  # 确保中文字符正确显示

# 初始化CORS
CORS(app)

# 代办优先级全局变量
todo_priorities: Dict[str, List] = {
    'priority_0': [],  # 优先级0（按照导入时间顺序排序）
    'priority_1': [],  # 优先级1
    'priority_2': []   # 优先级2（按照时间顺序排序）
}

# 初始化OpenAI客户端
client = OpenAI(
    # 若没有配置环境变量，请用百炼API Key将下行替换为：api_key="sk-xxx",
    api_key="sk-d72a0370b6ba43899285027c1e5b97ef",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# ============================================================================
# 路由定义区域
# ============================================================================

@app.route('/')
def index():
    """主页"""
    return jsonify({
        'message': '欢迎使用Flask API',
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/test', methods=['GET'])
def test():
    """测试接口"""
    return jsonify({
        'message': 'API测试成功',
        'method': request.method,
        'timestamp': datetime.now().isoformat()
    })

# ============================================================================
# 用户画像相关路由
# ============================================================================

@app.route('/api/profile', methods=['PUT'])
def update_user_profile():
    """更新用户画像（使用LLM处理并保存到文件）"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请求数据不能为空'}), 400
        
        # 记录接收到的数据
        print("接收到用户画像更新请求")
        print(f"消息数量: {len(data.get('messages', []))}")
        
        # 调用LLM处理用户画像数据
        print("正在调用AI生成用户画像...")
        ai_response = call_ai_model_for_profile(data)
        
        # 保存用户画像到文件
        save_profile_to_file(ai_response)
        
        print("用户画像更新完成")
        
        # 返回处理结果
        return jsonify({
            'success': True,
            'message': '用户画像更新成功',
            'profile': ai_response,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        print(f"更新用户画像时出错: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'更新用户画像时出错: {str(e)}'
        }), 500

@app.route('/api/profile', methods=['GET'])
def get_user_profile():
    """获取用户画像"""
    try:
        # 从文件读取用户画像
        profile_content = read_profile_from_file()
        
        if profile_content:
            return jsonify({
                'success': True,
                'profile': profile_content,
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'success': True,
                'profile': '暂无用户画像数据',
                'message': '用户画像文件为空或不存在'
            })
            
    except Exception as e:
        print(f"获取用户画像时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'获取用户画像时出错: {str(e)}'
        }), 500

# ============================================================================
# 代办优先级相关路由
# ============================================================================

@app.route('/api/todo/priority', methods=['GET'])
def get_todo_priority():
    """获取代办优先级列表"""
    try:
        global todo_priorities
        return jsonify({
            'success': True,
            'priority_list': todo_priorities,
            'timestamp': datetime.now().isoformat()
        })
            
    except Exception as e:
        print(f"获取代办优先级时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'获取代办优先级时出错: {str(e)}'
        }), 500

@app.route('/api/todo/priority', methods=['PUT'])
def update_todo_priority():
    """更新代办优先级"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请求数据不能为空'}), 400
        
        # 验证必要字段
        if 'todo_id' not in data or 'new_priority' not in data:
            return jsonify({'error': '缺少必要字段：todo_id 和 new_priority'}), 400
        
        todo_id = data['todo_id']
        new_priority = data['new_priority']
        old_priority = data.get('old_priority', '未知')
        
        # 验证优先级值
        if new_priority not in [0, 1, 2]:
            return jsonify({'error': '优先级必须是 0、1 或 2'}), 400
        
        # 更新代办优先级
        success = update_todo_priority_in_memory(todo_id, new_priority, old_priority)
        
        if success:
            # 记录交互操作
            record_interaction(f"代办 {todo_id} 优先级从 {old_priority} 调整为 {new_priority}")
            
            return jsonify({
                'success': True,
                'message': '代办优先级更新成功',
                'todo_id': todo_id,
                'old_priority': old_priority,
                'new_priority': new_priority,
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'error': '更新代办优先级失败'
            }), 500
            
    except Exception as e:
        print(f"更新代办优先级时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'更新代办优先级时出错: {str(e)}'
        }), 500

# ============================================================================
# AI处理相关路由
# ============================================================================

@app.route('/api/ai/process', methods=['POST'])
def process_with_ai():
    """处理前端请求并调用大模型生成代办总结"""
    try:
        global todo_priorities
        
        # 获取前端发送的数据
        data = request.get_json()
        
        if not data:
            return jsonify({'error': '请求数据不能为空'}), 400
        
        # 验证必要字段
        if 'source' not in data or 'content' not in data:
            return jsonify({'error': '缺少必要字段：source 和 content'}), 400
        
        # 记录接收到的数据
        print(f"接收到前端数据: {data}")
        
        # 保存消息记录到文件
        save_message_to_file(data)
        
        # 调用大模型处理数据,生成代办总结
        ai_response = call_ai_model(data)
        print(ai_response)
        
        # 将生成的 todos 存储到优先级变量中
        for todo in ai_response:
            priority = todo.get('priority', 2)  # 默认优先级为2
            priority_key = f'priority_{priority}'
            
            # 为每个 todo 生成唯一 ID
            todo_with_id = {
                'id': f"{datetime.now().timestamp()}_{len(todo_priorities[priority_key])}",
                'source': todo.get('source', data.get('source')),
                'content': todo.get('content', ''),
                'priority': priority,
                'timestamp': datetime.now().isoformat()
            }
            
            todo_priorities[priority_key].append(todo_with_id)
        
        # 返回处理结果
        return jsonify({
            'success': True,
            'todos': ai_response,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"处理请求时出错: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'处理请求时出错: {str(e)}'
        }), 500

# ============================================================================
# AI模型调用相关函数
# ============================================================================

def call_ai_model(input_data):
    """调用大模型处理数据"""
    try:
        # 构建代办总结提示词
        prompt = build_todo_prompt(input_data)
        
        # 使用新的API调用方式
        print("*" * 50)
        print("构建的提示词：")
        print(prompt)
        print("*" * 50)
        
        result = safe_chat_completion(prompt)
        
        print("AI返回的原始结果：")
        print(result)
        print("*" * 50)
        
        # 解析JSON结果
        import json
        parsed_result = json.loads(result)
        
        print("解析后的JSON：")
        print(parsed_result)
        print("*" * 50)
        
        return parsed_result
            
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {str(e)}")
        print(f"错误的JSON字符串: {result}")
        # 返回模拟响应
        return generate_mock_todo_response(input_data)
    except Exception as e:
        print(f"调用AI模型时出错: {str(e)}")
        import traceback
        traceback.print_exc()
        return generate_mock_todo_response(input_data)

def call_ai_model_for_todo(input_data):
    """调用大模型处理代办数据"""
    try:
        # 构建代办总结提示词
        prompt = build_todo_prompt(input_data)
        
        # 使用LLM处理
        result = safe_chat_completion(prompt)
        
        # 解析JSON结果
        import json
        return json.loads(result)
            
    except Exception as e:
        print(f"调用AI模型处理代办时出错: {str(e)}")
        return generate_mock_todo_response(input_data)

def call_ai_model_for_profile(profile_data):
    """调用大模型处理用户画像数据"""
    try:
        # 先读取现有的用户画像
        existing_profile = read_profile_from_file()
        
        # 构建用户画像专用的提示词，包含现有画像信息
        prompt = build_profile_prompt(profile_data, existing_profile)
        
        # 使用LLM处理
        result = safe_chat_completion(prompt)
        return result
            
    except Exception as e:
        print(f"调用AI模型处理用户画像时出错: {str(e)}")
        return generate_mock_profile_response(profile_data)

def safe_chat_completion(prompt, model="qwen-plus"):
    """安全的聊天完成函数"""
    print("正在调用 AI 模型...")
    
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a helpful assistant that outputs valid JSON."},
                {"role": "user", "content": prompt}
            ]
        )

        result = completion.choices[0].message.content.strip()
        
        print(f"AI 原始返回长度: {len(result)} 字符")

        # 清理 Markdown 代码块标记
        if result.startswith("```json"):
            result = result[7:]  # 移除 ```json
        elif result.startswith("```"):
            result = result[3:]  # 移除 ```
        
        if result.endswith("```"):
            result = result[:-3]  # 移除结尾的 ```
        
        # 清理首尾空白
        result = result.strip()
        
        # 如果结果为空，抛出异常
        if not result:
            raise ValueError("AI 返回了空结果")
        
        return result
        
    except Exception as e:
        print(f"调用 AI 模型时出错: {str(e)}")
        raise

# ============================================================================
# 提示词构建相关函数
# ============================================================================

def build_prompt(input_data):
    """构建发送给AI的提示词"""
    # 这里可以根据具体需求构建提示词
    prompt = f"""
    请根据以下输入数据生成一个结构化的JSON响应：
    
    输入数据: {json.dumps(input_data, ensure_ascii=False, indent=2)}
    
    请返回一个包含以下结构的JSON：
    {{
        "analysis": "对输入数据的分析",
        "recommendations": ["建议1", "建议2", "建议3"],
        "summary": "总结",
        "confidence": 0.85
    }}
    """
    return prompt

def build_todo_prompt(input_data):
    """构建代办总结提示词"""
    source = input_data.get('source', '未知来源')
    content = input_data.get('content', '')
    
    prompt = f"""## 任务描述
你是一个智能代办总结助手，负责将用户的消息、通知、邮件等总结成代办列表。消息来源有QQ、微信等聊天应用，有邮件，有钉钉、飞书等办公软件，有从网站上爬下来的新闻。你需要根据不同的消息源与消息内容，从中提取代办信息，以json格式输出

## 消息内容：{source}
{content}

## 输出格式
根据内容总结代办数量，直接输出一个纯净的json数组，不要包含任何注释。格式如下：
[
    {{
        "source": "消息来源",
        "content": "总结的代办内容",
        "priority": 0
    }}
]

每个待办项包含：
- source: 消息来源
- content: 总结的代办内容
- priority: 优先级（0=最高，1=中等，2=最低）

请根据消息内容提取代办信息，并判断优先级：
- 优先级0：紧急重要任务（如截止日期临近、领导直接安排等）
- 优先级1：重要但不紧急任务（如常规工作、学习计划等）
- 优先级2：一般任务（如日常事务、可选任务等）

注意：只输出JSON数组，不要添加任何其他文字说明。"""
    return prompt

def build_profile_prompt(profile_data, existing_profile=None):
    """构建用户画像专用的提示词"""
    # 读取消息记录文件
    message_records = read_file_content('消息记录.txt')
    
    # 读取交互记录文件
    interaction_records = read_file_content('交互记录.txt')
    
    # 从前端数据中提取消息
    messages = profile_data.get('messages', [])
    
    # 构建消息摘要
    message_summary = ""
    if messages:
        message_summary = "## 前端消息数据\n"
        for i, msg in enumerate(messages[:50], 1):  # 最多取前50条
            msg_type = msg.get('type', '未知')
            msg_text = msg.get('text', '')
            sender = msg.get('sender', '')
            app = msg.get('app', '')
            
            message_summary += f"{i}. [{msg_type}]"
            if sender:
                message_summary += f" {sender}"
            if app:
                message_summary += f" (来自{app})"
            message_summary += f": {msg_text[:100]}\n"
    
    prompt = f"""你是一个用户画像分析助手，负责根据用户的消息记录、交互记录和历史数据，对用户进行深度分析并生成详细的用户画像。

## 现有用户画像
{existing_profile if existing_profile else '暂无现有用户画像（首次生成）'}

## 历史消息记录（从文件读取）
{message_records if message_records else '暂无历史消息记录'}

## 交互记录（从文件读取）
{interaction_records if interaction_records else '暂无交互记录'}

{message_summary if message_summary else '## 前端消息数据\n暂无前端消息数据'}

## 分析要求
请基于以上所有信息进行综合深度分析，生成或更新用户画像。请特别关注：
1. 用户的职业和工作领域（从消息内容、沟通对象推断）
2. 用户的社交网络（从不同来源的联系人分析关系）
3. 用户的兴趣爱好和关注点（从消息主题提取）
4. 用户的行为模式（从交互记录分析习惯）
5. 用户的优先级偏好（从待办优先级调整推断）

## 输出格式
请用清晰的自然语言输出用户画像，使用以下结构：

### 用户基本信息
- 推测职业: [基于消息内容推断]
- 所属行业: [基于工作内容推断]
- 活跃时段: [基于消息时间分析]

### 社交关系网络
- 微信联系人:
  - [联系人名称]: [关系类型 - 领导/同事/朋友/客户等]
- QQ联系人:
  - [联系人名称]: [关系类型]
- 邮件联系人:
  - [联系人名称]: [关系类型]
- 其他联系人:
  - [联系人名称]: [关系类型]

### 兴趣与关注点
- 主要兴趣: [列出2-5个关键兴趣点]
- 关注领域: [工作相关、生活相关等]
- 学习倾向: [是否关注学习成长]

### 行为特征分析
- 消息处理习惯: [及时/延迟，分类处理等]
- 优先级管理风格: [如何调整任务优先级]
- 沟通风格: [正式/随意，简洁/详细等]
- 工作模式: [计划型/临时型，独立/协作等]

### 待办事项偏好
- 高优先级任务特点: [什么类型的任务被标记为紧急]
- 任务管理风格: [如何组织和调整任务]
- 拖延倾向: [是否有拖延模式]

### 综合评价
[用2-3句话总结用户的核心特征和画像]

---
更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
数据来源: {len(messages)}条消息记录，交互记录，历史数据
"""
    return prompt

# ============================================================================
# 模拟响应生成函数
# ============================================================================

def generate_mock_response(input_data):
    """生成模拟响应（当没有配置AI服务时使用）"""
    return {
        "analysis": f"已接收到输入数据，包含 {len(input_data)} 个字段",
        "recommendations": [
            "建议1：请确保数据完整性",
            "建议2：考虑数据验证",
            "建议3：优化数据处理流程"
        ],
        "summary": "数据处理完成",
        "confidence": 0.9,
        "input_data": input_data,
        "note": "这是模拟响应，请配置真实的AI服务"
    }

def generate_mock_todo_response(input_data):
    """生成代办模拟响应（当没有配置AI服务时使用）"""
    source = input_data.get('source', '未知来源')
    content = input_data.get('content', '')
    
    return [
        {
            "source": source,
            "content": f"处理来自{source}的消息：{content[:50]}...",
            "priority": 1
        },
        {
            "source": "系统生成",
            "content": "检查消息内容完整性",
            "priority": 2
        }
    ]

def generate_mock_profile_response(profile_data):
    """生成用户画像模拟响应（当没有配置AI服务时使用）"""
    return f"""- 用户职业: 程序员
- 用户行业: IT
- 用户关系：
  - 微信-联系人A：用户的领导
  - 微信-联系人B：用户的同事
  - QQ-联系人C：技术交流群成员
  - 邮件-联系人D：项目合作伙伴
- 用户兴趣：技术开发、人工智能、编程学习
- 用户偏好：中文界面、深色主题、技术讨论
- 行为特征：活跃度高、喜欢技术交流、经常参与讨论
- 工作模式：注重效率、喜欢新技术、团队协作
- 沟通风格：直接明了、技术导向、专业术语较多
- 优先级偏好：技术任务优先、学习新技能、保持技术前沿

更新时间: {datetime.now().isoformat()}
注意: 这是模拟响应，请配置真实的AI服务"""

# ============================================================================
# 文件操作相关函数
# ============================================================================

def save_profile_to_file(profile_data):
    """保存用户画像到文件"""
    try:
        # 直接保存profile_data到文件
        with open('用户画像.txt', 'w', encoding='utf-8') as f:
            f.write(profile_data)
        print("用户画像已保存到文件")
            
    except Exception as e:
        print(f"保存用户画像到文件时出错: {str(e)}")

def read_profile_from_file():
    """从文件读取用户画像"""
    try:
        with open('用户画像.txt', 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except FileNotFoundError:
        print("用户画像文件不存在")
        return None
    except Exception as e:
        print(f"读取用户画像文件时出错: {str(e)}")
        return None

def read_file_content(filename):
    """读取指定文件的内容"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except FileNotFoundError:
        print(f"文件 {filename} 不存在")
        return None
    except Exception as e:
        print(f"读取文件 {filename} 时出错: {str(e)}")
        return None

def save_message_to_file(message_data):
    """保存消息记录到消息记录文件"""
    try:
        # 读取现有消息记录
        existing_records = read_file_content('消息记录.txt') or ""
        
        # 构建新的消息记录
        timestamp = datetime.now().isoformat()
        source = message_data.get('source', '未知来源')
        content = message_data.get('content', '')
        sender = message_data.get('sender', '')
        
        # 格式化消息记录
        new_record = f"[{timestamp}] 来源: {source}"
        if sender:
            new_record += f" | 发送人: {sender}"
        new_record += f"\n内容: {content}\n{'-' * 80}\n"
        
        # 保存到文件
        with open('消息记录.txt', 'w', encoding='utf-8') as f:
            f.write(existing_records + new_record)
        
        print(f"消息记录已保存: {source} - {content[:30]}...")
    except Exception as e:
        print(f"保存消息记录时出错: {str(e)}")

def record_interaction(interaction_description):
    """记录交互操作到交互记录文件"""
    try:
        # 读取现有交互记录
        existing_records = read_file_content('交互记录.txt') or ""
        
        # 添加新的交互记录
        timestamp = datetime.now().isoformat()
        new_record = f"[{timestamp}] {interaction_description}\n"
        
        # 保存到文件
        with open('交互记录.txt', 'w', encoding='utf-8') as f:
            f.write(existing_records + new_record)
        
        print(f"交互记录已保存: {interaction_description}")
    except Exception as e:
        print(f"记录交互操作时出错: {str(e)}")

# ============================================================================
# 代办优先级管理相关函数
# ============================================================================

def update_todo_priority_in_memory(todo_id, new_priority, old_priority):
    """更新代办优先级（内存中）"""
    try:
        global todo_priorities
        
        # 从旧优先级中移除代办
        if old_priority != '未知' and old_priority in [0, 1, 2]:
            old_key = f'priority_{old_priority}'
            if todo_id in todo_priorities.get(old_key, []):
                todo_priorities[old_key].remove(todo_id)
        
        # 添加到新优先级中
        new_key = f'priority_{new_priority}'
        if new_key not in todo_priorities:
            todo_priorities[new_key] = []
        
        if todo_id not in todo_priorities[new_key]:
            todo_priorities[new_key].append(todo_id)
        
        print(f"代办 {todo_id} 已从优先级 {old_priority} 移动到优先级 {new_priority}")
        return True
        
    except Exception as e:
        print(f"更新代办优先级时出错: {str(e)}")
        return False

# ============================================================================
# 错误处理
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': '资源未找到'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': '服务器内部错误'}), 500

# ============================================================================
# 应用启动
# ============================================================================

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=4689)