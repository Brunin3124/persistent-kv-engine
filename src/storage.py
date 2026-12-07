"""Armazenamento de registros em um diretório exclusivo da engine."""
import codecs
import os
from pathlib import Path
import re
import struct
import tempfile
import zlib

HEADER = struct.Struct(">4sQQI")  # assinatura, chave, comprimento, CRC32
MAGIC = b"ED2A"
NAME = re.compile(r"[0-9a-f]{16}\.kv")


class Storage:
    def __init__(self, directory):
        self.root = Path(directory) / "records"
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key):
        return self.root / f"{key:016x}.kv"

    def put(self, key, value):
        data = value.encode("utf-8")
        header = HEADER.pack(MAGIC, key, len(data), zlib.crc32(data))
        # O arquivo antigo permanece acessível até o fechamento do novo.
        tmp = tempfile.NamedTemporaryFile(dir=self.root, delete=False)
        temp_path = Path(tmp.name)
        try:
            with tmp:
                tmp.write(header)
                tmp.write(data)
            os.replace(temp_path, self.path(key))
        finally:
            temp_path.unlink(missing_ok=True)

    def read_record(self, file, key, collect):
        def invalid(detail):
            return ValueError(f"Registro {key:016x}.kv inválido ({detail})")

        header = file.read(HEADER.size)
        if len(header) != HEADER.size:
            raise invalid("cabeçalho incompleto")
        magic, stored_key, length, expected_crc = HEADER.unpack(header)
        if magic != MAGIC or stored_key != key:
            raise invalid("assinatura ou chave divergente")
        if os.fstat(file.fileno()).st_size != HEADER.size + length:
            raise invalid("tamanho divergente")

        decoder = codecs.getincrementaldecoder("utf-8")()
        parts = []
        crc = 0
        while block := file.read(65536):
            crc = zlib.crc32(block, crc)
            piece = decoder.decode(block)
            if collect:
                parts.append(piece)
        decoder.decode(b"", final=True)
        if crc != expected_crc:
            raise invalid("CRC32 divergente")
        if collect:
            return "".join(parts)

    def get(self, key):
        try:
            file = self.path(key).open("rb")
        except FileNotFoundError:
            return None
        with file:
            return self.read_record(file, key, True)

    def delete(self, key):
        try:
            self.path(key).unlink()
        except FileNotFoundError:
            return False
        return True

    def verify(self):
        with os.scandir(self.root) as entries:
            for entry in entries:
                if not NAME.fullmatch(entry.name) or not entry.is_file(follow_symlinks=False):
                    raise ValueError(f"Entrada inesperada em records: {entry.name}")
                with open(entry.path, "rb") as file:
                    self.read_record(file, int(entry.name[:16], 16), False)
