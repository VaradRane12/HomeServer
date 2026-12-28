"""Builds dashboards/home-servers.json. Re-run after editing, then:
   python3 build_dashboard.py && ./push_dashboard.sh"""
import json

P = {"type": "prometheus", "uid": "prometheus"}
L = {"type": "loki", "uid": "loki"}
H = 'host=~"$host"'
panels, y = [], 0
pid = 0

def nid():
    global pid; pid += 1; return pid

def row(title):
    global y
    panels.append({"type": "row", "title": title, "id": nid(), "collapsed": False,
                   "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}, "panels": []})
    y += 1

def t(expr, legend="", ref="A", instant=False, fmt=None, ds=P):
    d = {"refId": ref, "datasource": ds, "expr": expr, "legendFormat": legend}
    if instant: d["instant"], d["range"] = True, False
    if fmt: d["format"] = fmt
    return d

def panel(typ, title, x, w, h, targets, unit=None, ds=P, desc=None, **extra):
    p = {"type": typ, "title": title, "id": nid(), "datasource": ds,
         "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": targets,
         "fieldConfig": {"defaults": {}, "overrides": []}, "options": {}}
    if unit: p["fieldConfig"]["defaults"]["unit"] = unit
    if desc: p["description"] = desc
    for k, v in extra.items():
        if k == "defaults": p["fieldConfig"]["defaults"].update(v)
        elif k == "overrides": p["fieldConfig"]["overrides"] = v
        elif k == "options": p["options"].update(v)
        else: p[k] = v
    panels.append(p)
    return p

def thresholds(*steps):
    s = [{"color": steps[0], "value": None}]
    for i in range(1, len(steps), 2):
        s.append({"value": steps[i], "color": steps[i + 1]})
    return {"mode": "absolute", "steps": s}

def ts(title, x, w, h, targets, unit=None, stack=False, **kw):
    custom = {"lineWidth": 1, "fillOpacity": 15, "showPoints": "never", "spanNulls": True}
    if stack: custom["stacking"] = {"mode": "normal"}
    d = kw.pop("defaults", {}); d["custom"] = custom
    return panel("timeseries", title, x, w, h, targets, unit, defaults=d,
                 options={"legend": {"displayMode": "list", "placement": "bottom"},
                          "tooltip": {"mode": "multi", "sort": "desc"}}, **kw)

def stat(title, x, w, h, targets, unit=None, th=None, mappings=None, options=None, **kw):
    d = {"thresholds": th or thresholds("green"), "color": {"mode": "thresholds"}}
    if mappings: d["mappings"] = mappings
    o = {"colorMode": "background", "graphMode": "area", "textMode": "value_and_name",
         "reduceOptions": {"calcs": ["lastNotNull"]}, "justifyMode": "center"}
    o.update(options or {})
    return panel("stat", title, x, w, h, targets, unit, defaults=d, options=o, **kw)

def gauge(title, x, w, h, targets, th, unit="percent"):
    return panel("gauge", title, x, w, h, targets, unit,
                 defaults={"min": 0, "max": 100, "thresholds": th},
                 options={"reduceOptions": {"calcs": ["lastNotNull"]}, "showThresholdMarkers": True})

PCT = thresholds("green", 70, "orange", 90, "red")
TEMP = thresholds("green", 70, "orange", 85, "red")

# ---------------- Overview ----------------
row("Overview")
stat("Status", 0, 3, 5, [t(f'up{{job="node",{H}}}', "{{host}}", instant=True)],
     mappings=[{"type": "value", "options": {"0": {"text": "DOWN", "color": "red"},
                                             "1": {"text": "UP", "color": "green"}}}],
     th=thresholds("red", 1, "green"))
stat("Uptime", 3, 3, 5, [t(f'time() - node_boot_time_seconds{{{H}}}', "{{host}}", instant=True)],
     unit="dtdurations", th=thresholds("blue"))
gauge("CPU", 6, 4, 5, [t(f'100 * (1 - avg by (host) (rate(node_cpu_seconds_total{{mode="idle",{H}}}[$__rate_interval])))', "{{host}}")], PCT)
gauge("Memory", 10, 4, 5, [t(f'100 * (1 - node_memory_MemAvailable_bytes{{{H}}} / node_memory_MemTotal_bytes{{{H}}})', "{{host}}")], PCT)
gauge("System disk", 14, 4, 5, [t(f'100 * (1 - node_filesystem_avail_bytes{{mountpoint="/",{H}}} / node_filesystem_size_bytes{{mountpoint="/",{H}}})', "{{host}}")], PCT)
stat("CPU temp", 18, 3, 5, [t(f'max by (host) (node_hwmon_temp_celsius{{chip="platform_coretemp_0",{H}}})', "{{host}}")],
     unit="celsius", th=TEMP)
stat("Containers running", 21, 3, 5, [t(f'count by (host) (container_start_time_seconds{{name!="",{H}}})', "{{host}}", instant=True)],
     th=thresholds("blue"))
y += 5

# ---------------- System ----------------
row("CPU, memory, network")
ts("CPU usage", 0, 8, 8, [t(f'100 * (1 - avg by (host) (rate(node_cpu_seconds_total{{mode="idle",{H}}}[$__rate_interval])))', "{{host}}")],
   "percent", defaults={"min": 0, "max": 100})
ts("Memory used", 8, 8, 8, [t(f'node_memory_MemTotal_bytes{{{H}}} - node_memory_MemAvailable_bytes{{{H}}}', "{{host}} used"),
                            t(f'node_memory_MemTotal_bytes{{{H}}}', "{{host}} total", "B")], "bytes",
   overrides=[{"matcher": {"id": "byRegexp", "options": ".*total"},
               "properties": [{"id": "custom.lineStyle", "value": {"fill": "dash", "dash": [6, 4]}},
                              {"id": "custom.fillOpacity", "value": 0}]}])
ts("Temperatures", 16, 8, 8, [t(f'max by (host) (node_hwmon_temp_celsius{{chip="platform_coretemp_0",{H}}})', "{{host}} CPU"),
                              t(f'max by (host, device) (smartctl_device_temperature{{temperature_type="current",{H}}})', "{{host}} {{device}}", "B"),
                              t(f'nvidia_smi_temperature_gpu{{{H}}}', "{{host}} GPU", "C")], "celsius")
y += 8
NET = 'device!~"lo|veth.*|docker.*|br-.*|tailscale.*"'
ts("Network (LAN)", 0, 8, 8, [t(f'sum by (host) (rate(node_network_receive_bytes_total{{{NET},{H}}}[$__rate_interval]))', "{{host}} in"),
                              t(f'-sum by (host) (rate(node_network_transmit_bytes_total{{{NET},{H}}}[$__rate_interval]))', "{{host}} out", "B")],
   "Bps", desc="Below zero is upload.")
ts("Disk read / write", 8, 8, 8, [t(f'sum by (host, device) (rate(node_disk_read_bytes_total{{device=~"sd.|nvme.n.",{H}}}[$__rate_interval]))', "{{host}} {{device}} read"),
                                  t(f'-sum by (host, device) (rate(node_disk_written_bytes_total{{device=~"sd.|nvme.n.",{H}}}[$__rate_interval]))', "{{host}} {{device}} write", "B")],
   "Bps", desc="Below zero is writes.")
ts("Load (1 min) per CPU core", 16, 8, 8, [t(f'max by (host) (node_load1{{{H}}}) / count by (host) (node_cpu_seconds_total{{mode="idle",{H}}})', "{{host}}")],
   "percentunit", desc="Above 100% means processes are waiting for CPU.")
y += 8

# ---------------- Drives ----------------
row("Drives")
JOIN = ' * on (host, device) group_left (model_name) smartctl_device'
smart = panel("table", "Drive health (SMART)", 0, 16, 7, [
    t(f'max by (host, device) (smartctl_device_smart_status{{{H}}}){JOIN}', ref="A", instant=True, fmt="table"),
    t(f'max by (host, device) (smartctl_device_temperature{{temperature_type="current",{H}}}){JOIN}', ref="B", instant=True, fmt="table"),
    t(f'max by (host, device) (smartctl_device_power_on_seconds{{{H}}}){JOIN}', ref="C", instant=True, fmt="table"),
    t(f'(100 - max by (host, device) (smartctl_device_percentage_used{{{H}}})){JOIN}', ref="D", instant=True, fmt="table"),
    t(f'max by (host, device) (smartctl_device_attribute{{attribute_name="Reallocated_Sector_Ct",attribute_value_type="raw",{H}}}){JOIN}', ref="E", instant=True, fmt="table"),
    t(f'max by (host, device) (smartctl_device_attribute{{attribute_name=~"Current_Pending_Sector|Offline_Uncorrectable",attribute_value_type="raw",{H}}}){JOIN}', ref="F", instant=True, fmt="table"),
    t(f'max by (host, device) (smartctl_device_media_errors{{{H}}}){JOIN}', ref="G", instant=True, fmt="table"),
    t(f'max by (host, device) (smartctl_device_power_cycle_count{{{H}}}){JOIN}', ref="H", instant=True, fmt="table"),
], desc="Life left is only reported by SSDs/NVMe. For hard drives, watch Bad sectors and Pending sectors: anything above 0 that keeps growing means the drive is failing.",
   transformations=[
    {"id": "merge", "options": {}},
    {"id": "organize", "options": {
        "excludeByName": {"Time": True},
        "indexByName": {"host": 0, "device": 1, "model_name": 2, "Value #A": 3, "Value #D": 4, "Value #B": 5,
                        "Value #C": 6, "Value #E": 7, "Value #F": 8, "Value #G": 9, "Value #H": 10},
        "renameByName": {"host": "Host", "device": "Drive", "model_name": "Model", "Value #A": "Health",
                         "Value #B": "Temp", "Value #C": "Powered on", "Value #D": "Life left",
                         "Value #E": "Bad sectors", "Value #F": "Pending sectors", "Value #G": "Media errors",
                         "Value #H": "Power cycles"}}}],
   options={"cellHeight": "sm", "showHeader": True},
   defaults={"custom": {"align": "auto", "cellOptions": {"type": "auto"}}, "noValue": "–"},
   overrides=[
    {"matcher": {"id": "byName", "options": "Health"}, "properties": [
        {"id": "mappings", "value": [{"type": "value", "options": {"1": {"text": "PASSED", "color": "green"},
                                                                  "0": {"text": "FAILING", "color": "red"}}}]},
        {"id": "custom.cellOptions", "value": {"type": "color-background"}}]},
    {"matcher": {"id": "byName", "options": "Temp"}, "properties": [
        {"id": "unit", "value": "celsius"}, {"id": "thresholds", "value": thresholds("green", 50, "orange", 60, "red")},
        {"id": "custom.cellOptions", "value": {"type": "color-text"}}]},
    {"matcher": {"id": "byName", "options": "Powered on"}, "properties": [{"id": "unit", "value": "dtdurations"}]},
    {"matcher": {"id": "byName", "options": "Life left"}, "properties": [
        {"id": "unit", "value": "percent"}, {"id": "min", "value": 0}, {"id": "max", "value": 100},
        {"id": "thresholds", "value": thresholds("red", 20, "orange", 50, "green")},
        {"id": "custom.cellOptions", "value": {"type": "gauge", "mode": "basic"}}]},
    *[{"matcher": {"id": "byName", "options": n}, "properties": [
        {"id": "thresholds", "value": thresholds("green", 1, "red")},
        {"id": "custom.cellOptions", "value": {"type": "color-text"}}]}
      for n in ("Bad sectors", "Pending sectors", "Media errors")],
   ])
FS = f'fstype=~"ext4|xfs|btrfs|zfs",mountpoint!~"/boot.*",{H}'
panel("bargauge", "Disk space used", 16, 8, 7,
      [t(f'100 * (1 - node_filesystem_avail_bytes{{{FS}}} / node_filesystem_size_bytes{{{FS}}})', "{{host}} {{mountpoint}}", instant=True)],
      "percent", defaults={"min": 0, "max": 100, "thresholds": PCT},
      options={"displayMode": "gradient", "orientation": "horizontal", "showUnfilled": True,
               "reduceOptions": {"calcs": ["lastNotNull"]}, "valueMode": "color", "namePlacement": "top"})
y += 7
panel("table", "Free space", 16, 8, 4,
      [t(f'node_filesystem_avail_bytes{{{FS}}}', ref="A", instant=True, fmt="table"),
       t(f'node_filesystem_size_bytes{{{FS}}}', ref="B", instant=True, fmt="table")],
      "bytes", transformations=[{"id": "merge", "options": {}},
          {"id": "organize", "options": {"includeByName": {"host": True, "mountpoint": True, "Value #A": True, "Value #B": True},
                                         "renameByName": {"host": "Host", "mountpoint": "Mount", "Value #A": "Free", "Value #B": "Size"}}}],
      options={"cellHeight": "sm"})
ts("Drive temperature", 0, 16, 4, [t(f'max by (host, device) (smartctl_device_temperature{{temperature_type="current",{H}}})', "{{host}} {{device}}")], "celsius")
y += 4

# ---------------- GPU ----------------
row("GPU (homeserver2, RTX 3050)")
G = 'host=~"$host"'
gauge("GPU load", 0, 4, 6, [t(f'100 * nvidia_smi_utilization_gpu_ratio{{{G}}}', "{{host}}")], PCT)
gauge("VRAM used", 4, 4, 6, [t(f'100 * nvidia_smi_memory_used_bytes{{{G}}} / nvidia_smi_memory_total_bytes{{{G}}}', "{{host}}")], PCT)
stat("GPU temp", 8, 3, 3, [t(f'nvidia_smi_temperature_gpu{{{G}}}', "{{host}}")], "celsius", TEMP,
     options={"textMode": "value"})
stat("GPU power", 8, 3, 3, [t(f'nvidia_smi_power_draw_watts{{{G}}}', "{{host}}")], "watt", thresholds("blue"),
     options={"textMode": "value"})
panels[-1]["gridPos"]["y"] = y + 3
ts("GPU load and VRAM", 11, 13, 6, [t(f'100 * nvidia_smi_utilization_gpu_ratio{{{G}}}', "GPU load"),
                                    t(f'100 * nvidia_smi_memory_used_bytes{{{G}}} / nvidia_smi_memory_total_bytes{{{G}}}', "VRAM used", "B")],
   "percent", defaults={"min": 0, "max": 100},
   desc="VRAM is shared by Immich ML (~1.2 GB) and Ollama (the yarn_it estimator model).")
y += 6

# ---------------- Containers ----------------
row("Containers")
C = f'name!="",{H}'
# one table per server, side by side; busiest containers (CPU, then RAM) on top
for i, (hname, label) in enumerate([("homeserver", "homeserver"), ("homeserver2", "homeserver2 (3050)")]):
    CH = f'name!="",host="{hname}"'
    panel("table", f"Containers on {label}", i * 12, 12, 14, [
        t(f'max by (name, image) (time() - container_start_time_seconds{{{CH}}})', ref="A", instant=True, fmt="table"),
        t(f'sum by (name, image) (rate(container_cpu_usage_seconds_total{{{CH}}}[2m])) * 100', ref="B", instant=True, fmt="table"),
        t(f'sum by (name, image) (container_memory_working_set_bytes{{{CH}}})', ref="C", instant=True, fmt="table"),
        t(f'sum by (name, image) (rate(container_network_receive_bytes_total{{{CH}}}[2m]) + rate(container_network_transmit_bytes_total{{{CH}}}[2m]))', ref="D", instant=True, fmt="table"),
    ], desc="Sorted by CPU, then memory. CPU 100% = one full core. Click a column header to sort differently; hover a name to see its image.",
       transformations=[{"id": "merge", "options": {}},
           {"id": "organize", "options": {"excludeByName": {"Time": True, "image": True},
                "indexByName": {"name": 0, "Value #B": 1, "Value #C": 2, "Value #D": 3, "Value #A": 4},
                "renameByName": {"name": "Container", "Value #A": "Up for",
                                 "Value #B": "CPU", "Value #C": "Memory", "Value #D": "Network"}}},
           {"id": "sortBy", "options": {"sort": [{"field": "CPU", "desc": True}, {"field": "Memory", "desc": True}]}}],
       options={"cellHeight": "sm", "showHeader": True, "sortBy": [{"displayName": "CPU", "desc": True}]},
       overrides=[
        {"matcher": {"id": "byName", "options": "Up for"}, "properties": [{"id": "unit", "value": "dtdurations"}, {"id": "custom.width", "value": 110}]},
        {"matcher": {"id": "byName", "options": "CPU"}, "properties": [
            {"id": "unit", "value": "percent"}, {"id": "decimals", "value": 1}, {"id": "custom.width", "value": 80},
            {"id": "thresholds", "value": thresholds("green", 50, "orange", 100, "red")},
            {"id": "custom.cellOptions", "value": {"type": "color-text"}}]},
        {"matcher": {"id": "byName", "options": "Memory"}, "properties": [
            {"id": "unit", "value": "bytes"}, {"id": "custom.width", "value": 200},
            {"id": "custom.cellOptions", "value": {"type": "gauge", "mode": "lcd", "valueDisplayMode": "text"}},
            {"id": "max", "value": 3e9}, {"id": "thresholds", "value": thresholds("green", 1.5e9, "orange", 2.5e9, "red")}]},
        {"matcher": {"id": "byName", "options": "Network"}, "properties": [{"id": "unit", "value": "Bps"}, {"id": "custom.width", "value": 100}]},
       ])
y += 14
ts("Container CPU (top 10)", 0, 12, 8, [t(f'topk(10, sum by (host, name) (rate(container_cpu_usage_seconds_total{{{C}}}[$__rate_interval])) * 100)', "{{name}} ({{host}})")],
   "percent")
ts("Container memory (top 10)", 12, 12, 8, [t(f'topk(10, sum by (host, name) (container_memory_working_set_bytes{{{C}}}))', "{{name}} ({{host}})")],
   "bytes")
y += 8

# ---------------- Logs ----------------
row("Logs")
LS = '{source="docker", host=~"$host", container=~"$container"}'
ts("Log lines per container", 0, 12, 7, [t(f'sum by (host, container) (count_over_time({LS} [$__auto]))', "{{container}} ({{host}})", ds=L)],
   "short", ds=L, stack=True, defaults={"custom": {}}, )
panels[-1]["fieldConfig"]["defaults"]["custom"].update({"drawStyle": "bars", "fillOpacity": 70})
ERR = '|~ "(?i)(error|exception|fatal|panic|traceback|failed)" !~ "(?i)level=(info|debug)"'
ts("Errors per container", 12, 12, 7, [t(f'sum by (host, container) (count_over_time({LS} {ERR} [$__auto]))', "{{container}} ({{host}})", ds=L)],
   "short", ds=L, stack=True)
panels[-1]["fieldConfig"]["defaults"]["custom"].update({"drawStyle": "bars", "fillOpacity": 70})
y += 7
LOGOPT = {"showTime": True, "wrapLogMessage": True, "sortOrder": "Descending", "enableLogDetails": True,
          "prettifyLogMessage": False, "dedupStrategy": "none", "showCommonLabels": False, "showLabels": False}
panel("logs", "Errors", 0, 24, 10, [t(f'{LS} {ERR}', ds=L)], ds=L, options=LOGOPT,
      desc="Lines mentioning error/exception/fatal/panic/traceback/failed. Pick a container at the top to narrow it down.")
y += 10
panel("logs", "Container logs (use the Container and Search boxes at the top)", 0, 24, 14,
      [t(LS + ' |~ "(?i)$search"', ds=L)], ds=L, options=LOGOPT)
y += 14
panel("logs", "System logs (journald)", 0, 24, 10,
      [t('{host=~"$host", source="journal"} |~ "(?i)$search"', ds=L)], ds=L, options=LOGOPT,
      desc="SSH logins, kernel, systemd services, docker daemon and so on.")
y += 10

dash = {
    "uid": "home-servers-overview", "title": "Home servers", "tags": ["servers", "docker"],
    "timezone": "browser", "refresh": "30s", "time": {"from": "now-6h", "to": "now"},
    "schemaVersion": 41, "graphTooltip": 1,
    "templating": {"list": [
        {"name": "host", "label": "Server", "type": "query", "datasource": P,
         "query": {"qryType": 1, "query": 'label_values(up{job="node"}, host)', "refId": "v"},
         "definition": 'label_values(up{job="node"}, host)', "refresh": 2,
         "multi": True, "includeAll": True, "current": {"text": "All", "value": "$__all"}},
        {"name": "container", "label": "Container", "type": "query", "datasource": L,
         "query": {"type": 1, "label": "container", "stream": '{source="docker", host=~"$host"}', "refId": "c"},
         "refresh": 2, "multi": True, "includeAll": True, "allValue": ".*",
         "current": {"text": "All", "value": "$__all"}, "sort": 1},
        {"name": "search", "label": "Search logs", "type": "textbox", "query": "", "current": {"text": "", "value": ""}},
    ]},
    "links": [{"title": "Prometheus targets", "type": "link", "url": "http://192.168.0.107:9090/targets", "targetBlank": True}],
    "panels": panels,
}
open("dashboards/home-servers.json", "w").write(json.dumps(dash, indent=2))
print(len(panels), "panels")
