# journalctl (from systemd) must be as new as the hosts' to read their journals
FROM ubuntu:26.04
RUN apt-get update && apt-get install -y --no-install-recommends python3 openssh-client systemd tzdata \
    && rm -rf /var/lib/apt/lists/*
COPY daily_summary.py /app/daily_summary.py
CMD ["python3", "-u", "/app/daily_summary.py", "--daily-at", "08:00"]
