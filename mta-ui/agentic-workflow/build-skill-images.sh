#!/usr/bin/env bash
# Build the agentic-workflow skill and agent images locally with podman and
# push them to a container registry (e.g. quay.io).
#
# This is the off-cluster variant of the README's `oc new-build --binary`
# flow (README.md, "Package as an OCI image" and the per-workflow sections).
# Each Containerfile here carries ${VAR} placeholders only via ARG with a
# default (BASE_IMAGE, RHDA_MCP_REF, ...), so a plain podman build works —
# no envsubst needed.
#
# Image inventory (10 images; paths relative to this directory):
#
#   Skill-only images (UBI 9 micro base, one skill at /skill):
#     jboss-eap-7-to-8-skills      jboss-eap-7-to-8/agents/skills/jboss-eap-7-to-8
#     java-8-to-17-skills          java-8-to-17/agents/skills/java-8-to-17
#     spring-boot-to-quarkus-skills  spring-boot-to-quarkus/agents/skills/spring-boot-to-quarkus
#     ant-to-maven-skills          ant-to-maven/agents/skills/ant-to-maven
#
#   Agent images (quay.io/konveyor/agent-java base, skills + tooling):
#     migiq-agent                  migiq/agents                      (context = agents dir: COPY skills/...)
#     rhda-agent                   rhda#     app-dependency-map-agent     app-dependency-map
#     jboss-ejb-to-rest-agent      jboss-ejb-to-rest
#     citrus-tests-agent           citrus-tests
#     jboss-eap-7-to-8-plan-agent  jboss-eap-7-to-8/plan-agent-image (registry.redhat.io/mta base)
#
# Usage:
#   ./build-skill-images.sh [--registry quay.io] [--org <quay-org>] \
#       [--tag <tag>] [--images <name,name,...>] [--push] [--verify] [--dry-run]
#
# Examples:
#   # build every image, tag 8.3.1 + latest, no push
#   ./build-skill-images.sh --org telco-coe-emea
#
#   # build and push two images
#   ./build-skill-images.sh --org telco-coe-emea --tag 8.3.1 --push \
#       --images jboss-eap-7-to-8-skills,migiq-agent
#
# Prerequisites:
#   podman login -u <service-account-username> registry.redhat.io   # UBI/MTA bases
#   podman login -u <quay-username> quay.io                         # push target
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

REGISTRY="quay.io"
ORG=""
TAG="$(date +%Y%m%d)"
PUSH=0
VERIFY=0
DRY_RUN=0
SELECTED=""

# name|Containerfile path|build context|description
# Build context is relative to SCRIPT_DIR; the migiq agent image needs the
# agents dir itself (its Containerfile COPYs skills/ from it).
IMAGES=(
  "jboss-eap-7-to-8-skills|jboss-eap-7-to-8/agents/skills/jboss-eap-7-to-8/Containerfile|jboss-eap-7-to-8/agents/skills/jboss-eap-7-to-8|skill image (EAP 7→8)"
  "java-8-to-17-skills|java-8-to-17/agents/skills/java-8-to-17/Containerfile|java-8-to-17/agents/skills/java-8-to-17|skill image (JDK 8→17)"
  "spring-boot-to-quarkus-skills|spring-boot-to-quarkus/agents/skills/spring-boot-to-quarkus/Containerfile|spring-boot-to-quarkus/agents/skills/spring-boot-to-quarkus|skill image (Boot→Quarkus)"
  "ant-to-maven-skills|ant-to-maven/agents/skills/ant-to-maven/Containerfile|ant-to-maven/agents/skills/ant-to-maven|skill image (Ant→Maven)"
  "migiq-agent|migiq/agents/Containerfile|migiq/agents|MigIQ multi-skill agent image"
  "rhda-agent|rhda/Containerfile|rhda|RHDA MCP agent image"
  "app-dependency-map-agent|app-dependency-map/Containerfile|app-dependency-map|app dependency map agent image"
  "jboss-ejb-to-rest-agent|jboss-ejb-to-rest/Containerfile|jboss-ejb-to-rest|EJB-to-REST agent image"
  "citrus-tests-agent|citrus-tests/Containerfile|citrus-tests|Citrus test authoring agent image"
  "jboss-eap-7-to-8-plan-agent|jboss-eap-7-to-8/plan-agent-image/Containerfile|jboss-eap-7-to-8/plan-agent-image|EAP 7→8 plan-stage agent image"
)

