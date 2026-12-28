FROM python:3.12-alpine
RUN apk add --no-cache dbus
COPY power_guard.py /app/power_guard.py
CMD ["python3", "-u", "/app/power_guard.py"]
