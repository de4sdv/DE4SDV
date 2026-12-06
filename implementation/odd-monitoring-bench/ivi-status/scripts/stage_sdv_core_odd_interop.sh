#!/usr/bin/env bash
# Idempotent AAOS SDV Core staging helper for INC-ODD-001 SOME/IP 0x4df4 (GAP-ODD-002).
# Stages into system/software_defined_vehicle/samples/some_ip/catalog/de4sdv_odd_monitor/
# and additively registers 0x4df4 in broker.vsidl, someip_acl.textproto, and vsomeip_config.json
# while strictly preserving every pre-existing entry (0x4dee..0x4df3) byte-equally.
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
SAMPLES_ROOT="${AOSP_ROOT}/system/software_defined_vehicle/samples"
CATALOG_PARENT="${SAMPLES_ROOT}/some_ip/catalog"
BROKER_VSIDL="${CATALOG_PARENT}/agent/broker.vsidl"
BROKER_ACL="${SAMPLES_ROOT}/some_ip/config/broker_apex/someip_acl.textproto"
STACK_CONFIG="${AOSP_ROOT}/system/software_defined_vehicle/some_ip/vsomeip_stack/vsomeip_config.json"

# Fail closed if any required AOSP SDV Core shared file is missing.
for req_dir in "${CATALOG_PARENT}"; do
  [[ -d "${req_dir}" ]] || { echo "Error: required AOSP directory missing: ${req_dir}" >&2; exit 2; }
done
for req_file in "${BROKER_VSIDL}" "${BROKER_ACL}" "${STACK_CONFIG}"; do
  [[ -f "${req_file}" ]] || { echo "Error: required AOSP SDV Core shared file missing: ${req_file}" >&2; exit 2; }
done

read_topo_field() {
  python3 -c 'import json, re, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
g = d["guestNotification"]
val = str(g[sys.argv[2]])
assert re.fullmatch(sys.argv[3], val), f"invalid {sys.argv[2]}: {val}"
print(val)' "${TOPOLOGY_JSON}" "$1" "$2"
}

CATALOG_NAME="$(read_topo_field sdvCoreCatalogDir '[A-Za-z0-9_-]+')"
SERVICE_ID_HEX="$(read_topo_field someIpServiceIdHex '0x[0-9a-fA-F]+')"
TCP_PORT="$(read_topo_field someIpTcpPort '[0-9]+')"
UNIT_NAME="$(read_topo_field dataTunnelServiceUnit '[A-Za-z0-9_-]+')"
TOPIC_NAME="$(read_topo_field dataTunnelTopic '[A-Za-z0-9._]+')"
SCORE_PEER="${SCORE_SOMEIP_PEER:-192.168.98.1}"

CATALOG_DIR="${CATALOG_PARENT}/${CATALOG_NAME}"

# 1. Stage catalog proto, ACL reference copies, and projected VSIDL (no Android.bp so parent globs apply).
mkdir -p "${CATALOG_DIR}/acl"
cp "${IVI_STATUS_DIR}/contract/de4sdv_odd_monitor_status_notification.proto" "${CATALOG_DIR}/"
cp "${IVI_STATUS_DIR}/interop/acl/broker_acl_append.textproto" "${CATALOG_DIR}/acl/"
cp "${IVI_STATUS_DIR}/interop/acl/ivi_odd_status_subscriber.textproto" "${CATALOG_DIR}/acl/"

python3 "${SCRIPT_DIR}/gen_odd_someip_vsidl.py" \
  --topology-json "${TOPOLOGY_JSON}" \
  --out "${CATALOG_DIR}/de4sdv_odd_monitor_status_notification.vsidl"

# 2. Additive broker.vsidl publisher registration (preserves all pre-existing publisher blocks).
python3 - "${BROKER_VSIDL}" "${TOPIC_NAME}" <<'PY'
import re, sys
from pathlib import Path

path = Path(sys.argv[1])
msg = sys.argv[2]
before = path.read_text(encoding="utf-8")
before_msgs = re.findall(r'message:\s*"([^"]+)"', before)
if not before_msgs:
    raise SystemExit("ERROR: broker.vsidl has zero existing publisher messages to preserve")

if f'message: "{msg}"' not in before:
    m = re.search(r'\n([ \t]*)publisher \{\n[ \t]*message: "[^"]+"\n[ \t]*\}\n', before)
    if not m:
        raise SystemExit("ERROR: broker.vsidl has no existing publisher block to anchor additive insert")
    indent = m.group(1)
    addition = f'{indent}publisher {{\n{indent}  message: "{msg}"\n{indent}}}\n'
    after = before[: m.end()] + addition + before[m.end() :]
    after_msgs = re.findall(r'message:\s*"([^"]+)"', after)
    for prev in before_msgs:
        if prev not in after_msgs:
            raise SystemExit(f"ERROR: pre-existing broker.vsidl entry lost: {prev}")
    path.write_text(after, encoding="utf-8")
PY

# 3. Additive someip_acl.textproto publisher registration (AOSP publisher { message: ... topic: ... } schema).
python3 - "${BROKER_ACL}" "${IVI_STATUS_DIR}/interop/acl/broker_acl_append.textproto" "${UNIT_NAME}" "${TOPIC_NAME}" <<'PY'
import re, sys
from pathlib import Path

