FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./
COPY cmds ./cmds
VOLUME ["/app/data"]
ENV STATE_PATH=/app/data/state.db

CMD ["python", "bot.py"]
