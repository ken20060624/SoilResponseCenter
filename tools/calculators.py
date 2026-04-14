import math

def calculate_pollution_spread(k_value, gradient=0.01, porosity=0.3, hours=24, simulation_years=None, base_area=0.0):
    """
    使用達西定律 (Darcy's Law) 計算污染物地下運移距離
    v = (K * i) / n
    """
    if simulation_years is not None:
        hours = simulation_years * 365 * 24

    # k_value 為滲透係數 (cm/s), 轉為 m/h (乘以 36)
    k_m_h = k_value * 36.0 
    
    # 計算流速 v (公尺/小時)
    velocity = (k_m_h * gradient) / porosity
    
    # 擴散距離 (公尺)
    distance = velocity * hours
    
    # 預估影響面積 (假設為 30 度擴散角的扇形) + 使用者初始通報面積
    area = ((math.pi * (distance ** 2)) * (30 / 360)) + base_area
    
    return round(distance, 3), round(area, 3)

def calculate_remediation_budget(area, depth=2, method="excavation"):
    """
    基於台灣整治市場單價進行經費核算
    """
    volume = area * depth
    # 真實市場估價單價 (NTD/m3)
    unit_prices = {
        "excavation": 4500,        # 排出整治(離場)
        "bioremediation": 2800,    # 生物復育
        "chemical_oxidation": 6500 # 化學氧化(現地)
    }
    
    total_cost = volume * unit_prices.get(method, 5000)
    
    # Minimum base cost restriction for any remediation action
    if total_cost < 500000:
        total_cost = 500000
        
    return int(total_cost)