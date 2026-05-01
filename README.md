# InfraScan Pro

InfraScan Pro é uma ferramenta desktop em Python para diagnóstico rápido de computadores Windows, com foco em suporte técnico, monitoramento do sistema e testes básicos de rede.

## Funcionalidades

### Dashboard
- Exibição de informações do equipamento
- Hostname
- Sistema operacional
- Versão do Windows
- Fabricante
- Modelo
- Serial
- Tempo de atividade
- Monitoramento de CPU, RAM e disco
- Informações de bateria e saúde da bateria
- Diagnóstico automático com recomendações
- Acesso rápido ao suporte do fabricante

### Rede
- Identificação do tipo de conexão:
  - Wi-Fi
  - Cabo
  - Desconectado
- Nome da interface ativa
- SSID da rede Wi-Fi
- IP
- Gateway
- Teste de ping
- Perda de pacote
- Teste de download e upload
- Resultado geral da conexão
- Botão para reset de rede
- Botão para abrir configurações de rede

## Tecnologias utilizadas
- Python
- CustomTkinter
- Psutil
- Speedtest-cli
- Subprocess
- PyInstaller

## Estrutura do projeto
- app.py
- agente.py
- api.py

## Como executar
1. Instale as dependências:
   - customtkinter
   - psutil
   - speedtest-cli
   - fastapi

2. Execute o projeto com:
   python app.py

## Como gerar o executável
Use o comando:

python -m PyInstaller --onefile --name InfraScanPro app.py

O executável será gerado na pasta:
dist/InfraScanPro.exe

## Objetivo do projeto
O objetivo do InfraScan Pro é facilitar o trabalho de suporte técnico e manutenção de computadores, reunindo em uma única interface informações importantes do sistema, diagnóstico rápido e testes essenciais de rede.

## Autor
Henry Vilhegas
