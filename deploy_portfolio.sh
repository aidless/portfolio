#!/usr/bin/env bash
# 部署「AI 应用工程作品集」静态站到 ecs-hz 的 wanxiangapp.xyz/portfolio/ 子路径。
# 幂等：可反复执行。只新增一个 location /portfolio/，不碰根 / 与 /oneperson/。
# 任何一步失败即停；nginx -t 不过会自动回滚到备份配置。
# 用法：bash portfolio/deploy_portfolio.sh
set -euo pipefail

HOST="${HOST:-ecs-hz}"
PORTFOLIO_DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$PORTFOLIO_DIR/site"
REMOTE_DIR=/var/www/portfolio
CONF=/etc/nginx/sites-enabled/wanxiang-ssl
TS="$(date -u +%Y%m%dT%H%M%S)"

echo "== 0. 本地前置检查（源站资源必须相对路径，才能挂子路径）"
[ -f "$SRC/index.html" ] || { echo "缺 index.html"; exit 2; }
[ -f "$SRC/style.css" ] || { echo "缺 style.css"; exit 2; }
[ -f "$SRC/og.png" ] || { echo "缺 og.png（python3 portfolio/make_og_image.py）"; exit 2; }
if grep -qE '(href|src)="/[^/]' "$SRC/index.html"; then
  echo "发现根绝对路径资源引用，子路径部署会 404，先修再用"; exit 2
fi
echo "  源文件 OK：$(find "$SRC" -type f | wc -l) 个文件，$(du -sh "$SRC" | cut -f1)"

echo "== 1. 打包"
tar czf /tmp/portfolio-site.tgz -C "$SRC" index.html style.css og.png

echo "== 2. 上传 + 解包到 $REMOTE_DIR（只覆盖这两个静态文件）"
scp -o BatchMode=yes -o ConnectTimeout=10 /tmp/portfolio-site.tgz "$HOST:/tmp/"
ssh -o BatchMode=yes "$HOST" bash -s <<REMOTE
set -e
mkdir -p $REMOTE_DIR
tar xzf /tmp/portfolio-site.tgz -C $REMOTE_DIR
chmod 644 $REMOTE_DIR/index.html $REMOTE_DIR/style.css $REMOTE_DIR/og.png
echo "  远端文件："; ls -l $REMOTE_DIR/index.html $REMOTE_DIR/style.css $REMOTE_DIR/og.png
REMOTE

echo "== 3. nginx location /portfolio/（只在缺失时追加，动前备份，失败回滚）"
ssh -o BatchMode=yes "$HOST" bash -s <<REMOTE
set -e
CONF=$CONF
TS=$TS
mkdir -p /root/backups
if grep -q "location /portfolio/" "\$CONF"; then
  echo "  location /portfolio/ 已存在，跳过追加"
else
  cp "\$CONF" "/root/backups/wanxiang-ssl.bak-\$TS-before-portfolio"
  cp "\$CONF" "/tmp/wanxiang-ssl.portfolio.rollback"
  python3 - "\$CONF" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
block = '''
    # ── AI 应用工程作品集（静态，零依赖）──
    location /portfolio/ {
        alias /var/www/portfolio/;
        index index.html;
        try_files \$uri \$uri/ =404;
    }
'''
i = s.rstrip().rfind("}")
assert i > 0, "找不到配置末尾 }，拒绝写入"
s = s[:i] + block + s[i:]
open(p, "w").write(s)
print("  location /portfolio/ 已追加")
PY
  if ! nginx -t 2>&1; then
    echo "  nginx -t 失败，回滚配置"
    cp /tmp/wanxiang-ssl.portfolio.rollback "\$CONF"
    nginx -t
    exit 3
  fi
  systemctl reload nginx
fi
nginx -t 2>&1 | tail -2
REMOTE

echo "== 4. 公网验活"
sleep 1
check() {
  local p="$1" code=""
  for _ in 1 2 3; do
    code=$(curl -s -o /dev/null -w '%{http_code}' --retry 1 --max-time 15 "https://wanxiangapp.xyz$p" || true)
    [ "$code" = "200" ] && break
    sleep 2
  done
  echo "  $code  https://wanxiangapp.xyz$p"
  [ "$code" = "200" ] || return 1
}
for p in /portfolio/ /portfolio/style.css /portfolio/og.png; do check "$p"; done
echo "== 5. 回归确认：根站与 oneperson 未受影响"
for p in / /oneperson/; do check "$p"; done
echo "DEPLOY OK — https://wanxiangapp.xyz/portfolio/"
