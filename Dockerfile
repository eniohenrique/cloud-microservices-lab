FROM python:3.12-slim
WORKDIR /app
COPY service.py .
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["python", "service.py"]
CMD ["catalog"]