acl_path = Path(sys.argv[1])
append_path = Path(sys.argv[2])
unit = sys.argv[3]
msg = sys.argv[4]

before = acl_path.read_text(encoding="utf-8")
before_topics = re.findall(r'topic:\s*"([^"]+)"', before)
if not before_topics:
    raise SystemExit("ERROR: someip_acl.textproto has zero existing publisher topics; unexpected schema")

append_text = "\n".join(
    ln for ln in append_path.read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("#")
).strip()
if f'message: "{msg}"' not in append_text or f'topic: "{unit}"' not in append_text:
    raise SystemExit("ERROR: broker_acl_append.textproto does not match expected AOSP publisher { message/topic } schema")

if f'topic: "{unit}"' not in before:
    after = before.rstrip("\n") + "\n\n" + append_text + "\n"
    after_topics = re.findall(r'topic:\s*"([^"]+)"', after)
    for prev in before_topics:
        if prev not in after_topics:
            raise SystemExit(f"ERROR: pre-existing someip_acl.textproto topic lost: {prev}")
    acl_path.write_text(after, encoding="utf-8")
PY

# 4. Additive vsomeip_config.json registration (string ports/booleans, secure-services, merged acceptances).
python3 - "${STACK_CONFIG}" "${SERVICE_ID_HEX}" "${TCP_PORT}" "${SCORE_PEER}" <<'PY'
import copy, ipaddress, json, sys
from pathlib import Path

path = Path(sys.argv[1])
sid = sys.argv[2].lower()
port_str = str(int(sys.argv[3]))
peer = sys.argv[4]
ipaddress.IPv4Address(peer)

before = json.loads(path.read_text(encoding="utf-8"))
orig_services = copy.deepcopy(before.get("services", []))
orig_secure = copy.deepcopy(before.get("secure-services", []))
orig_acceptances = copy.deepcopy(before.get("acceptances", []))
if not orig_services:
    raise SystemExit("ERROR: vsomeip_config.json has zero existing services; refusing blind staging")

after = copy.deepcopy(before)

# Add 0x4df4 service entry using exact vsomeip string literal schema (never integer ports or JSON bools).
services = after.setdefault("services", [])
svc_by_id = {str(s.get("service", "")).lower(): s for s in services if isinstance(s, dict)}
if sid not in svc_by_id:
    services.append({
        "service": sid,
        "instance": "0x0001",
        "unicast": peer,
        "reliable": {
            "port": port_str,
            "enable-magic-cookies": "false",
        },
        "events": [
            {
                "event": "0x8001",
                "is_field": "false",
                "is_reliable": "true",
            }
        ],
        "eventgroups": [
            {
                "eventgroup": "0x0001",
                "events": ["0x8001"],
            }
        ],
    })

# Add 0x4df4 to secure-services (required by SampleStack on SDV Core).
secure = after.setdefault("secure-services", [])
sec_entry = {"service": sid, "instance": "0x0001"}
if sec_entry not in secure:
    secure.append(sec_entry)

# Merge reliable port acceptance for peer address without disturbing any prior address/port range.
# Real AOSP vsomeip_config.json may contain multiple separate acceptance entries for the same peer IP.
acceptances = after.setdefault("acceptances", [])
port_rule = {"first": port_str, "last": port_str, "type": "secure"}
all_peer_rules = [
    r
    for a in acceptances
    if isinstance(a, dict) and a.get("address") == peer
    for r in a.get("reliable", [])
]
if port_rule not in all_peer_rules:
    peer_entry = next((a for a in acceptances if isinstance(a, dict) and a.get("address") == peer), None)
    if peer_entry is None:
        acceptances.append({"address": peer, "reliable": [port_rule]})
    else:
        peer_entry.setdefault("reliable", []).append(port_rule)

# Verify EVERY pre-existing service, secure-service, and acceptance entry is preserved unchanged.
after_svc_by_id = {str(s.get("service", "")).lower(): s for s in after["services"]}
for prev_s in orig_services:
    pid = str(prev_s["service"]).lower()
    if after_svc_by_id.get(pid) != prev_s:
        raise SystemExit(f"ERROR: pre-existing vsomeip service {pid} mutated or dropped")
for prev_sec in orig_secure:
    if prev_sec not in after["secure-services"]:
        raise SystemExit(f"ERROR: pre-existing secure-service {prev_sec} dropped")
after_acc_by_addr = {}
for a in after["acceptances"]:
    after_acc_by_addr.setdefault(a["address"], []).extend(a.get("reliable", []))
for prev_acc in orig_acceptances:
    for r in prev_acc.get("reliable", []):
        if r not in after_acc_by_addr.get(prev_acc["address"], []):
            raise SystemExit(f"ERROR: pre-existing acceptance {prev_acc['address']} {r} dropped")

path.write_text(json.dumps(after, indent=2) + "\n", encoding="utf-8")
PY

echo "Staged INC-ODD-001 ${SERVICE_ID_HEX} catalog cleanly in ${CATALOG_DIR} (0x4dee..0x4df3 untouched)."
