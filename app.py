import customtkinter as ctk
from threading import Thread
from multiprocessing import freeze_support
import time
import subprocess
import re

from agente import coletar_dados, enviar_dados

try:
    import speedtest
    SPEEDTEST_OK = True
except:
    SPEEDTEST_OK = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

dados_atuais = {}
ui = {}
telas = {}

# =========================
# UTIL
# =========================
def copiar_texto(texto):
    try:
        app = ui["app"]
        app.clipboard_clear()
        app.clipboard_append(texto)
        app.update()
    except:
        pass

def abrir_site():
    fab = dados_atuais.get("fabricante", "").lower()

    mapa = {
        "dell": "https://www.dell.com/support/home",
        "lenovo": "https://support.lenovo.com",
        "hp": "https://support.hp.com",
        "asus": "https://www.asus.com/support/",
        "acer": "https://www.acer.com/support",
        "samsung": "https://www.samsung.com/br/support/"
    }

    url = "https://www.google.com/search?q=drivers+notebook"

    for k, v in mapa.items():
        if k in fab:
            url = v

    subprocess.Popen(["start", url], shell=True)

def esconder_telas():
    for tela in telas.values():
        tela.pack_forget()

def mostrar_tela(nome):
    esconder_telas()
    telas[nome].pack(fill="both", expand=True, padx=10, pady=10)

def set_status_rede(texto, cor="#cccccc"):
    ui["rede_status"].configure(text=texto, text_color=cor)

def card(parent, titulo):
    box = ctk.CTkFrame(
        parent,
        corner_radius=18,
        fg_color="#0c120d",
        border_width=1,
        border_color="#17331f"
    )

    ctk.CTkLabel(
        box,
        text=titulo,
        font=("Consolas", 18, "bold"),
        text_color="#eaffef"
    ).pack(anchor="w", padx=18, pady=(14, 8))

    body = ctk.CTkFrame(box, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=18, pady=(0, 18))
    body.pack_propagate(False)
    return box, body

def linha_info(parent, titulo, key, copiar=False):
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.pack(fill="x", pady=6)

    ctk.CTkLabel(
        row,
        text=titulo,
        width=120,
        anchor="w",
        text_color="#87a08c",
        font=("Consolas", 15)
    ).pack(side="left", padx=(0, 10))

    ui[key] = ctk.CTkLabel(
        row,
        text="...",
        text_color="white",
        font=("Consolas", 14, "bold"),
        anchor="e",
        justify="right"
    )
    ui[key].pack(side="left", fill="x", expand=True)

    if copiar:
        btn = ctk.CTkButton(row, text="Copiar", width=80, height=28)
        btn.pack(side="right", padx=(8, 0))
        ui[f"copy_{key}"] = btn

# =========================
# REDE - FUNÇÕES
# =========================
def executar_comando(cmd):
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            shell=True,
            encoding="utf-8",
            errors="ignore"
        )
        return r.stdout.strip()
    except Exception as e:
        return f"Erro: {e}"

def obter_ip_gateway():
    saida = executar_comando("ipconfig")
    ip = None
    gateway = None

    ips = re.findall(r"IPv4.*?:\s*([\d\.]+)", saida)
    gws = re.findall(r"Gateway Padr[aã]o.*?:\s*([\d\.]+)", saida)

    if ips:
        for i in ips:
            if i and not i.startswith("169.254"):
                ip = i
                break

    if gws:
        for g in gws:
            if g:
                gateway = g
                break

    return ip, gateway

def obter_conexao():
    ps = executar_comando(
        'powershell -Command "Get-NetAdapter | Where-Object {$_.Status -eq \'Up\'} | Select-Object Name, InterfaceDescription | Format-Table -HideTableHeaders"'
    )

    wifi_info = executar_comando("netsh wlan show interfaces")

    tipo = "Desconectado"
    ssid = "--"
    interface_nome = "--"

    linhas = [l.strip() for l in ps.splitlines() if l.strip()]

    if linhas:
        interface_nome = linhas[0]

        texto_baixo = interface_nome.lower()

        if "wi-fi" in texto_baixo or "wireless" in texto_baixo or "wlan" in texto_baixo:
            tipo = "Wi-Fi"
            m = re.search(r"\sSSID\s+:\s(.+)", wifi_info)
            if m:
                ssid = m.group(1).strip()
        elif "ethernet" in texto_baixo:
            tipo = "Cabo"
        else:
            if "SSID" in wifi_info and "State" in wifi_info:
                tipo = "Wi-Fi"
                m = re.search(r"\sSSID\s+:\s(.+)", wifi_info)
                if m:
                    ssid = m.group(1).strip()
            else:
                tipo = "Cabo"

    return tipo, ssid, interface_nome

