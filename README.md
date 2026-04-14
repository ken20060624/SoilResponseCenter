# 🛡️ 土壤污染緊急應變指揮系統 (Soil Response Center)

本專案是一個基於 **OpenClaw Agentic Framework** 與 **本地端 Llama 3** 的決策支援系統。透過多智能體（Multi-Agent）協調，模擬地質、毒理、財務與法律專家的研商過程，產出專業的土壤污染應變計畫。

## ✨ 核心特色
- **Agentic Workflow**: 使用 OpenClaw 實現決策循環（Agentic Loop），支持指揮官介入調整方案。
- **本地化隱私**: 整合 Ollama 運行 Llama 3 模型，確保敏感環境數據不外洩至雲端。
- **動態決策面板**: 實時連動預算估算、擴散面積預測與法規風險指標。
- **容器化部署**: 支援 Docker 一鍵啟動，實現開發與運行環境的一致性。

## 🛠️ 技術棧
- **語言**: Python 3.12
- **框架**: Streamlit, OpenClaw
- **模型**: Llama 3 (via Ollama)
- **部署**: Docker / Docker Compose

## 🚀 快速啟動
請參考專案內的 `User_Manual.md` 進行 Docker 一鍵部署。

---
*Developed by Guo Junteng - 2026*