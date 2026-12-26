FROM python:3.12-slim

WORKDIR /app
COPY host/app.py host/page.py host/latest.json ./
ENV PORT=8080
EXPOSE 8080
CMD ["python", "app.py"]
