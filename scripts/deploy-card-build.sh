#!/usr/bin/env bash
set -euo pipefail

curl -fL --retry 3 --retry-delay 2 -o shenyang-museum.html 'https://aka.doubaocdn.com/s/7KgrsF9wnU'
curl -fL --retry 3 --retry-delay 2 -o shenyang-palace.html 'https://aka.doubaocdn.com/s/DBncGFxzHp'
cp shenyang-museum.html '沈阳博物馆_手机端展览文物说明卡_20261225.html'
cp shenyang-palace.html '沈阳故宫博物院_多点位文物说明卡_交互版.html'

test -s shenyang-museum.html
test -s shenyang-palace.html
grep -q '<script' shenyang-museum.html
grep -q '</html>' shenyang-museum.html
grep -q '<script' shenyang-palace.html
grep -q '</html>' shenyang-palace.html

git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git add shenyang-museum.html shenyang-palace.html '沈阳博物馆_手机端展览文物说明卡_20261225.html' '沈阳故宫博物院_多点位文物说明卡_交互版.html'
if git diff --cached --quiet; then
  echo 'No card changes to commit'
else
  git commit -m 'Deploy latest mobile card fixes'
  git push
fi

mkdir -p site
cp index.html site/index.html
cp shenyang-museum.html site/shenyang-museum.html
cp shenyang-palace.html site/shenyang-palace.html
cp '沈阳博物馆_手机端展览文物说明卡_20261225.html' 'site/沈阳博物馆_手机端展览文物说明卡_20261225.html'
cp '沈阳故宫博物院_多点位文物说明卡_交互版.html' 'site/沈阳故宫博物院_多点位文物说明卡_交互版.html'
ls -lh site
