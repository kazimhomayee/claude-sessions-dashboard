FROM python:3.12-alpine
WORKDIR /app
COPY app.py .
EXPOSE 8765
CMD ["python", "-u", "app.py"]
