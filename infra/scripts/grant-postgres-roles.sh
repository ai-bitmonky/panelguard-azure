#!/usr/bin/env bash
# Create PostgreSQL roles for the workload managed identities (Entra-only server, no passwords).
# Run as the Entra principal configured as PostgreSQL administrator (postgresAdminObjectId), from a machine that
# can reach the server (private endpoint => inside the VNet or through the hub). Needs psql and Azure CLI.
#
# Usage: infra/scripts/grant-postgres-roles.sh <server-fqdn> <admin-principal-name> <base-name e.g. pg-prod>
set -euo pipefail
HOST="${1:?server fqdn}"; ADMIN="${2:?admin principal name (group name or UPN)}"; BASE="${3:?base name, e.g. pg-prod}"
DB="panelguard"
PGPASSWORD="$(az account get-access-token --resource-type oss-rdbms --query accessToken -o tsv)"
export PGPASSWORD

for w in inference console rag agents mcp; do
  name="id-${w}-${BASE}"
  oid="$(az identity show --name "$name" --resource-group "${AZURE_RESOURCE_GROUP:?set AZURE_RESOURCE_GROUP}" --query principalId -o tsv)"
  echo "role for $name ($oid)"
  psql "host=$HOST port=5432 dbname=postgres user=$ADMIN sslmode=require" -v ON_ERROR_STOP=1 \
    -c "select * from pgaadauth_create_principal_with_oid('$name', '$oid', 'service', false, false);" || true
done

# Least privilege inside the database: read for console/agents/mcp, read-write for inference.
psql "host=$HOST port=5432 dbname=$DB user=$ADMIN sslmode=require" -v ON_ERROR_STOP=1 <<SQL
GRANT CONNECT ON DATABASE $DB TO "id-inference-${BASE}", "id-console-${BASE}", "id-agents-${BASE}", "id-mcp-${BASE}", "id-rag-${BASE}";
GRANT USAGE ON SCHEMA public TO "id-inference-${BASE}", "id-console-${BASE}", "id-agents-${BASE}", "id-mcp-${BASE}", "id-rag-${BASE}";
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO "id-inference-${BASE}", "id-console-${BASE}";
GRANT SELECT ON ALL TABLES IN SCHEMA public TO "id-agents-${BASE}", "id-mcp-${BASE}", "id-rag-${BASE}";
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO "id-agents-${BASE}", "id-mcp-${BASE}", "id-rag-${BASE}";
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE ON TABLES TO "id-inference-${BASE}", "id-console-${BASE}";
SQL
echo "done"
