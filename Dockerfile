FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

ENV PYTHONUNBUFFERED=1
ENV PORT=8000

CMD ["uvicorn", "ai_agent.api:app", "--host", "0.0.0.0", "--port", "8000"]

