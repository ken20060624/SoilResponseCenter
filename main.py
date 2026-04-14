import os
import streamlit as st
import json
import re
import pydeck as pdk
import requests
import time
import random
from utils.orchestrator import run_response_team, run_feedback_loop
from utils.pdf_generator import generate_response_plan_pdf

if "processing" not in st.session_state:
    st.session_state["processing"] = False

st.set_page_config(page_title="土壤污染應變指揮中心", layout="wide", initial_sidebar_state="expanded")

with st.sidebar:
    st.header("⚙️ 系統連線檢測")
    if st.button("🔌 測試 Ollama 連線狀態", use_container_width=True):
        try:
            ollama_host = os.environ.get("OLLAMA_HOST", "localhost")
            res = requests.get(f"http://{ollama_host}:11434/", timeout=5)
            if res.status_code == 200:
                st.success("✅ Ollama 服務執行中 (OK)")
            else:
                st.warning(f"⚠️ 狀態異常 (Status: {res.status_code})")
        except Exception as e:
            st.error("❌ 連線失敗！請開啟終端機並執行 `ollama serve` 啟動服務。")
    st.markdown("---")
    
    with st.expander("📖 系統使用說明 (Manual)", expanded=False):
        try:
            with open("User_Manual.md", "r", encoding="utf-8") as f:
                manual_content = f.read()
            st.markdown(manual_content, unsafe_allow_html=True)
        except Exception:
            st.info("系統操作說明文件暫時無法讀取。")


# 經緯度座標映射字典
CITY_COORDS = {
    "keelung_city": [121.739, 25.127],
    "taipei_city": [121.565, 25.032],
    "new_taipei_city": [121.462, 25.012],
    "taoyuan_city": [121.300, 24.993],
    "hsinchu_county": [121.012, 24.813],
    "miaoli_county": [120.815, 24.560],
    "taichung_city": [120.673, 24.147],
    "changhua_county": [120.541, 24.075],
    "nantou_county": [120.683, 23.903],
    "yunlin_county": [120.527, 23.709],
    "chiayi_county": [120.449, 23.481],
    "tainan_city": [120.205, 22.999],
    "kaohsiung_city": [120.301, 22.627],
    "pingtung_county": [120.485, 22.674],
    "yilan_county": [121.753, 24.702],
    "hualien_county": [121.606, 23.985],
    "taitung_county": [121.144, 22.758],
    "penghu_county": [119.566, 23.567],
    "kinmen_county": [118.322, 24.436]
}

def render_status_light(level):
    colors = {
        "Red": "#ff4b4b",
        "Yellow": "#ffbd45",
        "Green": "#00cc96",
        "Gray": "#444444"
    }
    color = colors.get(level, colors["Gray"])
    glow = f"box-shadow: 0 0 15px {color}, 0 0 30px {color};" if level != "Gray" else ""
    st.markdown(
        f"""
        <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 20px;">
            <div style="width: 25px; height: 25px; border-radius: 50%; background-color: {color}; {glow}"></div>
            <h3 style="margin: 0;">System Alert Level: {level.upper()}</h3>
        </div>
        """,
        unsafe_allow_html=True
    )

st.title("🛡️ 土壤污染緊急應變指揮系統")
st.caption("基於 OpenClaw 邏輯與本地 Llama 3 運作 - Incident Command Center")

# Layout Setup
col_left, col_center, col_right = st.columns([1, 1.8, 1.2], gap="large")

