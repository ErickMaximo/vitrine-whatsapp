"""QR Code Pix estático (BR Code / EMV) gerado a partir da chave da loja.

Importante: Pix estático NÃO confirma pagamento automaticamente — não há
webhook do banco. O QR só facilita pagar o valor exato com o código do
pedido como identificador (txid); a conferência do recebimento é manual
no app do banco. Confirmação automática exige API de um PSP (ex.: Mercado
Pago) com webhook — fica para a v2.
"""
import re
import unicodedata


def _campo(id_, valor):
    return f"{id_}{len(valor):02d}{valor}"


def _normalizar(texto, limite):
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    limpo = re.sub(r"[^A-Za-z0-9 ]", "", sem_acento).upper().strip()
    return limpo[:limite] or "LOJA"


def _crc16(payload):
    crc = 0xFFFF
    for byte in payload.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def payload_pix(chave, nome_loja, cidade, valor=None, txid="***"):
    conta = _campo("00", "br.gov.bcb.pix") + _campo("01", chave.strip())
    partes = [
        _campo("00", "01"),
        _campo("26", conta),
        _campo("52", "0000"),
        _campo("53", "986"),
    ]
    if valor is not None:
        partes.append(_campo("54", f"{valor:.2f}"))
    partes += [
        _campo("58", "BR"),
        _campo("59", _normalizar(nome_loja, 25)),
        _campo("60", _normalizar(cidade, 15)),
        _campo("62", _campo("05", re.sub(r"[^A-Za-z0-9]", "", txid)[:25] or "***")),
        "6304",
    ]
    payload = "".join(partes)
    return payload + _crc16(payload)
