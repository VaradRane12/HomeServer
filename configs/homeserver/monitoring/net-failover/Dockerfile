FROM python:3.12-alpine
RUN apk add --no-cache networkmanager-cli iputils-ping
COPY net_failover.py /app/net_failover.py
CMD ["python3", "-u", "/app/net_failover.py"]
