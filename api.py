from fastapi import FastAPI

app = FastAPI()

def processar_diagnostico(dados: dict):
    problemas = []
    recomendacoes = []

    cpu = dados.get("cpu", 0)
    ram = dados.get("ram", 0)
    disco = dados.get("disco", 0)

    if cpu > 80:
        problemas.append({"nome": "CPU alta"})
        recomendacoes.append({
            "problema": "CPU alta",
            "solucao": "Fechar apps pesados"
        })

    if ram > 80:
        problemas.append({"nome": "RAM alta"})
        recomendacoes.append({
            "problema": "RAM alta",
            "solucao": "Fechar programas ou reiniciar"
        })

    if disco > 90:
        problemas.append({"nome": "Disco cheio"})
        recomendacoes.append({
            "problema": "Disco cheio",
            "solucao": "Limpar arquivos"
        })

    return {
        "status": "ok" if not problemas else "alerta",
        "total_problemas": len(problemas),
        "problemas": problemas,
        "recomendacoes": recomendacoes
    }

@app.get("/")
def home():
    return {"status": "online"}

@app.post("/diagnostico")
def diagnostico(dados: dict):
    return processar_diagnostico(dados)