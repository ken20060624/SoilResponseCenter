## Docker 一鍵部署說明 (One-Click Deployment)

本專案支援 Docker 容器化一鍵部署，能大幅簡化環境安裝流程。請依照下方步驟啟動服務：

#### **前提要件 (Prerequisites)**
- 請確保本機已安裝 [Docker](https://www.docker.com/products/docker-desktop/) 與 Docker Compose。
- 請確認本機的 Ollama 服務已啟動（若使用本地模型），並允許容器進行存取（預設連線至 `http://host.docker.internal:11434`）。

#### **部署步驟 (Deployment Steps)**
1. **開啟終端機**並進入專案目錄 (`/SoilResponseCenter`)。
2. **建置與啟動容器**：在終端機中執行以下一鍵部署指令：
   ```bash
   docker-compose up -d --build
   ```
   > 💡 **提示**：`-d` 參數表示在背景執行，不會佔用目前的終端機視窗；`--build` 確保套用最新的更動。

3. **存取系統**：當映像檔建置並啟動完成後，開啟瀏覽器並前往：
   ```text
   http://localhost:8501
   ```

#### **停止服務 (Stop System)**
若要關閉並移除系統容器，請執行：
```bash
docker-compose down
```

> ⚠️ **注意**：如果系統推演速度較為緩慢，請確保您的主機保留足夠的可執行記憶體 (RAM) 供 LLM 運行。
