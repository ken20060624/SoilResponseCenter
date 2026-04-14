import json
from agents.prompts import AGENT_PROMPTS
from tools.calculators import calculate_pollution_spread, calculate_remediation_budget
from utils.llm_client import call_local_llm

def run_response_team(location_key, chemical_name, description):
    # 1. 讀取地質數據
    with open('data/geology_params.json', 'r', encoding='utf-8') as f:
        geo_data = json.load(f).get(location_key, {})

    # 2. 讀取化學物質數據
    with open('data/chemical_db.json', 'r', encoding='utf-8') as f:
        chem_list = json.load(f)
        # 尋找對應的化學物質資料
        chem_data = next((item for item in chem_list if item["contaminant_name"] == chemical_name), chem_list[0])

    import re
    # Extract base area mapping
    base_area_match = re.search(r'(\d+[\.\d]*)\s*(m2|m\^2|平方公尺|平方米)', description)
    base_area = float(base_area_match.group(1)) if base_area_match else 0.0

    # 如果使用者未輸入描述或為空，預設提供 720 小時的環境。
    if not description or not description.strip():
        description = "發生不明污染滲漏事件，已持續約 720 小時。"
    
    # 解析時間給物理引擎
    time_match = re.search(r'(\d+)\s*(個)?小?時', description)
    sim_hours = int(time_match.group(1)) if time_match else 720

    # --- 物理與財務計算 ---
    k_val = geo_data.get("k_value", 0.0001)
    
    # Current Impact
    current_dist, current_area = calculate_pollution_spread(k_val, hours=sim_hours, base_area=base_area)
    
    # Projected Impact (1 Year)
    distance, area = calculate_pollution_spread(k_val, simulation_years=1, base_area=base_area)
    
    # 這裡根據化學資料庫建議的整治方法，動態調整預算
    best_method = chem_data["recommended_remediation"][0] # 拿第一個推薦方法
    budget = calculate_remediation_budget(area, depth=2, method="chemical_oxidation")

    # --- 彙整真實背景 ---
    real_context = f"""
    [真實監測與毒理數據]
    地點：{geo_data.get('location_name')} ({geo_data.get('soil_type')})
    污染物：{chem_data['contaminant_name']} (CAS: {chem_data['cas_number']})
    法規標準值：{chem_data['regulatory_threshold']['soil_control_standard_general']}
    對人體影響：{", ".join(chem_data['health_impacts'][:2])}...
    
    [年度預測模型 Projected Impact]
    根據模型預測，若不採取行動，一年後污染將擴散至 {distance} 公尺 (面積: {area}m2)，
    並造成龐大負擔，預計整治總預算將高達 NTD {budget:,}。
    建議技術：{", ".join(chem_data['recommended_remediation'])}
    """

    results = []
    team_order = ["gis_officer", "geologist", "toxicologist", "cfo", "legal_advisor", "commander"]
    static_background = description + "\n" + real_context
    current_conversation = ""
    
    for member in team_order:
        prompt = AGENT_PROMPTS[member]
        
        if member == "commander":
            if len(description) < 20:
                prompt += " " + "If the user description is short, explicitly state: '由於現場資訊有限，目前分析基於地質數據模型預測。'"
            # Commander needs the full context to summarize everything.
            agent_input = f"數據背景：\n{static_background}\n\n以下是各專家的意見：\n{current_conversation}\n請進行最終決策與總結。"
        else:
            # Experts only get the trimmed perspective cue.
            agent_input = f"數據背景：\n{static_background}\n\n先前的專家已發表意見。現在，請提供你作為 [{member}] 的具體專業觀點。請務必全程使用繁體中文，切勿使用英文或其他語言，且輸出必須精確對應給定的數據背景（如正確的地點名稱與時間），不可產生幻覺。"
            
        response = call_local_llm(prompt, agent_input)
        results.append({"role": member, "content": response})
        current_conversation += f"\n[{member}]: {response}"

    physics_dict = {
        "area": area,
        "dist": distance,
        "budget": budget,
        "raw_text": real_context
    }

    return results, physics_dict

def run_feedback_loop(previous_results, physics_dict, feedback, chemical_name):
    """
    處理指揮官後續的 Feedback 指示，針對特定 Agent 重新研議，並嘗試解析被更改的物理預算數據
    """
    import re
    recent_history = previous_results[-3:] if len(previous_results) >= 3 else previous_results
    current_conversation = "\n".join([f"[{msg['role']}]: {msg['content']}" for msg in recent_history])
    
    # 指定被呼叫的特定對象
    team_order = ["cfo", "legal_advisor", "env_engineer"]
    feedback_context = f"先前會議紀錄摘要：\n{current_conversation}\n\n指揮官最新指示：【{feedback}】\n請根據指揮官的最新指示修正你的專業方案。"
    
    new_results = []
    updated_physics = physics_dict.copy()
    
    for member in team_order:
        prompt = AGENT_PROMPTS[member]
        agent_input = f"數據背景：\n{physics_dict['raw_text']}\n\n{feedback_context}\n請提供你的特定 [{member}] 修正觀點。"
        
        response = call_local_llm(prompt, agent_input)
        new_results.append({"role": member, "content": response})
        feedback_context += f"\n[{member}]: {response}"
        
        # 預算 Regex Hook
        if member == "cfo":
            budget_match = re.search(r'\[UPDATED BUDGET\]\s*NTD\s*([\d,]+)', response, re.IGNORECASE)
            if budget_match:
                try:
                    updated_physics["budget"] = int(budget_match.group(1).replace(',', ''))
                except ValueError:
                    pass

    return new_results, updated_physics