with col_left:
    st.header("📍 現場參數")
    
    # 讀取完整的 JSON
    with open('data/geology_params.json', 'r', encoding='utf-8') as f:
        full_geo_data = json.load(f)
    
    # 動態生成下拉選單
    location_display_names = {k: v['location_name'] for k, v in full_geo_data.items()}
    is_locked = bool(st.session_state.get("locked_location"))
    location_option = st.selectbox(
        "選擇事故地點",
        options=list(location_display_names.keys()),
        format_func=lambda x: location_display_names[x],
        disabled=st.session_state["processing"] or is_locked
    )
    # --- 新增：化學物質選擇 (確保不浪費你的 chemical_db.json) ---
    with open('data/chemical_db.json', 'r', encoding='utf-8') as f:
        chem_list = json.load(f)
        chem_names = [c["contaminant_name"] for c in chem_list]
    
    selected_chem = st.selectbox("🧪 偵測污染物", options=chem_names, disabled=st.session_state["processing"] or is_locked)
    
    # 顯示該污染物的法規警告
    current_chem_data = next(item for item in chem_list if item["contaminant_name"] == selected_chem)
    st.warning(f"法規閾值：{current_chem_data['regulatory_threshold']['soil_control_standard_general']}")
    
    geo_info = full_geo_data[location_option]
    st.info(f"當地地層：{geo_info['soil_type']}\n\n{geo_info['description']}")
    
    # Render Pydeck Map
    lon, lat = CITY_COORDS.get(location_option, [121.0, 23.5])
    map_data = [{"lon": lon, "lat": lat, "elevation": 5000}]
    
    view_state = pdk.ViewState(
        longitude=lon,
        latitude=lat,
        zoom=9,
        pitch=50,
    )
    
    layer = pdk.Layer(
        "ColumnLayer",
        data=map_data,
        get_position="[lon, lat]",
        get_elevation="elevation",
        elevation_scale=1,
        radius=3000,
        get_fill_color=[255, 75, 75, 180],
        pickable=True,
        auto_highlight=True,
    )
    
    st.pydeck_chart(pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        map_style="mapbox://styles/mapbox/dark-v10",
        tooltip={"text": f"Location: {location_display_names[location_option]}\nZone Affected"}
    ))

with col_center:
    st.header("⚡ 任務協調")
    user_input = st.text_area("✍️ 請描述污染事件現況：", placeholder="例如：在某工廠後方農地發現不明綠色液體滲漏，且鄰近灌溉渠道...", height=100, disabled=st.session_state["processing"])
    
    button_label = "🛡️ 系統運作中，請稍候..." if st.session_state["processing"] else "🚀 啟動應變小組會議"
    start_btn = st.button(button_label, use_container_width=True, disabled=st.session_state["processing"])
    
    if start_btn:
        st.session_state["locked_location"] = location_option
        st.session_state["locked_chem"] = selected_chem
        st.session_state["processing"] = True
        st.session_state["animated"] = False
        if "pdf_report" in st.session_state:
            del st.session_state["pdf_report"]
        st.rerun()
        
    if st.session_state["processing"]:
        if "pending_feedback" in st.session_state:
            feedback = st.session_state["pending_feedback"]
            del st.session_state["pending_feedback"]
            
            with st.spinner("幕僚團正在針對最新指示重新研商與重算物理預測..."):
                new_results, updated_physics = run_feedback_loop(
                    st.session_state["conversation_history"],
                    st.session_state["physics_data"],
                    feedback,
                    st.session_state["locked_chem"]
                )
                
                st.session_state["conversation_history"].append({"role": "commander", "content": f"**(指揮官補充指示)** {feedback}"})
                st.session_state["conversation_history"].extend(new_results)
                st.session_state["physics_data"] = updated_physics
                
            if "pdf_report" in st.session_state:
                del st.session_state["pdf_report"]
                
            st.session_state["processing"] = False
            st.rerun()
            
        elif user_input:
            st.session_state["running"] = True
            with st.spinner("幕僚團正在基於真實地質數據進行計算與研商..."):
                chat_results, physics_data = run_response_team(
                    st.session_state["locked_location"], 
                    st.session_state["locked_chem"], 
                    user_input
                )
                st.session_state["conversation_history"] = chat_results
                st.session_state["physics_data"] = physics_data
                
                # Determine Alert status based on commander text
                commander_text = ""
                for msg in chat_results:
                    if msg['role'] == 'commander':
                        commander_text += msg['content']
                        
                if any(k in commander_text for k in ["極高", "緊急", "高風險", "立即", "嚴重", "危險", "立刻"]):
                    st.session_state["alert_level"] = "Red"
                elif any(k in commander_text for k in ["中等", "持續監測", "留意", "中風險", "異常"]):
                    st.session_state["alert_level"] = "Yellow"
                else:
                    st.session_state["alert_level"] = "Green"
            st.session_state["processing"] = False
            st.rerun()
        else:
            st.warning("請先輸入污染情境描述。")
            st.session_state["processing"] = False

    if st.session_state.get("conversation_history"):
        render_status_light(st.session_state.get("alert_level", "Gray"))
        
        st.subheader("🗣️ 幕僚團研商會議紀錄")
        chat_container = st.container(height=600)
        with chat_container:
            for msg in st.session_state["conversation_history"]:
                icons = {
                    "commander": "👨‍⚖️",
                    "geologist": "⛰️",
                    "toxicologist": "🧪",
                    "gis_officer": "🗺️",
                    "cfo": "💰",
                    "legal_advisor": "⚖️",
                    "env_engineer": "👷",
                    "pr_officer": "📢"
                }
                with st.chat_message(msg["role"], avatar=icons.get(msg["role"], "🤖")):
                    st.write(f"**{msg['role'].upper()}**")
                    st.write(msg["content"])

        st.markdown("---")
        
        commander_feedback = st.chat_input("指揮官請下達進一步指示...", disabled=st.session_state["processing"])
        if commander_feedback:
            st.session_state["pending_feedback"] = commander_feedback
            st.session_state["processing"] = True
            st.session_state["animated"] = False
            st.rerun()
    else:
        render_status_light("Gray")

