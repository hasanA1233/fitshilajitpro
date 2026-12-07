#!/bin/sh
# Tell IndexNow search engines (Bing, Yandex, Seznam, Naver...) that pages changed.
# Google does not use IndexNow: for Google, submit sitemap.xml in Search Console.
#
#   sh tools/indexnow.sh                      # submit every URL in sitemap.xml
#   sh tools/indexnow.sh https://fitshilajitpro.com/blog/some-post/ ...   # submit only these
#
# The key file (<KEY>.txt containing the key) must be live at the site root.
set -e
cd "$(dirname "$0")/.."

HOST="fitshilajitpro.com"
KEY="b7bbbd355fe477e0d73851854ab9f1c5"
KEY_LOCATION="https://$HOST/$KEY.txt"

[ -f "$KEY.txt" ] || { echo "Key file $KEY.txt is missing in the project root." >&2; exit 1; }

# Check the key file is live before submitting
live=$(curl -s --max-time 20 "$KEY_LOCATION" | tr -d '[:space:]')
if [ "$live" != "$KEY" ]; then
  echo "Key file is not live yet at $KEY_LOCATION (wait for the deploy, then retry)." >&2
  exit 1
fi

if [ "$#" -gt 0 ]; then
  urls=$(printf '%s\n' "$@")
else
  urls=$(grep -o '<loc>[^<]*</loc>' sitemap.xml | sed 's/<loc>//; s/<\/loc>//')
fi

list=$(printf '%s\n' "$urls" | sed '/^$/d; s/.*/"&"/' | paste -sd, -)
count=$(printf '%s\n' "$urls" | sed '/^$/d' | wc -l | tr -d ' ')
body="{\"host\":\"$HOST\",\"key\":\"$KEY\",\"keyLocation\":\"$KEY_LOCATION\",\"urlList\":[$list]}"

resp=$(mktemp)
code=$(curl -s -o "$resp" -w '%{http_code}' --max-time 30 \
  -X POST "https://api.indexnow.org/indexnow" \
  -H 'Content-Type: application/json; charset=utf-8' --data "$body")

case "$code" in
  200|202) rm -f "$resp"; echo "IndexNow: submitted $count URL(s), HTTP $code (accepted)." ;;
  *) echo "IndexNow: HTTP $code"; cat "$resp"; echo; rm -f "$resp"; exit 1 ;;
esac
