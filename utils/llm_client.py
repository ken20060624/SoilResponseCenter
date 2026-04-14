import requests
import json
import logging
import os

# Configure basic logging for debugging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def call_local_llm(system_prompt, user_input):
    """
    呼叫本地 Ollama API
    請確保你已經在終端機執行了: ollama run llama3
    """
    ollama_host = os.environ.get("OLLAMA_HOST", "localhost")
    url = f"http://{ollama_host}:11434/api/generate"
    payload = {
        "model": "llama3",  # 或是你下載的其他模型名稱
        "prompt": f"System: {system_prompt}\n\nUser: {user_input}\n\nAssistant:",
        "stream": False,
        "options": {
            "temperature": 0.7
        }
    }
    
    try:
        response = requests.post(url, json=payload, timeout=120)
        if response.status_code != 200:
            err_msg = f"[Ollama Error] Status {response.status_code}: {response.text}"
            print(f"============================\n{err_msg}\n============================")
            logging.error(err_msg)
            return f"模型回應失敗 (Status: {response.status_code})"
            
        return response.json().get("response", "模型回應失敗 - 無法獲取 response 欄位")
    except requests.exceptions.ConnectionError as e:
        err_msg = f"[Ollama Connection Error] 無法連線至 localhost:11434. Exception: {str(e)}"
        print(f"============================\n{err_msg}\n============================")
        logging.error(err_msg, exc_info=True)
        return f"連接 Ollama 失敗 (ConnectionError)，請確認你的 Ollama 服務已經啟動 (ollama serve)。\n錯誤: {str(e)}"
    except requests.exceptions.ReadTimeout as e:
        err_msg = f"[Ollama Timeout Error] Ollama 運算超時. Exception: {str(e)}"
        print(f"============================\n{err_msg}\n============================")
        logging.error(err_msg, exc_info=True)
        return f"連接 Ollama 失敗 (Timeout)，模型計算超時。\n錯誤: {str(e)}"
    except Exception as e:
        err_msg = f"[Ollama Unexpected Error] Exception: {str(e)}"
        print(f"============================\n{err_msg}\n============================")
        logging.error(err_msg, exc_info=True)
        return f"連接 Ollama 發生未知錯誤: {str(e)}"