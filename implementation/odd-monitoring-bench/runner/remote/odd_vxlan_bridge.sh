#!/usr/bin/env bash
# Bridge the Cuttlefish guest network (cvd-ebr, 192.168.98.0/24) to the Eclipse S-CORE host over VXLAN (vx98).
#
#   guest-host: attaches vx98 to cvd-ebr and moves the guest host's bridge IP from .1 to .254
#               (run AFTER the Cuttlefish guests have leased their addresses).
#   host-half:  assigns 192.168.98.1/24 to vx98 on the Eclipse S-CORE host (matching vsomeip_someipd_odd.json)
#               and routes SOME/IP-SD multicast (224.0.0.0/4) over vx98.
#
# Usage:
#   sudo odd_vxlan_bridge.sh guest-host|host-half add|remove|show [peer_internal_ip]
set -eu

ROLE=${1:?guest-host|host-half}
ACTION=${2:?add|remove|show}
REMOTE=${3:-}
BR=${BR:-cvd-ebr}
VNI=${VNI:-98}
MTU=${MTU:-1410}
ADDR=${ADDR:-192.168.98.1/24}
MOVED=${MOVED:-192.168.98.254/24}

DEV=$(ip -4 route show default | awk '{print $5; exit}')
LOCAL=$(ip -4 -o addr show dev "$DEV" | awk '{print $4}' | cut -d/ -f1)

make_vxlan() {
  ip link show vx98 >/dev/null 2>&1 \
    || ip link add vx98 type vxlan id "$VNI" remote "${REMOTE:?peer internal IP required}" local "$LOCAL" dstport 4789 dev "$DEV"
  ip link set vx98 mtu "$MTU"
}

case "$ROLE:$ACTION" in
  guest-host:add)
    make_vxlan
    ip link set vx98 master "$BR"
    ip link set vx98 up
    ip addr del "$ADDR" dev "$BR" 2>/dev/null || true
    ip addr show dev "$BR" | grep -q "${MOVED%/*}/" || ip addr add "$MOVED" dev "$BR"
    ip route replace 224.0.0.0/4 dev "$BR"
    ;;
  guest-host:remove)
    ip route del 224.0.0.0/4 dev "$BR" 2>/dev/null || true
    ip link del vx98 2>/dev/null || true
    ip addr del "$MOVED" dev "$BR" 2>/dev/null || true
    ip addr show dev "$BR" | grep -q "${ADDR%/*}/" || ip addr add "$ADDR" dev "$BR"
    ;;
  host-half:add)
    make_vxlan
    ip link set vx98 up
    ip addr replace "$ADDR" dev vx98
    ip route replace 224.0.0.0/4 dev vx98
    ;;
  host-half:remove)
    ip route del 224.0.0.0/4 dev vx98 2>/dev/null || true
    ip link del vx98 2>/dev/null || true
    ;;
  guest-host:show|host-half:show)
    :
    ;;
  *)
    echo "Usage: $0 guest-host|host-half add|remove|show [peer_internal_ip]" >&2
    exit 2
    ;;
esac

ip -d -br link show vx98 2>/dev/null || echo "no vx98"
if [ "$ROLE" = "guest-host" ]; then
  ip -4 -br addr show dev "$BR" 2>/dev/null || true
else
  ip -4 -br addr show dev vx98 2>/dev/null || true
fi
ip route get 224.0.0.0 2>/dev/null | head -n 1 || true
