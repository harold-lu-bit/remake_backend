#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
API 测试脚本 - 用于诊断 /api/ai/process 端点问题
"""

import requests
import json

# 测试数据
test_data = {
    "source": "微信",
    "content": "明天下午3点开会，讨论项目进度",
    "sender": "张经理",
    "timestamp": 1698304800000
}

print("=" * 60)
print("测试 /api/ai/process 端点")
print("=" * 60)

print("\n1. 发送的测试数据：")
print(json.dumps(test_data, ensure_ascii=False, indent=2))

try:
    # 发送 POST 请求
    print("\n2. 发送 POST 请求到 http://localhost:4689/api/ai/process")
    response = requests.post(
        'http://localhost:4689/api/ai/process',
        json=test_data,
        headers={'Content-Type': 'application/json'},
        timeout=30
    )
    
    print(f"\n3. HTTP 状态码: {response.status_code}")
    
    # 打印响应头
    print(f"\n4. 响应头:")
    for key, value in response.headers.items():
        print(f"   {key}: {value}")
    
    # 打印响应内容
    print(f"\n5. 响应内容:")
    try:
        result = response.json()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
        # 检查响应结构
        print(f"\n6. 响应分析:")
        if 'success' in result:
            print(f"   - success: {result['success']}")
        if 'todos' in result:
            print(f"   - todos 数量: {len(result['todos']) if result['todos'] else 0}")
            if result['todos']:
                print(f"   - todos 内容:")
                for i, todo in enumerate(result['todos'], 1):
                    print(f"     {i}. {json.dumps(todo, ensure_ascii=False)}")
        if 'error' in result:
            print(f"   - 错误信息: {result['error']}")
            
    except json.JSONDecodeError as e:
        print(f"   JSON 解析失败: {e}")
        print(f"   原始响应文本: {response.text}")
    
except requests.exceptions.ConnectionError:
    print("\n❌ 错误: 无法连接到后端服务器")
    print("   请确保后端服务正在运行: python app.py")
    
except requests.exceptions.Timeout:
    print("\n❌ 错误: 请求超时")
    print("   AI 处理可能需要更长时间")
    
except Exception as e:
    print(f"\n❌ 错误: {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
