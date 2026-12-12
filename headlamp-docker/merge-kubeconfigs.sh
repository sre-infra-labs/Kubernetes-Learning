#!/bin/bash
# Merge every kubeconfig in kubeconfigs/src/ into kubeconfigs/merged.yaml,
# which Headlamp reads. Run it after adding or changing a cluster, then restart Headlamp:
#   ./merge-kubeconfigs.sh && docker compose restart headlamp
set -euo pipefail
cd "$(dirname "$0")/kubeconfigs"
shopt -s nullglob
files=(src/*)
if [ ${#files[@]} -eq 0 ]; then
  echo "No kubeconfig files in kubeconfigs/src/" >&2
  exit 1
fi

# The container has no cloud CLIs, so exec-based auth plugins (aws eks get-token,
# kubelogin, gke-gcloud-auth-plugin) cannot run inside it. Warn about them.
if grep -l 'exec:' "${files[@]}" >/dev/null 2>&1; then
  echo "WARNING: these kubeconfigs use exec auth plugins, which will not work in the container:" >&2
  grep -l 'exec:' "${files[@]}" >&2
  echo "Use a token-based kubeconfig for those clusters instead." >&2
fi

# Use a temp file, then rename it, so Headlamp never reads a half-written file.
KUBECONFIG="$(IFS=:; echo "${files[*]}")" kubectl config view --flatten > merged.yaml.tmp
chmod 600 merged.yaml.tmp
mv merged.yaml.tmp merged.yaml
echo "Wrote kubeconfigs/merged.yaml with contexts:"
KUBECONFIG=merged.yaml kubectl config get-contexts -o name
