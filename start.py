import asyncio
import subprocess
import sys
import os

async def run_bot():
    """Запускает Telegram бота"""
    from bot import main
    await main()

def run_api():
    """Запускает FastAPI сервер"""
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)))

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "both"
    
    if mode == "bot":
        asyncio.run(run_bot())
    elif mode == "api":
        run_api()
    else:
        # Запускаем оба в разных процессах (для Railway)
        bot_proc = subprocess.Popen([sys.executable, "bot.py"])
        api_proc = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "api:app",
            "--host", "0.0.0.0",
            "--port", os.getenv("PORT", "8000")
        ])
        
        try:
            bot_proc.wait()
            api_proc.wait()
        except KeyboardInterrupt:
            bot_proc.terminate()
            api_proc.terminate()
