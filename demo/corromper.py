"""Altera um byte no registro 10 do banco temporario da demonstracao."""
import sys
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit("Uso: python3 demo/corromper.py DIRETORIO_TEMPORARIO_DA_DEMO")
root = Path(sys.argv[1])
if not root.name.startswith("ed2-demo."):
    sys.exit("Por seguranca, use apenas o diretorio temporario ed2-demo.*.")
path = root / "dados" / "records" / "000000000000000a.kv"
original = path.read_bytes()
if original[24:] != b"Bruno Lima":
    sys.exit("Registro inesperado. Execute as etapas 1 e 2 antes de corromper.")
# Troca o ultimo caractere por outro ASCII, sem mudar o tamanho nem o CRC.
path.write_bytes(original[:-1] + b"X")
print("Registro de demonstracao alterado; CRC32 original preservado.")
