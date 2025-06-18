"""
数据库模拟模块
提供产品数据、价格信息、技术规格和订单管理功能
"""
from typing import List, Dict, Optional, Any
import json
from src.state import Product, PriceInfo, OrderInfo


class ProductDatabase:
    """产品数据库模拟"""
    
    def __init__(self):
        self.products = self._initialize_products()
    
    def _initialize_products(self) -> List[Product]:
        """初始化产品数据"""
        return [
            Product(
                id="laptop_001",
                name="MacBook Pro 14英寸",
                category="laptop",
                price=15999.0,
                brand="Apple",
                specs={
                    "processor": "M3 Pro芯片",
                    "memory": "16GB",
                    "storage": "512GB SSD",
                    "display": "14.2英寸 Liquid Retina XDR",
                    "battery": "最长18小时",
                    "weight": "1.6kg"
                },
                description="专业级笔记本电脑，适合开发和创意工作",
                stock=50
            ),
            Product(
                id="laptop_002",
                name="ThinkPad X1 Carbon",
                category="laptop",
                price=12999.0,
                brand="Lenovo",
                specs={
                    "processor": "Intel Core i7-1365U",
                    "memory": "16GB LPDDR5",
                    "storage": "512GB SSD",
                    "display": "14英寸 2.8K OLED",
                    "battery": "最长16小时",
                    "weight": "1.12kg"
                },
                description="轻薄商务笔记本，极致便携",
                stock=30
            ),
            Product(
                id="smartphone_001",
                name="iPhone 15 Pro",
                category="smartphone",
                price=7999.0,
                brand="Apple",
                specs={
                    "processor": "A17 Pro芯片",
                    "memory": "8GB",
                    "storage": "128GB",
                    "display": "6.1英寸 Super Retina XDR",
                    "camera": "48MP三摄系统",
                    "battery": "最长23小时视频播放"
                },
                description="专业级智能手机，钛金属设计",
                stock=100
            ),
            Product(
                id="tablet_001",
                name="iPad Pro 12.9英寸",
                category="tablet",
                price=8599.0,
                brand="Apple",
                specs={
                    "processor": "M2芯片",
                    "memory": "8GB",
                    "storage": "128GB",
                    "display": "12.9英寸 Liquid Retina XDR",
                    "connectivity": "Wi-Fi 6E",
                    "weight": "682g"
                },
                description="专业级平板电脑，支持Apple Pencil",
                stock=25
            )
        ]
    
    def search_products(self, category: Optional[str] = None, 
                       budget: Optional[int] = None, 
                       brand: Optional[str] = None) -> List[Product]:
        """根据条件搜索产品"""
        results = self.products.copy()
        
        if category:
            results = [p for p in results if p.category.lower() == category.lower()]
        
        if budget:
            results = [p for p in results if p.price <= budget]
        
        if brand:
            results = [p for p in results if p.brand.lower() == brand.lower()]
        
        return results
    
    def get_product_by_id(self, product_id: str) -> Optional[Product]:
        """根据ID获取产品"""
        for product in self.products:
            if product.id == product_id:
                return product
        return None


class PriceDatabase:
    """价格数据库模拟"""
    
    def __init__(self):
        self.price_data = self._initialize_prices()
    
    def _initialize_prices(self) -> Dict[str, PriceInfo]:
        """初始化价格数据"""
        return {
            "laptop_001": PriceInfo(
                product_id="laptop_001",
                product_name="MacBook Pro 14英寸",
                current_price=15999.0,
                original_price=17999.0,
                discount=0.11,
                promotion="双十一特惠价"
            ),
            "laptop_002": PriceInfo(
                product_id="laptop_002",
                product_name="ThinkPad X1 Carbon",
                current_price=12999.0,
                original_price=14999.0,
                discount=0.13,
                promotion="商务用户专享价"
            ),
            "smartphone_001": PriceInfo(
                product_id="smartphone_001",
                product_name="iPhone 15 Pro",
                current_price=7999.0,
                original_price=7999.0,
                promotion="新品上市价"
            ),
            "tablet_001": PriceInfo(
                product_id="tablet_001",
                product_name="iPad Pro 12.9英寸",
                current_price=8599.0,
                original_price=9599.0,
                discount=0.10,
                promotion="学生教育优惠价"
            )
        }
    
    def get_price_info(self, product_name: str) -> Optional[PriceInfo]:
        """根据产品名称获取价格信息"""
        product_name_lower = product_name.lower()
        
        # 直接匹配产品名称
        for price_info in self.price_data.values():
            if product_name_lower in price_info.product_name.lower():
                return price_info
        
        # 如果没有找到，尝试关键词匹配
        keyword_mappings = {
            'macbook': 'MacBook Pro',
            'mac': 'MacBook Pro', 
            'iphone': 'iPhone 15 Pro',
            '苹果手机': 'iPhone 15 Pro',
            'ipad': 'iPad Pro',
            '平板': 'iPad Pro',
            'thinkpad': 'ThinkPad X1 Carbon',
            '联想': 'ThinkPad X1 Carbon'
        }
        
        for keyword, mapped_name in keyword_mappings.items():
            if keyword in product_name_lower:
                for price_info in self.price_data.values():
                    if mapped_name.lower() in price_info.product_name.lower():
                        return price_info
        
        return None


