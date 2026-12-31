#!/usr/bin/env bash
# CI helper: a throwaway WireGuard server for the gluetun boot test.
# Creates a key pair for each side, starts the server in a container on its
# own Docker network, writes the client key where the recipe expects its
# secret, and exports the gluetun settings to the job environment.
set -euo pipefail

subnet="172.31.250.0/24"
server_ip="172.31.250.2"
work="$(mktemp -d)"

sudo modprobe wireguard
docker network create --subnet "$subnet" vpn-test >/dev/null

keygen() { docker run --rm alpine:3.21 sh -c 'apk add --no-cache wireguard-tools >/dev/null && wg genkey'; }
pubkey() { docker run --rm -i alpine:3.21 sh -c 'apk add --no-cache wireguard-tools >/dev/null && wg pubkey'; }
server_key="$(keygen)"
client_key="$(keygen)"
server_pub="$(printf '%s' "$server_key" | pubkey)"
client_pub="$(printf '%s' "$client_key" | pubkey)"

cat > "${work}/wg0.conf" <<CONF
[Interface]
Address = 10.13.13.1/24
ListenPort = 51820
PrivateKey = ${server_key}
PostUp = iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE; iptables -A FORWARD -i %i -j ACCEPT; iptables -A FORWARD -o %i -j ACCEPT

[Peer]
PublicKey = ${client_pub}
AllowedIPs = 10.13.13.2/32
CONF
chmod 600 "${work}/wg0.conf"

docker run -d --name wg-test-server --network vpn-test --ip "$server_ip" \
  --cap-add NET_ADMIN --sysctl net.ipv4.ip_forward=1 --sysctl net.ipv4.conf.all.src_valid_mark=1 \
  -v "${work}/wg0.conf:/etc/wireguard/wg0.conf:ro" alpine:3.21 \
  sh -c 'apk add --no-cache wireguard-tools iptables bash >/dev/null && wg-quick up wg0 && sleep infinity' >/dev/null

for _ in $(seq 1 30); do
  if docker exec wg-test-server wg show wg0 >/dev/null 2>&1; then break; fi
  sleep 1
done
docker exec wg-test-server wg show wg0 | head -4

mkdir -p recipes/gluetun/secrets
printf '%s' "$client_key" > recipes/gluetun/secrets/wireguard_private_key.txt
{
  echo "VPN_SERVICE_PROVIDER=custom"
  echo "WIREGUARD_ENDPOINT_IP=${server_ip}"
  echo "WIREGUARD_ENDPOINT_PORT=51820"
  echo "WIREGUARD_PUBLIC_KEY=${server_pub}"
  echo "WIREGUARD_ADDRESSES=10.13.13.2/32"
} >> "$GITHUB_ENV"
echo "WireGuard test server is up at ${server_ip}:51820"
