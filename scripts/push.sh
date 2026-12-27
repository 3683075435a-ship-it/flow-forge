#!/usr/bin/env bash
# 一键提交并推送到 GitHub；push 到 main/master 会自动触发 .github/workflows/ff-ci.yml
#
# 用法：
#   ./scripts/push.sh "提交信息"
#   GH_TOKEN=ghp_xxx ./scripts/push.sh "提交信息"     # 令牌仅本次使用，不写入 git 配置
#   或先把令牌写入 /workspace/.gh_token（用完请删除）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

MSG="${1:-chore: update Flow Forge}"
BRANCH="$(git branch --show-current)"
REPO="3683075435a-ship-it/flow-forge"

# 读取一次性令牌（可选；没有则使用 git 已配置的凭据）
TOKEN="${GH_TOKEN:-}"
if [ -z "$TOKEN" ] && [ -f /workspace/.gh_token ]; then
  TOKEN="$(tr -d '\r\n' < /workspace/.gh_token)"
fi

PUSH_ARGS=(-c http.version=HTTP/1.1 -c http.postBuffer=52428800 push origin "$BRANCH")
if [ -n "$TOKEN" ]; then
  AUTH="$(printf 'x-access-token:%s' "$TOKEN" | base64 -w0)"
  PUSH_ARGS=(-c http.version=HTTP/1.1 -c http.postBuffer=52428800
             -c "http.extraheader=AUTHORIZATION: basic $AUTH" push origin "$BRANCH")
fi

if [ -z "$(git status --porcelain)" ]; then
  AHEAD="$(git rev-list --count "origin/$BRANCH..$BRANCH" 2>/dev/null || echo 0)"
  if [ "$AHEAD" = "0" ]; then
    echo "工作区干净，且无待推送提交。"
    echo "若需手动重跑 CI：https://github.com/$REPO/actions/workflows/ff-ci.yml"
    exit 0
  fi
  echo "工作区干净，但有 $AHEAD 个本地提交待推送，直接推送..."
else
  git add -A
  git commit -m "$MSG"
fi

git "${PUSH_ARGS[@]}"

echo ""
echo "已推送 $BRANCH → origin（提交：$MSG）"
if [ "$BRANCH" = "main" ] || [ "$BRANCH" = "master" ]; then
  echo "CI 已自动触发：https://github.com/$REPO/actions"
else
  echo "提示：CI 仅对 main/master 的 push 自动触发；当前分支为 $BRANCH，请发 PR 或手动触发："
  echo "  https://github.com/$REPO/actions/workflows/ff-ci.yml"
fi