class SpecsDatabase:
    """技术规格数据库模拟"""
    
    def __init__(self):
        self.specs_data = self._initialize_specs()
    
    def _initialize_specs(self) -> Dict[str, Dict[str, Any]]:
        """初始化技术规格数据"""
        return {
            "laptop_001": {
                "detailed_specs": {
                    "processor": {
                        "model": "Apple M3 Pro",
                        "cores": "11核CPU，14核GPU",
                        "neural_engine": "16核神经网络引擎"
                    },
                    "memory": {
                        "size": "16GB",
                        "type": "统一内存架构",
                        "bandwidth": "150GB/s"
                    },
                    "display": {
                        "size": "14.2英寸",
                        "resolution": "3024×1964",
                        "technology": "Liquid Retina XDR",
                        "brightness": "1600尼特峰值亮度"
                    },
                    "connectivity": {
                        "ports": ["3×Thunderbolt 4", "HDMI", "SDXC卡槽", "3.5mm耳机插孔"],
                        "wireless": ["Wi-Fi 6E", "蓝牙5.3"]
                    }
                }
            },
            "smartphone_001": {
                "detailed_specs": {
                    "processor": {
                        "model": "A17 Pro",
                        "manufacturing": "3纳米工艺",
                        "gpu": "6核图形处理器"
                    },
                    "camera": {
                        "main": "48MP主摄",
                        "ultra_wide": "13MP超广角",
                        "telephoto": "12MP长焦",
                        "features": ["动作模式", "电影级模式", "微距摄影"]
                    },
                    "display": {
                        "size": "6.1英寸",
                        "technology": "Super Retina XDR OLED",
                        "resolution": "2556×1179",
                        "refresh_rate": "120Hz自适应刷新率"
                    }
                }
            }
        }
    
    def get_detailed_specs(self, product_name: str) -> Optional[Dict[str, Any]]:
        """获取详细技术规格"""
        # 关键词到产品ID的映射
        keyword_mappings = {
            'macbook': 'laptop_001',
            'mac': 'laptop_001',
            'iphone': 'smartphone_001', 
            '苹果手机': 'smartphone_001',
            'ipad': 'tablet_001',
            '平板': 'tablet_001',
            'thinkpad': 'laptop_002',
            '联想': 'laptop_002'
        }
        
        product_name_lower = product_name.lower()
        
        # 尝试关键词匹配
        for keyword, product_id in keyword_mappings.items():
            if keyword in product_name_lower:
                specs = self.specs_data.get(product_id)
                if specs:
                    return specs
        
        # 如果关键词匹配失败，尝试直接用产品名称作为ID
        return self.specs_data.get(product_name)


class OrderDatabase:
    """订单数据库模拟"""
    
    def __init__(self, product_db: ProductDatabase):
        self.product_db = product_db
        self.orders = []
    
    def check_stock_and_create_order(self, product_id: str, quantity: int = 1) -> OrderInfo:
        """检查库存并创建订单信息"""
        product = self.product_db.get_product_by_id(product_id)
        
        if not product:
            raise ValueError(f"产品ID {product_id} 不存在")
        
        total_price = product.price * quantity
        
        return OrderInfo(
            product_id=product_id,
            product_name=product.name,
            quantity=quantity,
            total_price=total_price,
            stock_available=product.stock,
            estimated_delivery="3-5个工作日" if product.stock >= quantity else "缺货，预计15个工作日"
        )
    
    def create_order(self, product: Product, user_needs: Any) -> Dict[str, Any]:
        """根据产品和用户需求创建订单"""
        order_info = OrderInfo(
            product_id=product.id,
            product_name=product.name,
            quantity=1,
            total_price=product.price,
            stock_available=product.stock,
            estimated_delivery="3-5个工作日" if product.stock > 0 else "缺货，预计15个工作日"
        )
        
        return {
            "order_id": f"ORD_{len(self.orders) + 1:06d}",
            "product_info": {
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "brand": product.brand
            },
            "order_details": order_info.__dict__,
            "payment_options": ["支付宝", "微信支付", "银行卡", "花呗分期"],
            "delivery_options": ["标准配送", "次日达", "上门自提"],
            "warranty": "1年全国联保",
            "return_policy": "7天无理由退货"
        }
    
    def create_general_order(self, user_needs: Any) -> Dict[str, Any]:
        """创建一般订单信息"""
        return {
            "order_id": f"ORD_{len(self.orders) + 1:06d}",
            "status": "待选择产品",
            "message": "请先选择您要购买的具体产品",
            "suggested_actions": [
                "浏览产品推荐",
                "查看价格信息", 
                "了解技术规格",
                "联系客服咨询"
            ],
            "contact_info": {
                "phone": "400-123-4567",
                "email": "service@example.com",
                "wechat": "销售助手微信号"
            }
        }


# 全局数据库实例
product_db = ProductDatabase()
price_db = PriceDatabase()
specs_db = SpecsDatabase()
order_db = OrderDatabase(product_db) 