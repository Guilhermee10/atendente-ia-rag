"""Mascara dados pessoais (LGPD) antes de enviar para a IA ou gravar em log.

"meu CPF é 123.456.789-00"  ->  "meu CPF é [CPF_3f9a1c]"

- O mesmo valor sempre vira o mesmo marcador (tokenização consistente),
  então a IA ainda entende que dois trechos falam da mesma pessoa.
- O marcador é um HMAC com uma chave secreta (.env), e não um hash simples:
  um CPF tem poucas combinações possíveis, e um hash sem segredo poderia ser
  revertido testando todas.
"""
import hashlib
import hmac
import os
import re

# A ordem importa: o CPF vem antes do telefone, senão os 11 dígitos de um
# CPF sem pontuação poderiam ser confundidos com um celular.
PADROES = {
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "CPF": re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),
    "CEP": re.compile(r"\b\d{5}-\d{3}\b"),
    "TELEFONE": re.compile(r"(?:\(?\b\d{2}\)?[\s-]?)?\b9?\d{4}[\s-]?\d{4}\b"),
}


def _segredo():
    return os.environ.get("PII_SEGREDO", "troque-este-segredo-no-env").encode()


class Mascarador:
    """Um por conversa: guarda, só na memória, o valor real de cada marcador."""

    def __init__(self):
        self.originais = {}   # marcador -> valor real (nunca vai para log nem para a IA)

    def _marcador(self, tipo, valor):
        if tipo == "EMAIL":
            chave = valor.lower()
        else:
            chave = re.sub(r"\D", "", valor)   # "123.456.789-00" e "12345678900" são o mesmo CPF
        codigo = hmac.new(_segredo(), f"{tipo}:{chave}".encode(), hashlib.sha256).hexdigest()[:6]
        marcador = f"[{tipo}_{codigo}]"
        self.originais[marcador] = valor
        return marcador

    def mascarar(self, texto):
        for tipo, padrao in PADROES.items():
            texto = padrao.sub(lambda m, tipo=tipo: self._marcador(tipo, m.group()), texto)
        return texto

    def desmascarar(self, texto):
        """Devolve os valores reais na resposta que vai para o próprio cliente."""
        for marcador, valor in self.originais.items():
            texto = texto.replace(marcador, valor)
        return texto


def mascarar(texto):
    """Atalho para quando não é preciso desmascarar depois (ex: logs)."""
    return Mascarador().mascarar(texto)
