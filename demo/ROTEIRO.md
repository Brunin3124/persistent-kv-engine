# Demonstracao da storage engine (3 a 5 minutos)

Extraia a pasta `demo/` na raiz do projeto, ao lado de `run.sh`. Abra um terminal nessa raiz. Os comandos abaixo devem ser executados no mesmo terminal, em ordem. Cada chamada da engine inicia um processo diferente.

## Preparacao (antes da apresentacao)

```bash
chmod +x run.sh
banco=$(mktemp -d -t ed2-demo.XXXXXX)
```

O banco temporario nasce vazio e nao interfere nos bancos existentes. Para repetir a apresentacao, execute a preparacao novamente.

## 1. Inserir e consultar

```bash
cat demo/01_inserir.jsonl
./run.sh --data-dir "$banco/dados" --input demo/01_inserir.jsonl --output "$banco/01.jsonl"
cat "$banco/01.jsonl"
ls "$banco/dados/records"
```

Fala: "A engine recebe um JSON por linha. Inserimos duas chaves, consultamos os valores e vemos que cada registro foi gravado em um arquivo binario."

## 2. Persistencia, atualizacao, remocao e integridade

```bash
cat demo/02_manipular.jsonl
./run.sh --data-dir "$banco/dados" --input demo/02_manipular.jsonl --output "$banco/02.jsonl"
cat "$banco/02.jsonl"
ls "$banco/dados/records"
```

Fala: "Este e outro processo, mas os dados continuam disponiveis. Atualizamos a chave 10, removemos a chave 20, comprovamos sua ausencia e verificamos a integridade do banco."

## 3. Corrupcao controlada (opcional)

```bash
python3 demo/corromper.py "$banco"
./run.sh --data-dir "$banco/dados" --input demo/03_integridade.jsonl --output "$banco/03.jsonl"
cat "$banco/03.jsonl"
```

Fala: "Alteramos um byte do valor sem atualizar o CRC32. Tanto VERIFY quanto GET detectam o registro corrompido e retornam erro."

A corrupcao e intencional e restrita ao banco temporario. A engine detecta a corrupcao; nao realiza recuperacao automatica.

## 4. Testes automatizados

```bash
python3 -m unittest discover -s tests -v
```

Fala: "Os quatro testes cobrem persistencia, entradas invalidas, valores grandes e corrupcao. Os testes usam bancos temporarios independentes."

## Conferencia opcional dos resultados (antes da apresentacao)

```bash
for n in 01 02 03; do diff -u "demo/$n.esperado.jsonl" "$banco/$n.jsonl" || break; done
```

Se nao houver diferencas, o comando nao imprime nada. Os arquivos esperados correspondem ao comportamento da versao enviada.
