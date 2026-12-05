FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN python scripts/build.py
ENV PORT=8000
EXPOSE 8000
CMD ["python", "-m", "agent.server"]

