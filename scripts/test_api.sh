#!/bin/bash

# API接口测试脚本
# 用于测试智能销售助手的所有接口

set -e  # 遇到错误立即退出

BASE_URL="http://localhost:8000"
echo "🚀 开始测试智能销售助手API接口..."
echo "📡 服务地址: $BASE_URL"
echo

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 测试函数
test_endpoint() {
    local name="$1"
    local method="$2"
    local endpoint="$3"
    local data="$4"
    local expected_status="${5:-200}"
    
    echo -e "${BLUE}🧪 测试: $name${NC}"
    echo "   方法: $method"
    echo "   路径: $endpoint"
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -w "\n%{http_code}" "$BASE_URL$endpoint")
    else
        response=$(curl -s -w "\n%{http_code}" -X "$method" "$BASE_URL$endpoint" \
                   -H "Content-Type: application/json" \
                   -d "$data")
    fi
    
    # 分离响应体和状态码
    status_code=$(echo "$response" | tail -n1)
    response_body=$(echo "$response" | head -n -1)
    
    if [ "$status_code" = "$expected_status" ]; then
        echo -e "   ${GREEN}✅ 成功 (状态码: $status_code)${NC}"
        echo "   响应: ${response_body:0:100}..."
    else
        echo -e "   ${RED}❌ 失败 (期望: $expected_status, 实际: $status_code)${NC}"
        echo "   响应: $response_body"
    fi
    echo
}

# 检查服务是否运行
echo -e "${YELLOW}🔍 检查服务状态...${NC}"
if curl -s "$BASE_URL/api/health" > /dev/null; then
    echo -e "${GREEN}✅ 服务正在运行${NC}"
else
    echo -e "${RED}❌ 服务未运行，请先启动服务${NC}"
    echo "启动命令: python web/web_app.py"
    exit 1
fi
echo

echo "==================== 主要接口测试 ===================="

# 1. 健康检查
test_endpoint "健康检查" "GET" "/api/health"

# 2. 非流式聊天 - 产品查询
test_endpoint "产品查询聊天" "POST" "/api/chat" \
'{"message": "我想买一台笔记本电脑", "conversation_id": "test_product"}'

# 3. 非流式聊天 - 价格查询  
test_endpoint "价格查询聊天" "POST" "/api/chat" \
'{"message": "iPhone 15 Pro多少钱？", "conversation_id": "test_price"}'

# 4. 非流式聊天 - 技术规格
test_endpoint "技术规格聊天" "POST" "/api/chat" \
'{"message": "MacBook Pro的详细配置是什么？", "conversation_id": "test_specs"}'

echo "==================== Debug接口测试 ===================="

# 5. 意图分类 - 自动模式
test_endpoint "意图分类(自动)" "POST" "/api/debug/intent-classify" \
'{"message": "我想买一台MacBook Pro", "method": "auto"}'

# 6. 意图分类 - LLM模式
test_endpoint "意图分类(LLM)" "POST" "/api/debug/intent-classify" \
'{"message": "iPhone 15多少钱？", "method": "llm"}'

# 7. 意图分类 - 关键词模式
test_endpoint "意图分类(关键词)" "POST" "/api/debug/intent-classify" \
'{"message": "价格 iPhone 15 Pro", "method": "keywords"}'

# 8. 提示语生成 - 通用
test_endpoint "提示语生成(通用)" "POST" "/api/debug/generate-prompt" \
'{"prompt_type": "general", "user_message": "你好"}'

# 9. 提示语生成 - 产品
test_endpoint "提示语生成(产品)" "POST" "/api/debug/generate-prompt" \
'{"prompt_type": "product", "user_message": "我想买一台笔记本电脑"}'

# 10. 提示语生成 - 价格
test_endpoint "提示语生成(价格)" "POST" "/api/debug/generate-prompt" \
'{"prompt_type": "price", "user_message": "iPhone多少钱"}'

# 11. 需求分析 - 简单需求
test_endpoint "需求分析(简单)" "POST" "/api/debug/analyze-needs" \
'{"message": "我想买一台笔记本电脑，预算15000，主要用于编程"}'

# 12. 需求分析 - 复杂需求
test_endpoint "需求分析(复杂)" "POST" "/api/debug/analyze-needs" \
'{"message": "需要一台轻薄的笔记本，13-14寸，续航要好，主要办公用，预算1万以内，最好是苹果或者联想的"}'

# 13. 需求分析 - 无明确需求
test_endpoint "需求分析(无需求)" "POST" "/api/debug/analyze-needs" \
'{"message": "你好，今天天气怎么样？"}'

# 14. 系统状态检查
test_endpoint "系统状态检查" "GET" "/api/debug/status"

echo "==================== 其他接口测试 ===================="

# 15. 获取对话历史
test_endpoint "获取对话历史" "GET" "/api/conversations/test_product"

# 16. 清除对话历史
test_endpoint "清除对话历史" "DELETE" "/api/conversations/test_product"

echo "==================== 流式接口测试 ===================="

echo -e "${BLUE}🧪 测试: 流式聊天接口${NC}"
echo "   方法: POST"
echo "   路径: /api/chat/stream"
echo "   注意: 流式接口需要特殊处理，这里仅测试连接"

# 流式接口测试（简单连接测试）
stream_response=$(timeout 10s curl -s -X POST "$BASE_URL/api/chat/stream" \
    -H "Content-Type: application/json" \
    -d '{"message": "iPhone有什么特点？", "conversation_id": "test_stream"}' \
    -N --no-buffer | head -n 5)

if [ $? -eq 0 ] || [ $? -eq 124 ]; then  # 0=正常, 124=timeout
    echo -e "   ${GREEN}✅ 流式接口连接成功${NC}"
    echo "   响应预览: $(echo "$stream_response" | head -n 2)"
else
    echo -e "   ${RED}❌ 流式接口连接失败${NC}"
fi
echo

echo "==================== 测试完成 ===================="
echo -e "${GREEN}🎉 API接口测试完成！${NC}"
echo
echo "📖 更多测试示例请参考 README.md 中的 API 接口文档"
echo "🌐 Swagger文档: $BASE_URL/docs"
echo "📊 系统状态: $BASE_URL/api/debug/status" 