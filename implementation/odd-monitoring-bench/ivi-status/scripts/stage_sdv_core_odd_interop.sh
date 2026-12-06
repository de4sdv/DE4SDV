#!/usr/bin/env bash
# Idempotent AAOS SDV Core staging helper for INC-ODD-001 SOME/IP 0x4df4 (GAP-ODD-002).
# Stages into catalog/de4sdv_odd_monitor/ while preserving existing 0x4dee..0x4df3 catalogs untouched.
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: $0 <aosp_sdv_core_root> <projected_topology_json>" >&2
  exit 2
fi

AOSP_ROOT="$1"
TOPOLOGY_JSON="$2"
if [[ ! -d "${AOSP_ROOT}" ]]; then
  echo "Error: AOSP SDV Core root directory does not exist: ${AOSP_ROOT}" >&2
  exit 2
fi
if [[ ! -f "${TOPOLOGY_JSON}" ]]; then
  echo "Error: projected topology JSON file does not exist: ${TOPOLOGY_JSON}" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IVI_STATUS_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
CATALOG_NAME="$(python3 -c 'import json, re, sys; d = json.load(open(sys.argv[1], encoding="utf-8")); n = d["guestNotification"]["sdvCoreCatalogDir"]; assert re.fullmatch(r"[A-Za-z0-9_-]+", str(n)), n; print(n)' "${TOPOLOGY_JSON}")"
CATALOG_DIR="${AOSP_ROOT}/samples/some_ip/catalog/${CATALOG_NAME}"

# Guard: never delete or overwrite sibling collision-warning catalog (0x4df1).
mkdir -p "${CATALOG_DIR}/acl"
cp "${IVI_STATUS_DIR}/contract/de4sdv_odd_monitor_status_notification.proto" "${CATALOG_DIR}/"
cp "${IVI_STATUS_DIR}/interop/acl/broker_acl_append.textproto" "${CATALOG_DIR}/acl/"
cp "${IVI_STATUS_DIR}/interop/acl/ivi_odd_status_subscriber.textproto" "${CATALOG_DIR}/acl/"

python3 "${SCRIPT_DIR}/gen_odd_someip_vsidl.py" \
  --topology-json "${TOPOLOGY_JSON}" \
  --out "${CATALOG_DIR}/de4sdv_odd_monitor_status_notification.vsidl"

echo "Staged INC-ODD-001 0x4df4 catalog cleanly in ${CATALOG_DIR} (0x4dee..0x4df3 untouched)."