def testar_ping_host(host="8.8.8.8", quantidade=10):
    saida = executar_comando(f"ping {host} -n {quantidade}")

    tempos = re.findall(r"tempo[=<]\s*(\d+)ms", saida, re.IGNORECASE)
    perda = re.search(r"(\d+)%\s*de perda", saida, re.IGNORECASE)
    media = re.search(r"M[ée]dia = (\d+)ms", saida, re.IGNORECASE)

    lista_tempos = [int(t) for t in tempos] if tempos else []
    perda_pct = int(perda.group(1)) if perda else 100
    media_ms = int(media.group(1)) if media else (sum(lista_tempos) // len(lista_tempos) if lista_tempos else None)

    status = "Sem resposta"
    cor = "#ff4d4d"

    if media_ms is not None:
        if perda_pct == 0 and media_ms <= 20:
            status = "Excelente"
            cor = "#2bff6a"
        elif perda_pct <= 2 and media_ms <= 60:
            status = "Boa"
            cor = "#8fff66"
        elif perda_pct <= 5 and media_ms <= 100:
            status = "Regular"
            cor = "#ffd24d"
        else:
            status = "Ruim"
            cor = "#ff4d4d"

    return {
        "media_ms": media_ms,
        "perda_pct": perda_pct,
        "status": status,
        "cor": cor
    }

def testar_speed():
    if not SPEEDTEST_OK:
        return {
            "download": None,
            "upload": None,
            "ping": None,
            "erro": "speedtest-cli não instalado"
        }

    try:
        st = speedtest.Speedtest()
        st.get_best_server()
        download = st.download() / 1_000_000
        upload = st.upload() / 1_000_000
        ping = st.results.ping

        return {
            "download": round(download, 2),
            "upload": round(upload, 2),
            "ping": round(ping, 2),
            "erro": None
        }
    except Exception as e:
        return {
            "download": None,
            "upload": None,
            "ping": None,
            "erro": str(e)
        }

def resetar_rede():
    try:
        set_status_rede("Executando reset de rede...", "#ffd24d")
        subprocess.Popen("ipconfig /flushdns", shell=True)
        subprocess.Popen("netsh winsock reset", shell=True)
        subprocess.Popen("netsh int ip reset", shell=True)
        set_status_rede("Comandos de reset executados", "#2bff6a")
    except Exception as e:
        set_status_rede(f"Erro no reset: {e}", "#ff4d4d")

def abrir_config_rede():
    subprocess.Popen("start ms-settings:network", shell=True)

def definir_status_final(tipo, ip, gateway, ping, speed):
    status = "SEM CONEXÃO"
    cor = "#ff4d4d"

    if tipo != "Desconectado" and ip and gateway:
        status = "CONECTADO"
        cor = "#2bff6a"

        if ping["perda_pct"] > 5:
            status = "INSTÁVEL"
            cor = "#ffd24d"

        if ping["media_ms"] is not None and ping["media_ms"] > 100:
            status = "LENTO"
            cor = "#ffd24d"

        if speed.get("download") is not None and speed["download"] < 10:
            status = "LENTO"
            cor = "#ffd24d"

    return status, cor

def executar_testes_rede():
    def tarefa():
        try:
            ui["app"].after(0, lambda: set_status_rede("Iniciando teste de rede...", "#ffd24d"))
            ui["app"].after(0, lambda: ui["rede_progress"].set(0.1))

            tipo, ssid, interface_nome = obter_conexao()
            ip, gateway = obter_ip_gateway()

            ui["app"].after(0, lambda: ui["rede_tipo"].configure(text=tipo))
            ui["app"].after(0, lambda: ui["rede_interface"].configure(text=interface_nome))
            ui["app"].after(0, lambda: ui["rede_ssid"].configure(text=ssid))
            ui["app"].after(0, lambda: ui["rede_ip"].configure(text=ip or "--"))
            ui["app"].after(0, lambda: ui["rede_gateway"].configure(text=gateway or "--"))

            ui["app"].after(0, lambda: ui["rede_progress"].set(0.4))
            ui["app"].after(0, lambda: set_status_rede("Testando latência e perda...", "#ffd24d"))

            ping = testar_ping_host("8.8.8.8", 10)

            ui["app"].after(0, lambda: ui["rede_ping"].configure(
                text=f"{ping['media_ms']} ms" if ping["media_ms"] is not None else "--"
            ))
            ui["app"].after(0, lambda: ui["rede_perda"].configure(text=f"{ping['perda_pct']}%"))
            ui["app"].after(0, lambda: ui["rede_ping_status"].configure(text=ping["status"], text_color=ping["cor"]))

            ui["app"].after(0, lambda: ui["rede_progress"].set(0.7))
            ui["app"].after(0, lambda: set_status_rede("Testando velocidade...", "#ffd24d"))

            speed = testar_speed()

            if speed.get("erro"):
                ui["app"].after(0, lambda: ui["rede_download"].configure(text="--"))
                ui["app"].after(0, lambda: ui["rede_upload"].configure(text="--"))
            else:
                ui["app"].after(0, lambda: ui["rede_download"].configure(text=f"{speed['download']} Mbps"))
                ui["app"].after(0, lambda: ui["rede_upload"].configure(text=f"{speed['upload']} Mbps"))

            status_final, cor_final = definir_status_final(tipo, ip, gateway, ping, speed)

            ui["app"].after(0, lambda: ui["rede_resultado"].configure(text=status_final, text_color=cor_final))
            ui["app"].after(0, lambda: ui["rede_progress"].set(1.0))
            ui["app"].after(0, lambda: set_status_rede("Teste de rede concluído", "#2bff6a"))

        except Exception as e:
            ui["app"].after(0, lambda: set_status_rede(f"Erro: {e}", "#ff4d4d"))
            ui["app"].after(0, lambda: ui["rede_progress"].set(0))

    Thread(target=tarefa, daemon=True).start()

# =========================
# LOOP PRINCIPAL
# =========================
def atualizar(app):
    while True:
        try:
            d = coletar_dados()
            r = enviar_dados(d)

            dados_atuais.update(d)

            def update_ui():
                ui["host"].configure(text=d.get("hostname", "..."))
                ui["so"].configure(text=d.get("sistema", "..."))
                ui["ver"].configure(text=d.get("versao_windows", "..."))
                ui["up"].configure(text=d.get("uptime", "..."))
                ui["fab"].configure(text=d.get("fabricante", "..."))
                ui["mod"].configure(text=d.get("modelo", "..."))
                ui["ser"].configure(text=d.get("serial", "..."))

                ui["copy_mod"].configure(command=lambda: copiar_texto(d.get("modelo", "")))
                ui["copy_ser"].configure(command=lambda: copiar_texto(d.get("serial", "")))

                for k in ["cpu", "ram", "disco"]:
                    val = d.get(k, 0) or 0
                    ui[k].set(val / 100)
                    ui[k + "_t"].configure(text=f"{val:.0f}%")

                bat = int(d.get("bateria_percent", 0) or 0)
                ui["bat"].configure(text=f"{bat}%")

                if bat >= 60:
                    ui["bat"].configure(text_color="#2bff6a")
                elif bat >= 25:
                    ui["bat"].configure(text_color="#ffd24d")
                else:
                    ui["bat"].configure(text_color="#ff4d4d")

                saude = d.get("saude_bateria", "--")
                ui["saude"].configure(text=f"Saúde {saude}%")

                carregando = d.get("carregando", None)
                if carregando is True:
                    ui["carregando"].configure(text="Status: Carregando", text_color="#2bff6a")
                elif carregando is False:
                    ui["carregando"].configure(text="Status: Na bateria", text_color="#ffd24d")
                else:
                    ui["carregando"].configure(text="Status: Desconhecido", text_color="#cccccc")

                st = r.get("status", "erro")
                cor = "#2bff6a"
                if st == "alerta":
                    cor = "#ffd24d"
                elif st == "critico":
                    cor = "#ff4d4d"

                txt = {
                    "ok": "SISTEMA SAUDÁVEL",
                    "alerta": "ATENÇÃO",
                    "critico": "CRÍTICO"
                }.get(st, "ERRO")

                ui["status"].configure(text=txt, text_color=cor)

                diag = f"STATUS: {st.upper()}\n"
                diag += f"PROBLEMAS: {r.get('total_problemas',0)}\n\n"

                for p in r.get("problemas", []):
                    diag += f"- {p['nome']}\n"

                diag += "\nRECOMENDAÇÕES:\n"
                if r.get("recomendacoes"):
                    for rec in r["recomendacoes"]:
                        diag += f"\n- {rec['problema']}\n  -> {rec['solucao']}"
                else:
                    diag += "\nNenhuma ação necessária"

                ui["diag"].configure(text=diag)

            app.after(0, update_ui)

        except Exception as e:
            app.after(0, lambda: ui["status"].configure(text=str(e), text_color="#ff4d4d"))

        time.sleep(3)

# =========================
# APP
# =========================
def main():
    app = ctk.CTk()
    app.title("Infra Scan Pro Master")
    app.geometry("1600x980")
    ui["app"] = app

    # SIDEBAR
    side = ctk.CTkFrame(app, width=96, fg_color="#09110a", corner_radius=0)
    side.pack(side="left", fill="y")

    ctk.CTkLabel(
        side,
        text="🛡",
        font=("Segoe UI Emoji", 30),
        text_color="#2bff6a"
    ).pack(pady=(20, 25))

    def menu_btn(parent, icon, texto, cmd):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(pady=8)

        ctk.CTkButton(
            frame,
            text=icon,
            width=58,
            height=58,
            font=("Segoe UI Emoji", 22),
            fg_color="transparent",
            hover_color="#17331f",
            corner_radius=14,
            command=cmd
        ).pack()

        ctk.CTkLabel(
            frame,
            text=texto,
            font=("Consolas", 11),
            text_color="#9ec7a8"
        ).pack(pady=(4, 0))

    menu_btn(side, "🖥", "Dashboard", lambda: mostrar_tela("dashboard"))
    menu_btn(side, "🌐", "Rede", lambda: mostrar_tela("rede"))

    # MAIN
    main_area = ctk.CTkFrame(app, fg_color="#050505", corner_radius=0)
    main_area.pack(side="left", fill="both", expand=True)

    # TOPO
    top = ctk.CTkFrame(main_area, fg_color="transparent")
    top.pack(fill="x", padx=18, pady=12)

    ctk.CTkLabel(
        top,
        text="INFRA SCAN PRO",
        font=("Consolas", 32, "bold"),
        text_color="#2bff6a"
    ).pack(side="left")

    ui["status"] = ctk.CTkLabel(
        top,
        text="INICIANDO...",
        font=("Consolas", 16, "bold"),
        text_color="#ffd24d"
    )
    ui["status"].pack(side="right")

    # ================= DASHBOARD =================
    telas["dashboard"] = ctk.CTkFrame(main_area, fg_color="transparent")
    grid = telas["dashboard"]

    for i in range(3):
        grid.grid_columnconfigure(i, weight=1)

    box, body = card(grid, "INFORMAÇÕES DO SISTEMA")
    box.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

    linha_info(body, "HOST", "host")
    linha_info(body, "SISTEMA", "so")
    linha_info(body, "VERSÃO", "ver")
    linha_info(body, "TEMPO ATIVO", "up")
    linha_info(body, "FABRICANTE", "fab")
    linha_info(body, "MODELO", "mod", copiar=True)
    linha_info(body, "SERIAL", "ser", copiar=True)

    box, body = card(grid, "BATERIA")
    box.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

    ui["bat"] = ctk.CTkLabel(
        body,
        text="0%",
        font=("Consolas", 42, "bold"),
        text_color="#2bff6a"
    )
    ui["bat"].pack(pady=20)

    ui["saude"] = ctk.CTkLabel(body, text="Saúde --%", font=("Consolas", 16))
    ui["saude"].pack(pady=5)

    ui["carregando"] = ctk.CTkLabel(body, text="Status: --", font=("Consolas", 15))
    ui["carregando"].pack(pady=5)

    box, body = card(grid, "RECURSOS")
    box.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")

    for nome in ["cpu", "ram", "disco"]:
        ctk.CTkLabel(body, text=nome.upper(), font=("Consolas", 14, "bold")).pack(anchor="w")
        ui[nome] = ctk.CTkProgressBar(body)
        ui[nome].pack(fill="x", pady=5)
        ui[nome].set(0)
        ui[nome + "_t"] = ctk.CTkLabel(body, text="0%", font=("Consolas", 14))
        ui[nome + "_t"].pack(anchor="e", pady=(0, 6))

    box, body = card(grid, "DIAGNÓSTICO")
    box.grid(row=1, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")

    ui["diag"] = ctk.CTkLabel(body, text="Aguardando...", justify="left", font=("Consolas", 14))
    ui["diag"].pack(anchor="w")

    box, body = card(grid, "SUPORTE")
    box.grid(row=1, column=2, padx=10, pady=10, sticky="nsew")

    ctk.CTkButton(body, text="ABRIR SUPORTE", command=abrir_site).pack(fill="x", pady=5)

    # ================= REDE SIMPLES =================
    telas["rede"] = ctk.CTkFrame(main_area, fg_color="transparent")
    rede = telas["rede"]

    for i in range(3):
        rede.grid_columnconfigure(i, weight=1)

    box, body = card(rede, "TESTE DE REDE DO NOTEBOOK")
    box.grid(row=0, column=0, columnspan=3, padx=10, pady=10, sticky="nsew")

    ctk.CTkButton(
        body,
        text="EXECUTAR TESTE",
        height=40,
        command=executar_testes_rede
    ).pack(side="left", padx=(0, 10))

    ctk.CTkButton(
        body,
        text="RESETAR REDE",
        height=40,
        command=resetar_rede
    ).pack(side="left", padx=10)

    ctk.CTkButton(
        body,
        text="ABRIR CONFIGURAÇÕES",
        height=40,
        command=abrir_config_rede
    ).pack(side="left", padx=10)

    ui["rede_progress"] = ctk.CTkProgressBar(body, width=280)
    ui["rede_progress"].pack(side="left", padx=20)
    ui["rede_progress"].set(0)

    ui["rede_status"] = ctk.CTkLabel(
        body,
        text="Aguardando teste...",
        font=("Consolas", 15),
        text_color="#cccccc"
    )
    ui["rede_status"].pack(side="left", padx=12)

    box, body = card(rede, "CONEXÃO")
    box.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

    linha_info(body, "TIPO", "rede_tipo")
    linha_info(body, "INTERFACE", "rede_interface")
    linha_info(body, "SSID", "rede_ssid")
    linha_info(body, "IP", "rede_ip")
    linha_info(body, "GATEWAY", "rede_gateway")

    box, body = card(rede, "DESEMPENHO")
    box.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")

    linha_info(body, "PING", "rede_ping")
    linha_info(body, "PERDA", "rede_perda")
    linha_info(body, "STATUS", "rede_ping_status")

    box, body = card(rede, "VELOCIDADE")
    box.grid(row=1, column=2, padx=10, pady=10, sticky="nsew")

    linha_info(body, "DOWNLOAD", "rede_download")
    linha_info(body, "UPLOAD", "rede_upload")
    linha_info(body, "RESULTADO", "rede_resultado")

    mostrar_tela("dashboard")

    Thread(target=atualizar, args=(app,), daemon=True).start()
    app.mainloop()

# =========================
if __name__ == "__main__":
    freeze_support()
    main()