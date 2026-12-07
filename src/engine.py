"""Executa um workload JSONL, emitindo uma resposta por linha."""
import argparse
import json
import sys
from pathlib import Path

from storage import Storage


def execute(db, request):
    op = request.get("op")
    if not isinstance(op, str) or op.lower() not in ("put", "get", "delete", "verify"):
        raise ValueError("Operação desconhecida")
    op = op.lower()
    if op == "verify":
        db.verify()
        return {"status": "ok"}
    key = request.get("key")
    if type(key) is not int or not 0 <= key < 2**64:
        raise ValueError("key deve ser um inteiro entre 0 e 18446744073709551615")
    if op == "put":
        value = request.get("value")
        if not isinstance(value, str):
            raise ValueError("value deve ser uma string")
        db.put(key, value)
    elif op == "get":
        value = db.get(key)
        if value is None:
            return {"status": "not_found"}
        return {"status": "ok", "value": value}
    elif not db.delete(key):
        return {"status": "not_found"}
    return {"status": "ok"}


def reject_constant(token):
    raise ValueError(f"Constante JSON inválida: {token}")


def response(db, line):
    request_id = None
    try:
        obj = json.loads(line.decode("utf-8"), parse_constant=reject_constant)
        if not isinstance(obj, dict) or "id" not in obj:
            raise ValueError("Esperado um objeto JSON com id")
        request_id = obj["id"]
        result = execute(db, obj)
    except (ValueError, OSError, RecursionError) as exc:
        result = {"status": "error", "message": str(exc)}
    return {"id": request_id, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        output = args.output.resolve()
        records = (args.data_dir / "records").resolve()
        if output == records or records in output.parents:
            raise ValueError("A saída deve ficar fora de records")
        if output == args.input.resolve() or (output.exists() and args.input.samefile(output)):
            raise ValueError("Entrada e saída devem ser arquivos distintos")
        with args.input.open("rb") as source:
            db = Storage(args.data_dir)
            with args.output.open("w", encoding="utf-8") as target:
                for line in source:
                    print(json.dumps(response(db, line), allow_nan=False), file=target)
    except MemoryError:
        print("Memória insuficiente para processar a operação atual", file=sys.stderr)
        return 1
    except (ValueError, OSError) as exc:
        print(f"Erro de execução: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
