# Storage engine · Estrutura de Dados 2

Programa de linha de comando que grava pares chave–valor em disco. Requisitos de execução: Linux, shell POSIX e Python 3.8 ou superior no PATH como `python3`. A implementação usa apenas a biblioteca padrão. Execute os comandos abaixo na pasta que contém `run.sh`.

Grupo: Bruno Lima e Felipe Serejo.Versão usada na validação: Python 3.12.14 em Linux. O script inicia diretamente o interpretador.

LINK PARA A APRESENTAÇÃO NO YOUTUBE: https://youtu.be/2NKPHa1WvAA
## Executar e conferir dois workloads

```sh
chmod +x run.sh
ensaio=$(mktemp -d)
./run.sh --data-dir "$ensaio/dados" --input tests/workloads/01.jsonl --output "$ensaio/01.jsonl"
./run.sh --data-dir "$ensaio/dados" --input tests/workloads/02.jsonl --output "$ensaio/02.jsonl"
cat "$ensaio/02.jsonl"
```

Cada chamada inicia outro processo. A segunda reutiliza o banco da primeira. O diretório de dados é criado automaticamente. A saída é criada ou sobrescrita e seu diretório pai deve existir. Reserve a subpasta `records/` para os arquivos da engine. Execute um processo por vez no mesmo banco.

## Rodar os testes

```sh
python3 -m unittest discover -s tests -v
```

A suíte inicia a engine por `run.sh`, usa diretórios temporários e compara cada resposta com o JSON esperado, incluindo identificadores e valores. Os arquivos em `tests/workloads/` são casos próprios. Para o workload da disciplina, execute o mesmo comando com os caminhos de entrada e saída fornecidos, mantendo o mesmo diretório de dados nas duas fases.

## Protocolo adotado

A entrada e a saída usam UTF-8, com um objeto JSON por linha. A resposta repete o `id` e preserva a ordem das operações. Os nomes das operações aceitam maiúsculas e minúsculas. A chave é um número inteiro JSON entre 0 e 18446744073709551615. O valor é uma string, inclusive vazia.

| Operação | Campos além de id e op | Resposta |
| --- | --- | --- |
| put | key, value | ok após inserir ou substituir |
| get | key | ok com value, ou not_found |
| delete | key | ok se removeu, ou not_found se ausente |
| verify | nenhum | ok se íntegro, ou error com message |

Um erro de entrada ou de operação gera `{"id":7,"status":"error","message":"..."}` e o processamento segue. Em linha ilegível ou sem identificador, a resposta usa `id: null`. O código de saída zero indica processamento concluído, inclusive quando há erros individuais. Falhas que impedem concluir o lote geram diagnóstico em stderr e código diferente de zero.

## Arquivos do projeto

- `src/engine.py` implementa o protocolo JSONL e a interface de execução.
- `src/storage.py` implementa a escrita, a leitura, a remoção e a verificação em disco.
- `tests/` contém a suíte e os gabaritos dos dois workloads.
- `report.pdf` descreve o projeto e os resultados. Para preencher as contribuições, edite `report.html` em um editor de texto e imprima pelo navegador em A4, escala de 100%, sem cabeçalhos e rodapés do navegador.


## Validação com os arquivos da disciplina

Extraia `workload-publico-ed2.zip` na pasta do projeto para obter `workloads/public/` e `scripts/check_results.py`. Em um terminal, execute as fases abaixo em ordem:

```sh
banco=$(mktemp -d)
./run.sh --data-dir "$banco/dados" --input workloads/public/persistence-setup.jsonl --output "$banco/setup.jsonl"
python3 scripts/check_results.py workloads/public/persistence-setup.expected.jsonl "$banco/setup.jsonl"
./run.sh --data-dir "$banco/dados" --input workloads/public/persistence-restart.jsonl --output "$banco/restart.jsonl"
python3 scripts/check_results.py workloads/public/persistence-restart.expected.jsonl "$banco/restart.jsonl"
```

Resultados obtidos com o verificador da disciplina: PASS (8 respostas) e PASS (5 respostas).

## Arquitetura, formato e limites

Cada chave determina o caminho `records/<chave em 16 dígitos hexadecimais>.kv`. PUT escreve um temporário no mesmo diretório, fecha-o e instala o registro com `os.replace`. GET abre um registro diretamente. DELETE remove o arquivo. VERIFY percorre o diretório e valida os registros em blocos de 64 KiB.

O cabeçalho de 24 bytes contém, em ordem, a assinatura ASCII ED2A (4 bytes), a chave (8), o comprimento do valor (8) e seu CRC32 (4). Os inteiros usam big-endian. O restante do arquivo contém o texto UTF-8.

O dataset pode exceder a RAM, mas uma operação individual precisa caber na memória do processo. Cada chave ocupa um inode. O banco pressupõe acesso por um processo de cada vez e persistência após encerramento normal. A remoção externa de um arquivo completo é indistinguível de um DELETE.