usage() { grep '^# Usage:' -A 2 "$0" | head -4; exit 1; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --registry) REGISTRY="$2"; shift 2 ;;
    --org)      ORG="$2"; shift 2 ;;
    --tag)      TAG="$2"; shift 2 ;;
    --images)   SELECTED="$2"; shift 2 ;;
    --push)     PUSH=1; shift ;;
    --verify)   VERIFY=1; shift ;;
    --dry-run)  DRY_RUN=1; shift ;;
    -h|--help)  usage ;;
    *) echo "Unknown option: $1" >&2; usage ;;
  esac
done

if [[ -z "$ORG" ]]; then
  echo "ERROR: --org is required (your quay.io organization, e.g. telco-coe-emea)" >&2
  usage
fi

run() {
  echo "+ $*"
  [[ "$DRY_RUN" -eq 1 ]] || "$@"
}

FAILED=()
BUILT=()

for entry in "${IMAGES[@]}"; do
  IFS='|' read -r name containerfile context desc <<< "$entry"

  if [[ -n "$SELECTED" ]]; then
    IFS=',' read -ra wanted <<< "$SELECTED"
    keep=0
    for w in "${wanted[@]}"; do [[ "$w" == "$name" ]] && keep=1; done
    [[ "$keep" -eq 1 ]] || continue
  fi

  # Resolve Containerfile + context paths.
  cf="$SCRIPT_DIR/$containerfile"
  ctx="$SCRIPT_DIR/$context"

  if [[ ! -f "$cf" ]]; then
    echo "SKIP: $name — Containerfile not found: $cf" >&2
    FAILED+=("$name (missing Containerfile)")
    continue
  fi

  full="$REGISTRY/$ORG/$name:$TAG"
  echo ""
  echo "=== Building $name ($desc) ==="
  echo "    Containerfile: $cf"
  echo "    Context:       $ctx"
  echo "    Image:         $full"

  if ! run podman build -t "$full" -f "$cf" "$ctx"; then
    FAILED+=("$name (build)")
    continue
  fi
  # Always move the tag to the newest build, matching the README flow.
  run podman tag "$full" "$REGISTRY/$ORG/$name:latest"

  if [[ "$PUSH" -eq 1 ]]; then
    if ! run podman push "$full" "$full"; then
      FAILED+=("$name (push)")
      continue
    fi
    run podman push "$REGISTRY/$ORG/$name:latest" "$REGISTRY/$ORG/$name:latest"
  fi

  if [[ "$VERIFY" -eq 1 ]]; then
    # Discovery is filesystem-based: a SKILL.md at the image root means one
    # skill; otherwise each subdirectory with a SKILL.md is its own skill.
    # Use bash + ls, not find: the ubi9-micro base has no findutils.
    run podman run -d -ti --replace --name "skillcard-verify-$name" \
      --entrypoint='["/bin/bash","-c","while true; do sleep 30; done"]' "$full"
    if run podman exec "skillcard-verify-$name" /bin/bash -c \
        'if [ -e /skill/SKILL.md ]; then ls /skill; else ls /*/SKILL.md 2>/dev/null || echo NO-SKILL-FOUND; fi'; then
      run podman kill "skillcard-verify-$name"
      run podman rm "skillcard-verify-$name"
    else
      echo "WARN: could not inspect $name for SKILL.md files" >&2
      run podman kill "skillcard-verify-$name"
      run podman rm "skillcard-verify-$name"
    fi
  fi

  BUILT+=("$full")
done

echo ""
echo "=== Summary ==="
if [[ "${#BUILT[@]}" -gt 0 ]]; then
  for img in "${BUILT[@]}"; do echo "  OK: $img"; done
fi
if [[ "${#FAILED[@]}" -gt 0 ]]; then
  for f in "${FAILED[@]}"; do echo "  FAILED: $f" >&2; done
  exit 1
fi
echo "Done. Point the SkillCard/Agent CRs at $REGISTRY/$ORG/<name>:$TAG to consume them."
