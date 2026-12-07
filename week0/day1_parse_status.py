raw = "  WEB-01 , 10.0.4.17 , 8080 , 87.456 , true  "

CPU_CRIT_THRESHOLD = 85.0

hostname, ip, port, cpu, healthy = [x.strip() for x in raw.split(",")]

hostname = hostname.lower()
port = int(port)
cpu = float(cpu)
healthy = healthy.lower() in {"true", "yes", "1"}

status = "CRITICAL" if cpu > CPU_CRIT_THRESHOLD else "OK"
endpoint = f"{ip}:{port}"

print(
    f"[{status:<8}] "
    f"{hostname:<12} "
    f"{endpoint:<21} "
    f"cpu={cpu:5.1f}% "
    f"healthy={healthy}"
)

for v in (hostname, ip, port, cpu, healthy):
    print(type(v).__name__, v)