with col_right:
    st.header("📈 財務與風險面板")
    
    if st.session_state.get("physics_data") and not st.session_state.get("processing"):
        physics_data = st.session_state["physics_data"]
        
        area_val = physics_data.get("area", 0)
        dist_val = physics_data.get("dist", 0)
        budget_val = physics_data.get("budget", 0)
        
        if not st.session_state.get("animated"):
            st.session_state["animated"] = True
            
            ph_area = st.empty()
            ph_dist = st.empty()
            ph_budg = st.empty()
            
            for _ in range(20):
                ph_area.metric(label="一年後預估受污面積 (m²)", value=f"{random.uniform(50, 500):.3f}")
                ph_dist.metric(label="一年後擴散距離 (m)", value=f"{random.uniform(5, 50):.3f}")
                ph_budg.metric(label="預計整治總預算 (NTD)", value=f"${random.randint(1000000, 9000000):,}")
                time.sleep(0.1)
                
            ph_area.empty()
            ph_dist.empty()
            ph_budg.empty()

        st.metric(label="一年後預估受污面積 (m²)", value=f"{area_val:.3f}", delta="警戒" if area_val > 100 else "穩定", delta_color="inverse")
        st.metric(label="一年後擴散距離 (m)", value=f"{dist_val:.3f}")
        st.metric(label="預計整治總預算 (NTD)", value=f"${budget_val:,}", delta="財務壓力" if budget_val>10000000 else "可控", delta_color="inverse")
        
        st.markdown("---")
        st.subheader("📊 總體模型匯報")
        st.code(physics_data["raw_text"])
        
        st.markdown("---")
        st.subheader("📄 官方應變計畫書")
        
        if "pdf_report" not in st.session_state:
            from utils.pdf_generator import generate_response_plan_pdf
            pdf_data = generate_response_plan_pdf(
                st.session_state["conversation_history"], 
                st.session_state.get("physics_data", {}), 
                location_display_names[st.session_state["locked_location"]],
                st.session_state["locked_chem"]
            )
            st.session_state["pdf_report"] = bytes(pdf_data)

        st.download_button(
            label="📥 下載完整官方應變計畫書 (PDF)",
            data=st.session_state["pdf_report"],
            file_name=f"Pollution_Report_Log.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    else:
        st.info("等待任務啟動收集數據..." if not st.session_state.get("processing") else "正在掃描與運算中...")
        st.metric(label="預測受污面積 (m²)", value="---")
        st.metric(label="總預算估算 (NTD)", value="---")