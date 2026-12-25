#!/usr/bin/env bash
# DRAEN server on a fresh Ubuntu 24.04 machine (AWS Lightsail Seoul): one command does everything.
#   curl -fsSL https://raw.githubusercontent.com/shctup01-sketch/ai/<branch>/server/deploy/lightsail.sh | sudo BRANCH=<branch> bash
# Optional: DOMAIN=game.example.com (own domain), MAX_PLAYERS=100, ORIGINS=<game site origin>.
# Installs Node 22 + Caddy (automatic HTTPS), checks out only the server and its map data, runs the
# server as a service, backs the save file up daily and pulls new versions of the branch every 5 minutes.
# Safe to run again (it updates in place and keeps the saves in /var/lib/draen).
set -euo pipefail
REPO=${REPO:-https://github.com/shctup01-sketch/ai.git}
BRANCH=${BRANCH:-ccr-7c6b1095-v7y1gf}
ORIGINS=${ORIGINS:-https://shctup01-sketch.github.io}
MAX_PLAYERS=${MAX_PLAYERS:-100}
APP=/opt/draen; DATA=/var/lib/draen
say() { printf '\n\033[1;33m== %s\033[0m\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "sudo 로 실행해 주세요 (run with sudo)"; exit 1; }
export DEBIAN_FRONTEND=noninteractive

say "1/7 기본 프로그램 설치"
apt-get update -y
apt-get install -y git curl ca-certificates gnupg debian-keyring debian-archive-keyring apt-transport-https

timedatectl set-timezone Asia/Seoul 2>/dev/null || true   # logs and the 05:00 backup in Korean time

say "2/7 메모리 보조(스왑) 1GB"
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

say "3/7 Node.js 22"
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 22 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y nodejs
fi
node -v

say "4/7 Caddy (HTTPS 자동 인증서)"
if ! command -v caddy >/dev/null; then
  curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/gpg.key | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -y && apt-get install -y caddy
fi

say "5/7 게임 서버 내려받기 ($BRANCH)"
id draen >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin draen
mkdir -p "$APP" "$DATA/backup"
if [ ! -d "$APP/repo/.git" ]; then
  git clone --depth 1 --filter=blob:none --no-checkout -b "$BRANCH" "$REPO" "$APP/repo"
  git -C "$APP/repo" sparse-checkout set --no-cone /server/ /rpg/town/town.json /rpg/town/grid.bin /rpg/town/grid.png /rpg/world/world.json '/rpg/world/d_*.png'
  git -C "$APP/repo" checkout -q "$BRANCH"
else
  git -C "$APP/repo" fetch -q --depth 1 origin "$BRANCH" && git -C "$APP/repo" reset -q --hard FETCH_HEAD
fi
(cd "$APP/repo/server" && npm ci --omit=dev --no-audit --no-fund)
chown -R draen:draen "$DATA"   # the code stays root-owned (git refuses repos owned by another user)

# the address: DOMAIN if given, else this machine's public IP as <ip>.sslip.io (a free name that points at the IP)
IP=$(curl -fsS https://checkip.amazonaws.com | tr -d '[:space:]')
DOMAIN=${DOMAIN:-${IP//./-}.sslip.io}

say "6/7 서비스 등록 ($DOMAIN)"
# lines added by hand later (the control room's ADMIN_* settings and the like) are kept when this script runs again
KEEP=$( [ -f /etc/draen.env ] && grep -Ev '^(NODE_ENV|HOST|PORT|DATA_DIR|MAP_DIR|TRUST_PROXY|ORIGINS|MAX_PLAYERS|CASH_TEST)=' /etc/draen.env || true )
( umask 077; : > /etc/draen.env.new )
cat > /etc/draen.env.new <<ENV
NODE_ENV=production
HOST=127.0.0.1
PORT=8080
DATA_DIR=$DATA
MAP_DIR=$APP/repo/rpg/town
TRUST_PROXY=1
ORIGINS=$ORIGINS
MAX_PLAYERS=$MAX_PLAYERS
CASH_TEST=${CASH_TEST:-0}
ENV
[ -n "$KEEP" ] && printf '%s\n' "$KEEP" >> /etc/draen.env.new
# only root reads it (systemd reads it as root before it starts the server as the draen user): passwords may be written here
chown root:root /etc/draen.env.new && chmod 600 /etc/draen.env.new && mv -f /etc/draen.env.new /etc/draen.env
cat > /etc/systemd/system/draen.service <<UNIT
[Unit]
Description=DRAEN game server
After=network-online.target
[Service]
User=draen
WorkingDirectory=$APP/repo/server
EnvironmentFile=/etc/draen.env
ExecStart=/usr/bin/node src/index.js
Restart=always
RestartSec=3
LimitNOFILE=65536
[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/caddy/Caddyfile <<CADDY
$DOMAIN {
	encode gzip
	reverse_proxy 127.0.0.1:8080
}
CADDY

# new versions of the branch: pulled every 5 minutes; a version whose code does not even parse is not started
cat > /usr/local/bin/draen-update <<UPD
#!/usr/bin/env bash
set -euo pipefail
cd $APP/repo
old=\$(git rev-parse HEAD)
git fetch -q --depth 1 origin $BRANCH
new=\$(git rev-parse FETCH_HEAD)
[ "\$old" = "\$new" ] && exit 0
lock0=\$(git rev-parse HEAD:server/package-lock.json)
git reset -q --hard FETCH_HEAD
for f in server/src/*.js; do node --check "\$f" || { echo "draen-update: \$f does not parse, staying on \$old"; git reset -q --hard "\$old"; exit 1; }; done
[ "\$lock0" = "\$(git rev-parse HEAD:server/package-lock.json)" ] || (cd server && npm ci --omit=dev --no-audit --no-fund)
chown root:root /etc/draen.env && chmod 600 /etc/draen.env   # every update, not only at install: a hand edit may have loosened it
systemctl restart draen
echo "draen-update: \$old -> \$new"
UPD
# daily copy of the save file (keeps 14 days)
cat > /usr/local/bin/draen-backup <<BAK
#!/usr/bin/env bash
set -euo pipefail
f=$DATA/backup/draen-\$(date +%F).db; rm -f "\$f"
node -e "new (require('node:sqlite').DatabaseSync)('$DATA/draen.db').exec(\"VACUUM INTO '\$f'\")" 2>/dev/null
find $DATA/backup -name 'draen-*.db' -mtime +14 -delete
BAK
chmod +x /usr/local/bin/draen-update /usr/local/bin/draen-backup
cat > /etc/systemd/system/draen-update.service <<U
[Unit]
Description=Pull a new DRAEN server version
[Service]
Type=oneshot
ExecStart=/usr/local/bin/draen-update
U
cat > /etc/systemd/system/draen-update.timer <<U
[Unit]
Description=Check for a new DRAEN server version every 5 minutes
[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
U
cat > /etc/systemd/system/draen-backup.service <<U
[Unit]
Description=Back up the DRAEN save file
[Service]
Type=oneshot
User=draen
ExecStart=/usr/local/bin/draen-backup
U
cat > /etc/systemd/system/draen-backup.timer <<U
[Unit]
Description=Daily DRAEN backup
[Timer]
OnCalendar=*-*-* 05:00:00
Persistent=true
[Install]
WantedBy=timers.target
U
systemctl daemon-reload
systemctl enable --now draen draen-update.timer draen-backup.timer
systemctl restart draen
systemctl restart caddy

say "7/7 확인"
for i in $(seq 1 30); do curl -fsS http://127.0.0.1:8080/health >/dev/null 2>&1 && break; sleep 1; done
curl -fsS http://127.0.0.1:8080/health >/dev/null && echo "서버 OK" || { echo "서버가 안 켜졌어요. 아래 기록을 복사해서 보내 주세요:"; journalctl -u draen -n 40 --no-pager; exit 1; }
ok=""; for i in $(seq 1 60); do curl -fsS "https://$DOMAIN/health" >/dev/null 2>&1 && { ok=1; break; }; sleep 2; done
if [ -n "$ok" ]; then echo "HTTPS OK"; else echo "HTTPS 인증서를 아직 못 받았어요. Lightsail 네트워킹 탭에서 HTTPS(443) 가 열려 있는지 확인해 주세요. 열고 나면 1~2분 뒤 저절로 됩니다."; fi
printf '\n\033[1;32m완료! 게임 주소:\033[0m\n  https://shctup01-sketch.github.io/ai/rpg/?server=%s\n\n' "$DOMAIN"
