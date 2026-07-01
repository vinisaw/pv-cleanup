# PV Cleanup — OpenShift (NFS)

Backup, scale down e remoção de **PV/PVC NFS** por namespace ou **lote**.

**Fluxo principal:** planilha → inventário YAML → lote (`batch`).

---

## Fluxo principal — planilha + lote

```bash
cd pv-cleanup

# 1) Atualizar inventário a partir da planilha
./update-spreadsheet.sh

# 2) Simular lote (sem alterações)
ansible-playbook playbook.yml --tags check-batch \
  -e batch_number=1 -e batch_size=10

# 3) Executar lote (backup → scale → delete por namespace)
ansible-playbook playbook.yml --tags batch \
  -e batch_number=1 -e batch_size=10 \
  -e confirm_batch=true -e confirm_delete=true

# 4) Controle da próxima página
cat data/batch-runs/last-run.txt
```

Por namespace, em sequência: **backup → scale → delete**. O registro em `data/batch-runs/` sugere o comando da próxima página.

### Definir o lote

| Critério | Exemplo |
|----------|---------|
| Página N | `-e batch_number=1 -e batch_size=10` |
| Lista manual | `-e target_namespaces=agenda-dev,gpol-dev` |
| Coluna LOTE | `-e target_batch=1` (coluna na planilha) |

### Filtros (path / server)

```bash
ansible-playbook playbook.yml --tags batch \
  -e batch_number=1 -e batch_size=10 \
  -e pv_path_filter=exports-dev \
  -e server_filter=stgdf610.pf.gov.br \
  -e confirm_batch=true -e confirm_delete=true
```

### Inventário alternativo (sem planilha .numbers)

Use YAML gerado pelo discover ou editado manualmente:

```yaml
# pv-cleanup.yml
inventory_data_file: data/cluster-inventory-all.yaml
```

---

## Um namespace

Com inventário YAML (padrão):

```bash
ansible-playbook playbook.yml --tags check -e target_namespace=agenda-dev
ansible-playbook playbook.yml --tags backup -e target_namespace=agenda-dev
ansible-playbook playbook.yml --tags namespace \
  -e target_namespace=agenda-dev -e confirm_delete=true
```

Com cluster ao vivo:

```bash
ansible-playbook playbook.yml --tags namespace \
  -e inventory_source=cluster \
  -e target_namespace=agenda-dev \
  -e confirm_delete=true
```

Atalho backup + scale + delete:

```bash
ansible-playbook playbook.yml --tags backup,namespace \
  -e target_namespace=agenda-dev -e confirm_delete=true
```

> Tag `namespace` não inclui backup. Tag `batch` inclui backup automaticamente.

---

## Tags

| Tag | Uso |
|-----|-----|
| `check-batch` | Simular lote (inventário YAML) |
| `batch` | Executar lote (backup + scale + delete) |
| `check` | Simular um namespace |
| `backup` | Backup PV/PVC |
| `namespace` | Scale + delete (um NS) |
| `discover` | Inventário cluster → `data/cluster-inventory.yaml` |
| `discover-all` | Todos PVs NFS → `data/cluster-inventory-all.yaml` |

Tags avançadas (retry): `scale`, `delete` isolados.

---

## Configuração (`pv-cleanup.yml`)

```yaml
inventory_source: file              # padrão — planilha YAML
inventory_data_file: data/pvs-dev.yaml
pv_path_filter: exports-dev
batch_size: 10
scale_mode: targeted
require_recent_backup: true
```

| Variável | Padrão | Efeito |
|----------|--------|--------|
| `inventory_source` | `file` | `file`/`spreadsheet` = YAML; `cluster` = ao vivo |
| `inventory_data_file` | `data/pvs-dev.yaml` | Arquivo de inventário |
| `pv_path_filter` | `exports-dev` | Path NFS contém esse texto |
| `server_filter` | `[]` | Server(s) NFS |
| `batch_number` + `batch_size` | — | Página do lote |
| `confirm_batch` + `confirm_delete` | `false` | Obrigatórios na tag `batch` |
| `load_summary_max_items` | `10` | PVs listados no resumo |

---

## Planilha

Colunas: `NAME PV`, `NAMESPACE`, `PVC`, `PATH`, `SERVER`, `LOTE` (opcional).

```bash
./update-spreadsheet.sh                          # .numbers → pvs-dev.yaml
./update-spreadsheet.sh /caminho/planilha.csv    # CSV também
```

---

## Discover (cluster)

```bash
ansible-playbook playbook.yml --tags discover -e inventory_source=cluster
ansible-playbook playbook.yml --tags discover-all -e inventory_source=cluster
```

Para usar como inventário de lote: aponte `inventory_data_file` para o YAML gerado.

---

## Segurança

- Delete exige `confirm_delete=true`
- Lote exige `confirm_batch=true` + `confirm_delete=true`
- Delete exige backup recente (`backups/<ns>/`, < 24h) — ok no `batch` (backup na mesma run)
- PV com `Retain` antes de apagar — dados no NFS preservados
- Scale `targeted`: só workloads que montam os PVCs do lote
- **PVC em uso por Pod:** antes do delete, `pvc_in_use_action` (padrão `delete_pods`) remove Pods que montam os PVCs alvo; use `skip` para ignorar e continuar o lote, ou `fail` para parar

| `pvc_in_use_action` | Comportamento |
|---------------------|---------------|
| `delete_pods` (padrão) | Remove Pods bloqueadores → delete PVC/PV |
| `skip` | Não apaga esses PVC/PV; continua o lote |
| `fail` | Para com erro listando os Pods |

---

## Controle de lote

Após cada `batch` bem-sucedido:

| Arquivo | Conteúdo |
|---------|----------|
| `data/batch-runs/last-run.txt` | Última execução + próximo comando |
| `data/batch-runs/history.log` | Histórico compacto |

---

## Rollback

```
backups/<namespace>/workload_replicas.yml
backups/<namespace>/pv_*.yml
backups/<namespace>/pvc_*.yml
```

---

## Referência rápida

```bash
./update-spreadsheet.sh
ansible-playbook playbook.yml --tags check-batch -e batch_number=1 -e batch_size=10
ansible-playbook playbook.yml --tags batch -e batch_number=1 -e batch_size=10 \
  -e confirm_batch=true -e confirm_delete=true
cat data/batch-runs/last-run.txt
```
