"""
销售助手状态管理
定义图的状态结构和数据模型
"""
from typing import List, Dict, Optional, Annotated, Any
from pydantic import BaseModel, Field
from langgraph.graph import MessagesState
from langchain_core.messages import BaseMessage


# 用户需求数据模型
class UserNeeds(BaseModel):
    category: Optional[str] = None  # 产品类别
    budget: Optional[int] = None    # 预算范围
    use_case: Optional[str] = None  # 使用场景
    preferred_brands: List[str] = Field(default_factory=list)  # 偏好品牌
    special_requirements: List[str] = Field(default_factory=list)  # 特殊需求


# 产品信息数据模型
class Product(BaseModel):
    id: str
    name: str
    category: str
    price: float
    brand: str
    specs: Dict[str, Any]
    description: str
    stock: int = 0


# 价格信息数据模型
class PriceInfo(BaseModel):
    product_id: str
    product_name: str
    current_price: float
    original_price: Optional[float] = None
    discount: Optional[float] = None
    promotion: Optional[str] = None


# 订单信息数据模型
class OrderInfo(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    total_price: float
    stock_available: int
    estimated_delivery: Optional[str] = None


# 销售助手状态
class SalesAssistantState(MessagesState):
    """销售助手的状态，继承自MessagesState以获得消息处理能力"""
    
    # 用户需求分析结果
    user_needs: Optional[UserNeeds] = None
    
    # 当前意图分类
    current_intent: Optional[str] = None
    
    # 推荐产品列表
    recommended_products: List[Product] = Field(default_factory=list)
    
    # 价格信息
    price_info: Optional[PriceInfo] = None
    
    # 技术规格信息
    tech_specs: Optional[Dict[str, Any]] = None
    
    # 订单信息
    order_info: Optional[OrderInfo] = None
    
    # 当前处理步骤
    current_step: str = "start"
    
    # 错误信息
    error_message: Optional[str] = None


# 意图类型常量
class IntentType:
    PRODUCT_QUERY = "PRODUCT_QUERY"      # 产品咨询
    PRICE_INFO = "PRICE_INFO"            # 价格查询
    TECH_SPECS = "TECH_SPECS"            # 技术规格
    PURCHASE_INTENT = "PURCHASE_INTENT"   # 购买意向
    GENERAL_INQUIRY = "GENERAL_INQUIRY"   # 一般询问 