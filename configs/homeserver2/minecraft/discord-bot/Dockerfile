FROM python:3.12-alpine
RUN pip install --no-cache-dir "discord.py==2.6.4"
COPY bot.py /app/bot.py
CMD ["python3", "-u", "/app/bot.py"]
