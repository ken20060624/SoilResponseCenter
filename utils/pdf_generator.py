import os
import io
import datetime
import streamlit as st
from fpdf import FPDF
import re

class ResponsePlanPDF(FPDF):
    def header(self):
        self.set_font('Firefly', 'B', 15)
        try:
            self.cell(0, 10, '土壤污染緊急應變指揮中心 - 官方應變計畫書', border=0, align='C', new_x="LMARGIN", new_y="NEXT")
        except TypeError:
            self.cell(0, 10, '土壤污染緊急應變指揮中心 - 官方應變計畫書', border=0, align='C', ln=1)
        self.line(10, 20, 200, 20)
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Firefly', '', 8)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')

def draw_chinese_multicell(pdf, w, h, txt):
    # 手動處裡中文折行，避免「Not enough horizontal space」報錯
    for line in txt.split('\n'):
        if not line:
            pdf.ln(h)
            continue
        while len(line) > 0:
            cut_idx = 1
            while cut_idx <= len(line) and pdf.get_string_width(line[:cut_idx]) < w:
                cut_idx += 1
            cut_idx -= 1
            if cut_idx == 0:
                cut_idx = 1
            try:
                pdf.cell(w, h, line[:cut_idx], new_x="LMARGIN", new_y="NEXT")
            except TypeError:
                pdf.cell(w, h, line[:cut_idx], ln=1)
            line = line[cut_idx:]

def generate_response_plan_pdf(conversation_history, physics_data, location_name, selected_chem):
    """
    從 agent 系統紀錄及 physics_data 生成無限延伸的年代紀紀錄 PDF byte stream。
    """
    pdf = ResponsePlanPDF()
    
    font_path = "data/fonts/fireflysung.ttf"
    if not os.path.exists(font_path):
        st.error("Font file missing")
        
    try:
        pdf.add_font("Firefly", style="", fname=font_path)
        pdf.add_font("Firefly", style="B", fname=font_path)
    except:
        pass

    pdf.add_page()
    pdf.set_font("Firefly", size=12)
    
    w = pdf.w - 2 * pdf.l_margin

    # 1. 執行摘要 (Executive Summary)
    pdf.set_font("Firefly", 'B', 14)
    try:
        pdf.cell(0, 10, '一、任務情境與影響邊界 (Task & Impact)', new_x="LMARGIN", new_y="NEXT")
    except TypeError:
        pdf.cell(0, 10, '一、任務情境與影響邊界 (Task & Impact)', ln=1)
    
    pdf.set_font("Firefly", '', 11)
    
    if isinstance(physics_data, dict):
        area_val = physics_data.get("area", "未知")
        dist_val = physics_data.get("dist", "未知")
        budget_val = physics_data.get("budget", "未知")
        
        # Format if numeric
        if isinstance(budget_val, (int, float)):
            budget_val = f"{budget_val:,}"
    else:
        area_val = "未知"
        dist_val = "未知"
        budget_val = "未知"

    summary_text = (
        f"事故地點：{location_name}\n"
        f"主要污染物：{selected_chem}\n"
        f"建立時間：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    draw_chinese_multicell(pdf, w, 7, summary_text)
    pdf.ln(2)
    
    data_text = (
        f"[環境模型基礎數據]\n"
        f"- 預測擴散距離：{dist_val}\n"
        f"- 預估最大受污面積：{area_val}\n"
        f"- 預設工程整治經費：NTD {budget_val}"
    )
    draw_chinese_multicell(pdf, w, 7, data_text)
    pdf.ln(5)

    # 2. 幕僚團會議紀錄 (Chronological Agent Deliberation Log)
    pdf.set_font("Firefly", 'B', 14)
    try:
        pdf.cell(0, 10, '二、幕僚團指揮與應變對話紀錄 (Chronological Deliberation)', new_x="LMARGIN", new_y="NEXT")
    except TypeError:
        pdf.cell(0, 10, '二、幕僚團指揮與應變對話紀錄 (Chronological Deliberation)', ln=1)
        
    pdf.set_font("Firefly", '', 11)
    
    for msg in conversation_history:
        role_map = {
            "commander": "[總指揮官 Commander]",
            "commander_user": "[人類指揮官 User Feedback]",
            "geologist": "[地質專家 Geologist]",
            "toxicologist": "[化學毒理 Toxicologist]",
            "gis_officer": "[空間圖資 GIS Officer]",
            "cfo": "[財務控制 CFO]",
            "legal_advisor": "[法律合規 Legal]",
            "env_engineer": "[環境工程 Env_Engineer]",
            "pr_officer": "[公共關係 PR_Officer]"
        }
        role_title = role_map.get(msg['role'], f"[{msg['role']}]")
        pdf.set_font("Firefly", 'B', 11)
        draw_chinese_multicell(pdf, w, 7, f"{role_title}:")
        pdf.set_font("Firefly", '', 11)
        text_content = msg['content'].replace('**', '')
        draw_chinese_multicell(pdf, w, 7, text_content)
        pdf.ln(3)

    return bytes(pdf.output(dest="S"))
