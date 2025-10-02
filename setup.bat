@echo off
echo 🎬 AI Video Generator - Quick Setup
echo ================================

echo.
echo 📦 Installing Python dependencies...
pip install -r requirements.txt

echo.
echo ⚙️ Setting up configuration...
if not exist .env (
    copy .env.template .env
    echo ✅ Created .env file - please edit it with your API keys
) else (
    echo ℹ️ .env file already exists
)

echo.
echo 🧪 Running demo tests...
python demo.py

echo.
echo 🚀 Setup complete! 
echo.
echo Next steps:
echo 1. Edit .env file with your API keys
echo 2. Run: python main.py --ui
echo 3. Or run: python main.py --estimate
echo.
pause