import subprocess
import logging
from loki_logger_handler.loki_logger_handler import LokiLoggerHandler
import time

import re
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional

#Log
handler = LokiLoggerHandler(
    url="http://localhost:3100/loki/api/v1/push",
    labels={"application": "Certificados", "environment": "production"},
)
logger = logging.getLogger("UnBot-Server")
logger.setLevel(logging.INFO)
logger.addHandler(handler)



# Regex para capturar as linhas relevantes do output do certbot
_CERT_NAME_RE = re.compile(r'^\s*Certificate Name:\s*(?P<name>.+?)\s*$')
_EXPIRY_RE = re.compile(
    r'^\s*Expiry Date:\s*(?P<ts>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))'
)

def parse_certbot_certificates(stdout: str) -> List[Dict[str, Any]]:
    """
    Recebe o stdout (string) do comando `certbot certificates` e retorna uma lista de
    dicionários com:
      - 'name' (str): nome do certificado
      - 'expiry' (datetime): data de expiração c/ timezone
      - 'days_left' (int): dias restantes até a expiração (base UTC)

    Ex.: [{ 'name': 'api.unbot.com.br', 'expiry': datetime(..., tzinfo=UTC), 'days_left': 76 }, ...]
    """
    certs: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for line in stdout.splitlines():
        m_name = _CERT_NAME_RE.match(line)
        if m_name:
            # Salva o bloco anterior (se houver)
            if current:
                certs.append(current)
            current = {
                'name': m_name.group('name').strip(),
                'expiry': None,
                'days_left': None,
            }
            continue

        m_exp = _EXPIRY_RE.match(line)
        if m_exp and current is not None:
            ts = m_exp.group('ts').replace('Z', '+00:00')  # Normaliza 'Z' para +00:00
            try:
                expiry = datetime.fromisoformat(ts)
            except ValueError:
                # Fallback (raro): tenta sem fuso e assume UTC
                expiry = datetime.strptime(ts.split('+')[0], '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)

            current['expiry'] = expiry
            now = datetime.now(timezone.utc)
            current['days_left'] = (expiry - now).days

    # Adiciona o último certificado processado
    if current:
        certs.append(current)

    # Filtra qualquer item sem 'Expiry Date'
    return [c for c in certs if c.get('expiry') is not None]


def format_resume(certs: List[Dict[str, Any]]) -> str:
    """
    Gera um resumo legível das datas de expiração para log/print.
    """
    lines = []
    for c in certs:
        expiry_utc = c['expiry'].astimezone(timezone.utc)
        lines.append(
            f"{c['name']}: expira em {expiry_utc.strftime('%Y-%m-%d %H:%M:%S %Z')} "
            f"({c['days_left']} dias restantes)"
        )
    return "\n".join(lines)


def expiring_within(certs: List[Dict[str, Any]], days: int = 30) -> List[Dict[str, Any]]:
    """
    Retorna apenas os certificados que vencem em 'days' dias ou menos.
    """
    return [c for c in certs if c.get('days_left') is not None and c['days_left'] <= days]





_MESES_PT = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril",
    5: "maio", 6: "junho", 7: "julho", 8: "agosto",
    9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"
}

def format_expiry_brasil(
    cert_list: List[Dict[str, Any]],
    tz_name: str = "America/Sao_Paulo"
) -> List[Dict[str, Any]]:
    """
    Recebe uma lista de dicionários com 'expiry' como datetime (tipicamente em UTC)
    e retorna nova lista com o mesmo conteúdo, exceto que 'expiry' é substituído por
    string no formato: 'dia/mes(extenso)/ano - HH:MM (Brasil)', convertida para o fuso
    'America/Sao_Paulo' (por padrão).

    Se 'expiry' não tiver tzinfo, assume UTC antes da conversão.
    """

    # Tenta usar zoneinfo (Python 3.9+). Se não houver, usa offset fixo -03:00.
    try:
        from zoneinfo import ZoneInfo
        tz_br = ZoneInfo(tz_name)
    except Exception:
        # Fallback: Brasil (horário de Brasília) UTC-03:00 (sem horário de verão desde 2019)
        tz_br = timezone(timedelta(hours=-3))

    nova_lista: List[Dict[str, Any]] = []

    for cert in cert_list:
        dt = cert.get('expiry')
        if not isinstance(dt, datetime):
            raise TypeError("O campo 'expiry' deve ser um datetime em cada item da lista.")

        # Assume UTC se vier 'naive'
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        # Converte para o fuso do Brasil
        dt_br = dt.astimezone(tz_br)

        # Monta a string no formato solicitado
        dia = dt_br.day                     # sem zero à esquerda
        mes_nome = _MESES_PT[dt_br.month]   # por extenso, minúsculo
        ano = dt_br.year
        hora = dt_br.hour
        minuto = dt_br.minute
        expiry_str = f"{dia}/{mes_nome}/{ano} - {hora:02d}:{minuto:02d} (Brasil)"

        # Copia o dict e substitui apenas o campo 'expiry'
        novo_cert = {**cert, 'expiry': expiry_str}
        nova_lista.append(novo_cert)

    return nova_lista







while True:
    print("Verificando os certificados com certbot...")
    logger.info("Verificando os certificados com certbot...")

    try:
        # O comando é executado sem 'sudo' porque o script já terá privilégios de root
        resultado = subprocess.run(
            ['certbot', 'certificates'],
            capture_output=True,
            text=True,
            check=True  # Lança uma exceção se o comando falhar
        )
        print("\n--- Certificados Encontrados ---")
        print(resultado.stdout)

        #Parsing
        certs = parse_certbot_certificates(resultado.stdout)
        print("\n--- Expiração por Certificado ---")
        print(format_resume(certs))
        print("-----------")
        lista_certificados = format_expiry_brasil(certs)
        print(lista_certificados)
        print("\n-----------Logs a serem enviados----------")
        logger.info(f"{resultado.stdout}")
        for i in lista_certificados:
            print(f"{i}")
            logger.info(f"{i}")


        # Exemplo: dicionário simples {nome: data_iso}
        expiracoes_iso = {c['name']: c['expiry'].isoformat() for c in certs}

        # Exemplo: filtrar os que vencem em <= filtro_dias dias
        filtro_dias=30
        quase_vencendo = expiring_within(certs, days=filtro_dias)
        if quase_vencendo:
            print(f"\nATENÇÃO: Certificados próximos do vencimento (<= {filtro_dias} dias):")
            logger.warning(f"ATENÇÃO: Certificados próximos do vencimento (<= {filtro_dias} dias):")


    except FileNotFoundError:
        print("\nERRO: O comando 'certbot' não foi encontrado.")
        print("Verifique se o Certbot está instalado e no PATH do sistema.")
        logger.error("Certbot não encontrado no sistema. Verifique se o Cetrbot está instalado e no PATH do sistema.")

    except subprocess.CalledProcessError as e:
        print("\nERRO: O comando certbot falhou.")
        print(f"Código de retorno: {e.returncode}")
        print(f"Saída de erro (stderr):\n{e.stderr}")
        logger.error(f"Erro ao executar certbot. Código de retorno: {e.returncode}, Erro: {e.stderr}")

    time.sleep(7200)


#Rodar com:
    #Criar ambiente virtuial e isntalar dependencias
    #Ativar o ambiente virtual
    #which python3
    #sudo <caminho python> certificados.py
