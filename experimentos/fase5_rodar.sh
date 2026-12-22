#!/usr/bin/env bash
# Fase 5, WBCIC-SHU: roda tudo de uma vez, com retomada. Só a última etapa calcula acurácia, e uma única vez.
#   PY=<python com mne> PYT=<python com torch> bash experimentos/fase5_rodar.sh <METADADOS> <PASTA_DE_TRABALHO>
# Os dados e os pesos ficam em <PASTA_DE_TRABALHO>, fora do repositório. ETAPAS permite repetir parte (ex.: ETAPAS="bases treinar").
set -euo pipefail
cd "$(dirname "$0")/.."
META=$1; T=$2; SAIDA=${SAIDA:-resultados/agente/fase5/wbcic}; N=${N_SESSOES:-153}
ETAPAS=${ETAPAS:-"baixar sinais bases treinar pontuar"}
sha256sum --quiet -c resultados/agente/fase5/congelamento.sha256 || { echo "código ou protocolo diferente do congelado: parar"; exit 1; }
mkdir -p "$T" "$SAIDA"
F=experimentos/fase5_confirmacao.py
for e in $ETAPAS; do
  echo "== $e"
  case $e in
    baixar) "$PY" experimentos/fase5_dados.py baixar "$META" "$T/dados" --processos="${PROCESSOS:-2}" ;;
    sinais) [ "$(find "$T/dados/" -name "s??_d?.npz" | wc -l)" = "$N" ] || { echo "faltam sessões"; exit 1; }
            "$PYT" $F sinais "$T/dados" "$T/sinais" | tee "$SAIDA/qualidade.txt" ;;
    bases)  "$PYT" $F bases "$T/sinais" "$T/prev" ;;
    treinar) "$PYT" $F treinar "$T/sinais" "$T/prev" ;;
    pontuar) "$PYT" $F pontuar "$T/sinais" "$T/prev" "$SAIDA" --principal=eegnet ;;
  esac
done
