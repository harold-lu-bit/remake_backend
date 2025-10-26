"""
测试用户画像更新功能
"""
import requests
import json

BASE_URL = "http://localhost:4689"

def test_update_profile():
    """测试更新用户画像"""
    print("=" * 80)
    print("测试用户画像更新功能")
    print("=" * 80)
    
    # 模拟前端发送的消息数据
    test_data = {
        "messages": [
            {
                "id": 1,
                "text": "明天下午3点开会，讨论项目进度",
                "type": "聊天",
                "sender": "张领导",
                "app": "微信",
                "timestamp": 1729900000000
            },
            {
                "id": 2,
                "text": "请在周五前提交季度报告",
                "type": "邮件",
                "timestamp": 1729900100000
            },
            {
                "id": 3,
                "text": "产品需求文档已更新，请查阅",
                "type": "文档",
                "timestamp": 1729900200000
            },
            {
                "id": 4,
                "text": "技术分享会，讨论AI应用",
                "type": "聊天",
                "sender": "李同事",
                "app": "QQ",
                "timestamp": 1729900300000
            }
        ],
        "timestamp": 1729900400000
    }
    
    print(f"\n发送测试数据：{len(test_data['messages'])} 条消息")
    
    try:
        # 发送更新请求
        response = requests.put(
            f"{BASE_URL}/api/profile",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )
        
        print(f"\n响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ 更新成功！")
            print(f"成功标志: {result.get('success')}")
            print(f"消息: {result.get('message')}")
            print(f"时间戳: {result.get('timestamp')}")
            
            if result.get('profile'):
                print("\n" + "=" * 80)
                print("生成的用户画像：")
                print("=" * 80)
                print(result['profile'])
                print("=" * 80)
        else:
            print(f"\n❌ 更新失败！")
            print(f"错误信息: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("\n❌ 连接失败！请确保后端服务正在运行 (http://localhost:4689)")
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")

def test_get_profile():
    """测试获取用户画像"""
    print("\n" + "=" * 80)
    print("测试获取用户画像功能")
    print("=" * 80)
    
    try:
        response = requests.get(f"{BASE_URL}/api/profile")
        
        print(f"\n响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("\n✅ 获取成功！")
            
            if result.get('profile'):
                print("\n" + "=" * 80)
                print("当前用户画像：")
                print("=" * 80)
                print(result['profile'])
                print("=" * 80)
            else:
                print("\n暂无用户画像")
        else:
            print(f"\n❌ 获取失败！")
            print(f"错误信息: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("\n❌ 连接失败！请确保后端服务正在运行 (http://localhost:4689)")
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")

if __name__ == "__main__":
    print("\n请确保后端服务已启动 (python app.py)")
    input("\n按回车键开始测试...")
    
    # 测试更新用户画像
    test_update_profile()
    
    # 等待
    print("\n" + "=" * 80)
    input("按回车键继续获取用户画像...")
    
    # 测试获取用户画像
    test_get_profile()
    
    print("\n\n测试完成！")
