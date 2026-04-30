import os
import re
import platform
import socket
import psutil
import subprocess
import time

from api import processar_diagnostico

# =========================
# PEGAR INFO (WMIC)
# =========================
def pegar_info(cmd):
    try:
        r = subprocess.check_output(cmd, shell=True).decode(errors="ignore")
        linhas = r.strip().split("\n")
        if len(linhas) >= 2:
            return linhas[1].strip()
        return r.strip()
    except:
        return "Desconhecido"

# =========================
# SAUDE BATERIA
# =========================
def saude_bateria():
    try:
        caminho = os.path.join(os.getenv("TEMP"), "battery_report.html")
        os.system(f'powercfg /batteryreport /output "{caminho}" > nul')

        with open(caminho, "r", encoding="utf-8", errors="ignore") as f:
            html = f.read()

        design = re.search(r"DESIGN CAPACITY.*?>([\d,\.]+)", html, re.S | re.I)
        full = re.search(r"FULL CHARGE CAPACITY.*?>([\d,\.]+)", html, re.S | re.I)

        if design and full:
            design_cap = int(design.group(1).replace(",", "").replace(".", ""))
            full_cap = int(full.group(1).replace(",", "").replace(".", ""))

            if design_cap > 0:
                return round((full_cap / design_cap) * 100, 1)
    except:
        pass

    return None

# =========================
# TEMPO DE ATIVIDADE
# =========================
def tempo_atividade():
    try:
        boot = psutil.boot_time()
        agora = time.time()
        total = int(agora - boot)

        dias = total // 86400
        horas = (total % 86400) // 3600
        minutos = (total % 3600) // 60

        return f"{dias}d {horas}h {minutos}min"
    except:
        return "Desconhecido"

# =========================
# COLETAR DADOS COMPLETO
# =========================
def coletar_dados():
    bateria = psutil.sensors_battery()

    return {
        "hostname": socket.gethostname(),
        "sistema": platform.system(),
        "versao_windows": platform.version(),
        "fabricante": pegar_info("wmic computersystem get manufacturer"),
        "modelo": pegar_info("wmic computersystem get model"),
        "serial": pegar_info("wmic bios get serialnumber"),
        "cpu": psutil.cpu_percent(interval=1),
        "ram": psutil.virtual_memory().percent,
        "disco": psutil.disk_usage("C:\\").percent,
        "bateria_percent": bateria.percent if bateria else None,
        "carregando": bateria.power_plugged if bateria else None,
        "saude_bateria": saude_bateria(),
        "uptime": tempo_atividade()
    }

# =========================
# DIAGNOSTICO DIRETO
# =========================
def enviar_dados(dados):
    try:
        return processar_diagnostico(dados)
    except:
        return {
            "status": "erro",
            "total_problemas": 1,
            "problemas": [{"nome": "Falha no diagnóstico"}],
            "recomendacoes": []
        }