import psutil
import platform
import time
from datetime import datetime
from typing import Dict, Any, List

def bytes_to_gb(b: int) -> float:
    return round(b / (1024 ** 3), 2)

def get_uptime_str(boot_time_ts: float) -> str:
    uptime_secs = int(time.time() - boot_time_ts)
    hours = uptime_secs // 3600
    minutes = (uptime_secs % 3600) // 60
    return f"{hours}h {minutes}m"

def get_system_metrics() -> Dict[str, Any]:
    # CPU
    cpu_percent = psutil.cpu_percent(interval=None)
    cpu_cores_percent = psutil.cpu_percent(percpu=True, interval=None)
    cpu_count_logical = psutil.cpu_count(logical=True) or 0
    cpu_count_physical = psutil.cpu_count(logical=False) or 0
    cpu_freq = psutil.cpu_freq()
    current_freq_ghz = round(cpu_freq.current / 1000, 2) if cpu_freq else 0.0

    # Memory
    mem = psutil.virtual_memory()
    total_ram_gb = bytes_to_gb(mem.total)
    used_ram_gb = bytes_to_gb(mem.used)
    free_ram_gb = bytes_to_gb(mem.available)
    ram_percent = mem.percent

    # Battery
    battery_sensor = psutil.sensors_battery()
    if battery_sensor:
        battery_percent = battery_sensor.percent
        battery_plugged = battery_sensor.power_plugged
        battery_secs_left = battery_sensor.secsleft if battery_sensor.secsleft > 0 else None
    else:
        battery_percent = 100
        battery_plugged = True
        battery_secs_left = None

    # Disks / Storage
    disks: List[Dict[str, Any]] = []
    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            disks.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "fstype": partition.fstype,
                "total_gb": bytes_to_gb(usage.total),
                "used_gb": bytes_to_gb(usage.used),
                "free_gb": bytes_to_gb(usage.free),
                "percent": usage.percent
            })
        except (PermissionError, OSError):
            continue

    # Computer Info
    boot_time = psutil.boot_time()
    boot_datetime_str = datetime.fromtimestamp(boot_time).strftime("%Y-%m-%d %H:%M:%S")
    uptime = get_uptime_str(boot_time)

    # Health verdict calculation
    if cpu_percent > 85:
        verdict = "WARNING: HIGH CPU CONSUMPTION"
        verdict_color = "warning"
    elif ram_percent > 90:
        verdict = "WARNING: SYSTEM MEMORY NEAR CAPACITY"
        verdict_color = "warning"
    elif battery_percent < 20 and not battery_plugged:
        verdict = "CRITICAL: BATTERY LEVEL LOW"
        verdict_color = "danger"
    else:
        verdict = "ALL SYSTEMS NOMINAL"
        verdict_color = "nominal"

    return {
        "cpu": {
            "percent": cpu_percent,
            "cores": cpu_cores_percent,
            "logical_cores": cpu_count_logical,
            "physical_cores": cpu_count_physical,
            "frequency_ghz": current_freq_ghz
        },
        "memory": {
            "percent": ram_percent,
            "total_gb": total_ram_gb,
            "used_gb": used_ram_gb,
            "free_gb": free_ram_gb
        },
        "battery": {
            "percent": battery_percent,
            "plugged": battery_plugged,
            "has_battery": battery_sensor is not None,
            "secs_left": battery_secs_left
        },
        "storage": disks,
        "computer_info": {
            "os": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "processor": platform.processor(),
            "hostname": platform.node(),
            "boot_time": boot_datetime_str,
            "uptime": uptime,
            "python_version": platform.python_version()
        },
        "status": {
            "verdict": verdict,
            "status_code": verdict_color,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }
    }
