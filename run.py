#!/usr/bin/env python3
"""
Flask应用启动脚本
"""
import app

if __name__ == '__main__':
    app.app.run(debug=True, host='localhost', port=4689)
