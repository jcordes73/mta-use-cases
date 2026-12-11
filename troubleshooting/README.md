Prerequisite: `OPENAI_HOST` must be set (used as the default destination by the helper), e.g.
```bash
export OPENAI_HOST=maas.apps.ocp.cloud.rhai-tmm.dev
```
Create the mtu-test pod
```bash
oc apply -f mtest-pod.yaml
oc wait --for=condition=Ready pod/mtu-test --timeout=120s
```
Find which hop caps the size
The helper runs bounded tracepath (starting at the interface MTU) and analyzes
the output: identifies the hop that lowers the PMTU, unanswered hops
(firewalls), and whether the destination was reached. It then re-runs
tracepath at the lowest MTU identified to confirm the path is clean there.
If it ends before the destination, rerun with `MAX_HOPS=30` rather than
assuming nothing caps the path.
```bash
./analyze-tracepath.sh
```
Delete the mtu-test pod
```bash
oc delete pod mtu-test
```

## Keycloak: firstName/lastName required in the user profile

The MTA realm's user profile declares `firstName` and `lastName` as required
attributes (`"required": {"roles": ["user"]}`), so users are forced to fill
them in when completing their Keycloak profile. The `KeycloakRealmImport`
manifest (`mta-ui/mta-realm-import.yaml`) cannot carry the user profile
configuration — in Keycloak 26 the declarations live in a separate store
managed via the `/users/profile` admin endpoint, not part of the
`RealmRepresentation` — so the change must be applied to the running realm and
re-applied after a cluster rebuild.

To check the current configuration, query the Admin REST API from the
`mta-ui` pod (the Keycloak pod has no `curl`, and `kcadm.sh --insecure` does
not bypass the PKIX trust check for the self-signed serving cert). Note that
at the point of the guide where this fix is needed (right after the Keycloak
realm import) the MTA stack is not deployed yet — there is no `mta-ui`
deployment to exec into. Run the same calls from a throwaway helper pod in
the namespace instead (either variant below works; the Keycloak service DNS
name is reachable from any pod in the cluster):

```bash
KC_PASS=$(oc get secret mta-keycloak-rhbk -n openshift-mta -o jsonpath='{.data.password}' | base64 -d)
oc delete pod kc-profile-fix -n openshift-mta --ignore-not-found
oc run kc-profile-fix --rm -i --restart=Never -n openshift-mta \
  --env="KC_PASS=$KC_PASS" \
  --image=curlimages/curl:latest --command -- sh -c '
TOKEN=$(curl -sk https://mta-rhbk-service.openshift-mta.svc:8443/auth/realms/master/protocol/openid-connect/token \
  -d grant_type=password -d client_id=admin-cli -d username=admin -d password="$KC_PASS" \
  | sed -n "s/.*\"access_token\":\"\([^\"]*\)\".*/\1/p")
curl -sk -H "Authorization: Bearer $TOKEN" \
  "https://mta-rhbk-service.openshift-mta.svc:8443/auth/admin/realms/mta/users/profile"'
```

```bash
KC_PASS=$(oc get secret mta-keycloak-rhbk -n openshift-mta -o jsonpath='{.data.password}' | base64 -d)
oc delete pod kc-profile-fix -n openshift-mta --ignore-not-found
oc run kc-profile-fix --rm -i --restart=Never -n openshift-mta \
  --env="KC_PASS=$KC_PASS" \
  --image=quay.io/konveyor/agent-java:latest --command -- python3 -c '
import json, os, ssl, urllib.request
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
KC = "https://mta-rhbk-service.openshift-mta.svc:8443/auth"

def token():
    data = "&".join(f"{k}={v}" for k, v in dict(grant_type="password", client_id="admin-cli",
        username="admin", password=os.environ["KC_PASS"]).items()).encode()
    with urllib.request.urlopen(KC + "/realms/master/protocol/openid-connect/token", data=data, context=CTX) as r:
        return json.loads(r.read())["access_token"]

t = token()
req = urllib.request.Request(KC + "/admin/realms/mta/users/profile", headers={"Authorization": "Bearer " + t})
with urllib.request.urlopen(req, context=CTX) as r:
    profile = json.loads(r.read())

for a in profile["attributes"]:
    if a["name"] in ("firstName", "lastName") and "required" in a:
        del a["required"]

req = urllib.request.Request(KC + "/admin/realms/mta/users/profile", method="PUT",
    data=json.dumps(profile).encode(),
    headers={"Authorization": "Bearer " + t, "Content-Type": "application/json"})
with urllib.request.urlopen(req, context=CTX) as r:
    print("PUT:", r.status)
' 2>&1 | grep -vE "^(pod|If you don|Warning)"
```

Once the MTA stack is deployed (`deploy/mta-ui` exists), the exec-based
variant below does the same without a helper pod. Beware of hand-rolled
`sed` rewrites of the profile JSON: the field order in the response puts
`required` after `validations`/`permissions`, so a pattern anchored to
`"name":"firstName","required"` silently matches nothing and the `PUT`
writes the config back unchanged (observed live) — parse it properly with
`jq`/`python` as below. To check the current configuration from the
`mta-ui` pod:

```bash
KC_PASS=$(oc get secret mta-keycloak-rhbk -n openshift-mta -o jsonpath='{.data.password}' | base64 -d)
oc exec deploy/mta-ui -n openshift-mta -- bash -c "
TOKEN=\$(curl -sk https://mta-rhbk-service.openshift-mta.svc:8443/auth/realms/master/protocol/openid-connect/token -d grant_type=password -d client_id=admin-cli -d username=admin -d password='$KC_PASS' | sed -n 's/.*\"access_token\":\"\([^\"]*\)\".*/\1/p');
curl -sk -H \"Authorization: Bearer \$TOKEN\" 'https://mta-rhbk-service.openshift-mta.svc:8443/auth/admin/realms/mta/users/profile'"
```

Each attribute carries a `required` field with the roles it is mandatory for.
Remove the flag from `firstName`/`lastName` by fetching the config, deleting
their `required` fields with `jq`, and PUT-ing the full object back:

```bash
KC_PASS=$(oc get secret mta-keycloak-rhbk -n openshift-mta -o jsonpath='{.data.password}' | base64 -d)
oc exec deploy/mta-ui -n openshift-mta -- bash -c "
TOKEN=\$(curl -sk https://mta-rhbk-service.openshift-mta.svc:8443/auth/realms/master/protocol/openid-connect/token -d grant_type=password -d client_id=admin-cli -d username=admin -d password='$KC_PASS' | sed -n 's/.*\"access_token\":\"\([^\"]*\)\".*/\1/p');
curl -sk -H \"Authorization: Bearer \$TOKEN\" 'https://mta-rhbk-service.openshift-mta.svc:8443/auth/admin/realms/mta/users/profile'" \
| jq '.attributes |= map(if .name == "firstName" or .name == "lastName" then del(.required) else . end)' \
| oc exec deploy/mta-ui -n openshift-mta -i -- bash -c "
TOKEN=\$(curl -sk https://mta-rhbk-service.openshift-mta.svc:8443/auth/realms/master/protocol/openid-connect/token -d grant_type=password -d client_id=admin-cli -d username=admin -d password='$KC_PASS' | sed -n 's/.*\"access_token\":\"\([^\"]*\)\".*/\1/p');
curl -sk -X PUT -H \"Authorization: Bearer \$TOKEN\" -H 'Content-Type: application/json' --data @- -o /dev/null -w 'PUT HTTP %{http_code}\n' 'https://mta-rhbk-service.openshift-mta.svc:8443/auth/admin/realms/mta/users/profile'"
```

The `PUT` is a full-object update — the fetched config is modified and written
back rather than a partial patch. Verify with the `GET` above: the
`firstName` and `lastName` attributes should no longer carry a `required`
field, while `username`/`email` keep their existing settings.

## Jira (Hub tracker): integration pitfalls

The Jira tracker integration (see "Issue Tracking (Jira integration)" in the
main README) surfaced four distinct failure modes. All of them surface through
the same place: the tracker's stored `message` field (`GET ${MTA_URL}/hub/trackers/<id>`)
— the Hub's background manager tests trackers on a 10-second (disconnected) /
60-second (connected) cycle and writes the last test's result there; the
`GET /trackers/{id}/projects` endpoint never tests on demand, it only replays
that stored result.

### 1. `unsupported identity kind`

The tracker package resolves the identity kind against exact string constants:
the Basic-auth kind is **`basic-auth`** (hyphenated), not `basicAuth`. An
identity with a different kind fails every connector operation. Fix: `PUT`
the identity with `kind: "basic-auth"` (full object, including `user` and
`password` — the API does not return secrets on `GET`, so fetch nothing, send
the full payload).

### 2. Connection test returns `401` although the token is valid

The connector authenticates with Basic auth `user:password` = Atlassian
account email : API token. A **401 with a valid token means the email was
empty or wrong** — e.g. the environment variable was unset when the identity
was created, which silently produces an identity with `user: ""`. Diagnose by
testing the credential pair directly, outside the cluster:

```bash
curl -k -s -o /dev/null -w "%{http_code}\n" -u "${JIRA_EMAIL}:${JIRA_API_TOKEN}" \
  "https://${JIRA_HOST}/rest/api/2/myself"
```

If this returns 200 while the tracker's message reports 401, the identity is
the problem: re-`PUT` it with the correct `user`. (The authoritative email is
also visible in the JSON returned by `https://<site>/rest/api/2/myself` from
a logged-in browser session.) Also verify the Hub pod's egress path: the Hub
routes through the Squid proxy, so the Jira host domain must be in the proxy
allowlist — a blocked host fails with `403`, not `401`.

### 3. Tickets are created but their status never syncs

Hub log (`oc logs deploy/mta-hub -n openshift-mta | grep -A1 'Failed to refresh'`)
shows: *"The requested API has been removed. Please migrate to the
/rest/api/3/search/jql API"* — Atlassian removed `/rest/api/2/search` from
Jira Cloud (changelog CHANGE-2046) while the go-jira client embedded in the
Hub still uses it for the refresh cycle. Ticket creation, the connection test,
and project browsing are unaffected. Fix: deploy the search-API rewriter
(`jira/jira-cloud-search-rewriter.yaml`) and point the tracker's URL at
`http://jira-rewriter.openshift-mta.svc:8080` — the rewriter rewrites the
removed path to `/rest/api/3/search/jql` and injects the mandatory
`fields=status` parameter (the v3 endpoint returns no fields by default).
The Hub's `NO_PROXY` covers `.svc`, so the rewriter hop bypasses Squid while
the rewriter itself talks to Jira Cloud directly.

### 4. Tracker POST rejected: `Key: 'Tracker.Name' Error:Field validation for 'Name' failed on the 'required' tag`

The `name` field is mandatory on `POST /trackers` (and distinct from the
`identity.name`). The example command in the main README includes it.


## Dev Spaces: workspace git clone fails with `Permission denied (publickey)`

The devfile's `clone-git` `postStart` command (or a manual `git clone
ssh://git@git-ssh...:443/...` in the workspace terminal) fails with
`git@git-ssh...: Permission denied (publickey)` although the TLS tunnel, the
`ProxyCommand`, and the Gitea key registration are all fine. `ssh -vv` in the
workspace shows the config being read (including
`99-git-proxy.conf`) but **no key being offered** — no `Offering public key`
line before the denial.

Root cause: the Dev Spaces server's `SshConfigConfigurator` is documented to
auto-generate an `ssh_config` key (with `IdentityFile /etc/ssh/dwo_ssh_key`)
in the `git-ssh-key` Secret, but **verified live it never runs** in this
setup — the Secret keeps only the keys it was created with, `/etc/ssh/ssh_config`
stays the stock file, and SSH offers only the default `~/.ssh/id_*` identities,
none of which Gitea knows. Fix: ship the `ssh_config` in the Secret explicitly
(see the [Git Authentication with SSH Keys](../README.md#git-authentication-with-ssh-keys)
section) — the `watch-secret` label propagates it into running workspaces,
which restart to pick up the mount. Verify with
`ssh -G git-ssh.$OPENSHIFT_APPS_DOMAIN | grep identityfile` (expect
`identityfile /etc/ssh/dwo_ssh_key`).

Two adjacent pitfalls hit while debugging:

- **scp-style `ssh git@host:443` is not a port specification** — `ssh -T
  git@host:443` treats `host:443` as the hostname, the `ProxyCommand` expands
  to `-connect host:443:22` and OpenSSL 3.5 fails with `s_client: -connect
  argument or target parameter malformed or ambiguous`. Use the `ssh://` URL
  form (`ssh://git@host:443/...`) or `ssh -p 443 git@host`.
- **The key must be registered on a Gitea account with access to the repo** —
  SSH keys authenticate as their owning user; a key that Gitea does not know
  surfaces as `Permission denied (publickey)` (as does an unoffered key per
  the root cause above), while a key that authenticates but lacks access to
  the repository returns `Repository does not exist or you do not have
  access` instead.

## MTA: analyses and discovery tasks fail or never start

Analyses in MTA are **on-demand** — no setup step triggers them automatically
(only the automatic `language-discovery`/`tech-discovery` tasks are created
per imported application). If neither the discovery tasks nor an explicitly
triggered analysis ever completes, two independent pitfalls apply, both
verified live:

### 1. `mkdir /cache/m2: permission denied` — every task pod fails

The task pods (analyzer `kantra`, `tech-discovery`, `tech-discovery` addons)
create `/cache/m2` (the shared Maven cache) at startup. If the directory does
not exist — or exists but is only writable by the creating pod's random UID —
every task fails within seconds with `mkdir /cache/m2: permission denied`
(`oc logs <task-pod> -c addon`). Note that `language-discovery` does not
touch the cache, so it succeeds while everything else fails — a
language-succeeds/tech-fails split is the tell-tale sign.

Fix: create the directory world-writable via the
`cache-pvc-inspector` deployment (the [MTA installation](../README.md#installation)
step now does both):

```bash
echo "mkdir /cache/m2 && chmod 777 /cache/m2" | oc exec deployment/cache-pvc-inspector -n openshift-mta -i -t -- bash -il
```

A plain `mkdir` is not enough: the inspector pod runs as a random UID, so the
directory it creates is owned by that UID and every other task pod (also a
random UID) is denied.

### 2. Dead task pods exhaust the scheduler's pod quota

The hub's task scheduler enforces a pod limit (10 in this deployment) counted
over **existing** task pods, including pods in `Error` or `Completed` state
that have not been reaped. When the quota is exhausted the scheduler logs

```
[task-scheduler] Task pods created. capacity=1 created=0 quota=10/10 requested=118 scheduled=0
```

and **no task is ever scheduled again** — tasks pile up in `Ready`,
`Postponed` (the `Rule:Unique` one-task-per-application policy) and
`QuotaBlocked` states, and explicitly triggered analyses sit queued
indefinitely. The failed task *records* show no error (`error: null`) because
the pods died before reporting.

Fix: delete the dead pods to free the quota — the scheduler immediately
schedules fresh pods for the queued tasks:

```bash
oc get pods -n openshift-mta | grep -E '^task-' | awk '$3=="Error"{print $1}' | \
  xargs -r oc delete pod -n openshift-mta
```

### 3. Retrying a failed task requires a new task, not a re-submit

A task in `Failed` state cannot be re-queued: `PUT /tasks/:id/submit` returns
204 but leaves the state untouched. Re-run it by creating a fresh task with
the same `kind`, `application`, and `data` (fetch the shape from
`GET /tasks/:id`) and submitting **with the task object as the PUT body** — an
empty-body `PUT /tasks/:id/submit` (or `PUT /taskgroups/:id/submit` without
the taskgroup object, as the UI sends it) fails silently or returns
`400 EOF`:

```bash
curl -k -s "${MTA_URL}/hub/tasks" -u admin:admin | jq '.[] | select(.state=="Failed")'
NEW=$(curl -k -s -X POST "${MTA_URL}/hub/tasks" -u admin:admin -H "Content-Type: application/json" \
  -d '{"name": "<app>.<id>.tech-discovery", "kind": "tech-discovery", "priority": 1,
       "application": {"id": <id>, "name": "<app>"}, "data": <data-from-the-failed-task>}')
curl -k -s -X PUT "${MTA_URL}/hub/tasks/$(echo $NEW | jq -r .id)/submit" -u admin:admin \
  -H "Content-Type: application/json" -d "$NEW"
```

Analyses are triggered the same way the UI's Analyze wizard does it: a
taskgroup of `kind: analyzer` referencing the analysis profile
(`data.profile`), submitted with `PUT /taskgroups/:id/submit` and the
taskgroup object as body.

## Dev Spaces: MTA view shows "No analysis providers are registered"

The MTA view's message means the **language extension has not registered its
analysis provider** with the MTA core extension - not that anything is
missing: `redhat.mta-java` (installed alongside `redhat.mta-core`) registers
the provider only after the Java Language Server (JDT, `redhat.java`) has
reached **Standard mode**, and it waits at most **3 minutes** for that
(`JDTLS_READY_TIMEOUT_MS`, hardcoded in the extension). It does not retry.

On a cold workspace start, JDT begins in Lightweight mode and imports the
workspace's Maven projects before switching to Standard mode. The
`jboss-quickstarts` repository alone carries ~123 Maven modules, so the
first import takes longer than the 3-minute window: the extension's log
(`Output → MTA`) shows `Java Language Server did not reach Standard mode
within 180000ms`, the provider is never registered, and every later MTA
view open shows the message - even though JDT finishes importing minutes
later.

Fix: wait for the Java import to finish (the Java language server log
stops emitting diagnostics), then run **Developer: Reload Window**. On
reload `mta-java` re-activates, sees the server already in Standard mode,
and registers the provider immediately. This is a one-time event: the JDT
workspace state persists on the per-user PVC, so subsequent workspace
starts reach Standard mode well within the window.

## Dev Spaces: MTA profile sync finds no matching hub application

The MTA IDE extension matches the workspace repository against the hub
application records **by repository URL** (it normalizes the git remote and
compares it against each record, trying ~12 scheme/user/port variations).
Two URL forms do not match, and both failure modes are silent - the
extension just logs `No Hub applications match repository URL` and skips
profile sync (no hub profiles in the IDE):

1. **Hub records carry the HTTPS web route, the workspace remote is the
   SSH clone URL.** The import template sets `https://git.<domain>/...`
   while the workspace clones via `ssh://git@git-ssh.<domain>:443/...` -
   different host names, no variation bridges them. Fix: the `clone-git`
   devfile command rewrites the remote to `PROJECT_REPO_WEB_URL` (the
   HTTPS form the hub records carry) and adds a
   `url.<ssh-base>.pushInsteadOf <web-base>` git config so pushes still go
   through the authenticated SSH transport. A full `insteadOf` rewrite
   cannot be used: git applies it to `git remote -v` output as well, so
   the extension would read the rewritten SSH URL again.

2. **Hub records carry the SSH clone URL and the hub clones for its
   analyses.** Setting the hub records to `ssh://git@git-ssh...:443/...`
   (verified live with all 123 applications) breaks every hub-side clone:
   the `gitea-ssh` Route is **TLS-passthrough on port 443**, and the
   OpenShift router selects a passthrough route by the TLS SNI in the
   ClientHello. A bare SSH handshake sends no ClientHello, so the router
   cannot match the connection to any route and closes it
   (`Connection closed by <ip> port 443` during the SSH banner exchange).
   The Dev Spaces workspaces only work because their ssh_config mounts a
   `ProxyCommand openssl s_client -quiet -connect %h:%p -servername %h`
   (the `git-ssh-proxy` Secret), which wraps the SSH stream in a TLS
   ClientHello carrying the SNI. The hub's clone addon has no such
   wrapper, so hub records must stay on the HTTPS web route (which also
   clones anonymously).

The resolution is the URL split of fix 1: hub records and the workspace
remote both read the HTTPS web URL; SSH remains the push transport via
`pushInsteadOf`.

3. **The workspace folder is the repository root, and multiple hub
   applications carry a repository path.** After the URL matches, the
   extension disambiguates by the workspace folder's path relative to the
   git repository root and fails with `Multiple Hub applications found for
   this repository, but workspace is at repository root` (the import
   template sets a Repository Path per application, so 123 applications
   match the quickstarts URL). The extension also supports a **single
   workspace folder only** - it uses `workspaceFolders[0]` for analysis and
   profile sync and warns that multi-root workspaces are unsupported, so
   adding an application subfolder as a *second* folder does not help.
   Fix: open the application subfolder (e.g. `/projects/jboss-quickstarts/
   helloworld`) as the first workspace folder - its relative path
   (`helloworld`) matches that application's repository path and the sync
   downloads its hub profiles. The devfile's `clone-git` does this via the
   `PROJECT_REPO_PATH` variable of the clone-config Secret (verified live:
   with `helloworld` as the first folder the sync matches and profiles
   download; with the repo root open it fails).

## Agentic run: sandbox fails on the LLM connection although the Gateway is `Ready`

The Konveyor Gateway's connectivity probe runs `curl -sk` — certificate
verification is disabled — so `Ready=True` / `connectionVerified=true` says
nothing about the endpoint's TLS chain. If the LLM endpoint presents a
certificate signed by a private CA, the Gateway still verifies fine and the
failure only surfaces at run time, when the agent runtime (goose) inside the
sandbox pod enforces TLS for the first time. The run fails with a provider
error like `certificate signed by unknown authority` (visible in the sandbox
pod's termination message / `oc logs <sandbox-pod> -n openshift-mta`), while
the `AgentRun` phases may still report `Succeeded` — check the pod, not just
the run status.

Two look-alikes to rule out first, both of which have appeared in practice:

1. **Hub API token failure, not TLS**: a sandbox terminating with
   `hub resolution: fetch app: GET /applications/<id> failed: 401` and a body
   of `Token [...] not-authenticated: token not recognized` is a stale Hub
   credential (the harness resolves the application from the Hub before the
   first LLM call) — rotate/refresh the Hub API key, no certificate work
   applies.
2. **Endpoint unreachable, not TLS**: `curl exit 6/7/28`-style transport
   errors (DNS, refused, timeout) are egress/proxy problems, e.g. a missing
   proxy allowlist entry in disconnected environments.

To confirm a TLS trust problem, test the endpoint's chain the way the sandbox
sees it — from inside the cluster, with verification on (the `mta-hub` pod has
`curl`; `401` with `ssl_verify=0` means the chain verifies and only the auth
header was missing, while `curl exit 60` means verification failed):

```bash
# deliberately WITHOUT -k: this command tests certificate verification
# itself (curl exit 60 / ssl_verify_result) — -k would defeat the check
oc exec -n openshift-mta deploy/mta-hub -- \
  curl -s -o /dev/null -w '%{http_code} ssl_verify=%{ssl_verify_result}\n' \
  --max-time 15 https://${OPENAI_HOST}/v1/models
```

The served chain (the last certificate is the root to install) is:

```bash
echo | openssl s_client -connect ${OPENAI_HOST}:443 -servername ${OPENAI_HOST} -showcerts 2>/dev/null \
  | awk '/BEGIN CERT/,/END CERT/{print}' > /tmp/llm-chain.pem
```

For the fix, follow the *Trusting a private root CA on the LLM endpoint*
step of the main README (bake the CA into the agent image, or mount it per
run via `spec.env` + `spec.fileMounts`). When verifying the fix, remember the
env-var trap: `curl` honors `CURL_CA_BUNDLE`, not `SSL_CERT_FILE`; Go
additionally merges `SSL_CERT_FILE` with the default certificate directories
(golang/go#79496), so restrict `SSL_CERT_DIR` too when testing with Go.

## ODF: StorageCluster stuck in `Error`/`Initializing` — `ocs-storagecluster-cephfs` never appears

During a fresh internal-mode ODF install, OLM can fail to generate the
`ocs-client-operator-config` ConfigMap (and `ocs-client-operator-webhook-server`
Service) while installing the `ocs-client-operator` CSV. The ocs-operator's
StorageCluster reconcile then aborts at its client-config checkpoint — right
after *prometheus rules deployed* and **before creating the CephFilesystem** —
so no MDS pods are ever scheduled and the `ocs-storagecluster-cephfs` storage
class never appears. The StorageCluster reports:

```text
ReconcileComplete=False: Error while reconciling: ConfigMap "ocs-client-operator-config" not found
Available=False: Initializing StorageCluster
```

Ceph core (mons/mgrs/OSDs) is healthy in this state — check `cephfilesystem`
and MDS pods to confirm the reconcile is stuck at the checkpoint:

```bash
oc -n openshift-storage get cephfilesystem   # empty = reconcile never reached FS creation
oc -n openshift-storage get pods | grep mds  # 0 MDS pods
```

### Fix

Create the two resources manually (documented in the IBM support note *ODF
Client operator stuck in Installing state* — ibm17255373); the ConfigMap is
legitimately empty:

```bash
cat <<'EOF' | oc create -n openshift-storage -f -
apiVersion: v1
kind: Service
metadata:
  annotations:
    service.beta.openshift.io/serving-cert-secret-name: webhook-cert-secret
  name: ocs-client-operator-webhook-server
spec:
  ports:
  - name: https
    port: 443
    protocol: TCP
    targetPort: 7443
  selector:
    app: ocs-client-operator
  type: ClusterIP
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: ocs-client-operator-config
EOF
```

The next StorageCluster reconcile creates the CephFilesystem, MDS pods come
up, and the storage class appears within a few minutes. Note that the CSV
upgrade of `ocs-operator` itself stays `Pending` with *not upgradeable:
Initializing StorageCluster* until the cluster is `Ready` — that is by design
and resolves on its own once the fix lands; don't force it.

## MTA: operator stuck in leader-election loop after applying `allow-egress-to-image-registry`

The `mta-ui/allow-egress-to-image-registry.yaml` NetworkPolicy uses an
empty `podSelector: {}` — it selects **every pod in `openshift-mta`**,
including the `mta-operator` itself. That is harmless *after* the Tackle
stack is deployed, because the operator then also selects its pods with the
`mta-egress` default-deny policy (egress 443/80/6443/8443/8081/8082) and
NetworkPolicy rules from multiple policies selecting the same pod are a
**union**. But if the policy is applied *before* the stack exists (or if
`mta-egress` is missing), the registry policy is the *only* egress policy,
and all other egress — including the Kubernetes API endpoint — is denied.

Symptom — the operator pod can't acquire its lease, `oc wait` on the
`mta-ui`/`mta-hub`/... deployments times out, and the Tackle CR sits in
`Running reconciliation` forever:

```text
E1123 06:57:26 ... error retrieving resource lock openshift-mta/mta-operator:
Get "https://172.30.0.1:443/apis/coordination.k8s.io/v1/namespaces/openshift-mta/leases/mta-operator":
dial tcp 172.30.0.1:443: i/o timeout
```

### Fix

Delete the policy and re-apply it only once the Tackle stack (and its
`mta-egress` policy) is up — the README's own ordering, which puts the
policy in the agentic section, *after* the stack installation:

```bash
oc delete netpol allow-egress-to-image-registry -n openshift-mta
# after the stack is Ready:
cat mta-ui/allow-egress-to-image-registry.yaml | envsubst | oc apply -f -
```

The operator recovers on its own leader-election retry (~30 s), then
reconciles the Tackle CR and the deployments appear.

## ODF 4.22: CSI pods missing — PVCs stuck in `ExternalProvisioning`, `mta-hub` never schedules

In ODF 4.22 the CSI drivers are deployed by the `ceph-csi-operator` from
`Driver` custom resources (`csi.ceph.io/v1`). If the handover between the
ocs-operator and the ceph-csi-operator stalls (observed on a fresh install
where the `ocs-operator` CSV upgrade to 4.22.9 sat `Pending` behind an
initializing StorageCluster), **no `Driver` CRs are ever created** and
consequently no `ctrlplugin` deployments / `nodeplugin` daemonsets exist —
for *either* driver. Ceph itself is healthy (`HEALTH_OK`, CephFilesystem
`Ready`, MDS pods running, rook has created the csi cephx secrets and the
`csi` subvolume group), but nothing provisions volumes:

```bash
oc -n openshift-storage get pods | grep -c csi        # 0 csi-* pods (only the operators)
oc -n openshift-storage get drivers.csi.ceph.io       # empty
# PVC events show:
#   ExternalProvisioning: waiting for a volume to be created by 'openshift-storage.cephfs.csi.ceph.com'
```

Any pod that needs a Ceph PVC is then unschedulable — e.g. `mta-hub`
(`PersistentVolumeClaim "mta-cache-volume-claim" not found`), which also
blocks the gp3-csi PVCs via `WaitForFirstConsumer`.

### Fix

Create the two `Driver` CRs manually. The names must match the provisioner
prefixes the storage classes reference (`openshift-storage.cephfs.csi.ceph.com`,
`openshift-storage.rbd.csi.ceph.com`), and the CRs live in the same namespace
as the existing `CephConnection`/`ClientProfile` (`openshift-storage`) — the
operator associates them by namespace:

```bash
cat <<'EOF' | oc apply -n openshift-storage -f -
apiVersion: csi.ceph.io/v1
kind: Driver
metadata:
  name: openshift-storage.cephfs.csi.ceph.com
  namespace: openshift-storage
---
apiVersion: csi.ceph.io/v1
kind: Driver
metadata:
  name: openshift-storage.rbd.csi.ceph.com
  namespace: openshift-storage
EOF
```

The ceph-csi-operator immediately creates the `*-ctrlplugin` deployments and
`*-nodeplugin` daemonsets; within a few minutes the pending PVCs bind and the
blocked pods schedule. The Driver spec has no required fields (default images
apply), and the operator owns the created workloads' lifecycle from then on.

## Agentic run: the stage wrote its files but the target branch has no commits

The plan (or execute) stage logs success and wrote its output (e.g.
`docs/plan.md`), but the target branch on the git server has no new commit —
the next stage, which starts by cloning that branch, cannot see the files and
the workflow delivers nothing.

Root cause: the harness pushes **committed** work only — a stage that ends
without commits pushes nothing, by design. The stage skills describe
committing, but the model's own finish condition can stop at "the file is
written", and nothing enforces a final commit.

Fix: the `commit-when-done` rule — a `SkillCard` with `spec.type: rule`,
which is always-loaded and injected into every stage prompt ahead of the
skill instructions (a `type: skill` card is read on demand, so a commit
instruction there is easy for the model to skip once it considers its task
done). It is plain cluster YAML, no image rebuild; shipped at
`mta-ui/agentic-rules/commit-when-done.yaml` and referenced from all three
`jboss-eap-7-to-8` agents' `spec.skillCards`:

```bash
oc apply -f mta-ui/agentic-rules/commit-when-done.yaml
```

## Agentic run: verify stage fails in seconds with a shell syntax error — Maven never starts

The verify stage exits 2 after ~0s. The log shows the run's verification
command handed to `sh` verbatim — including any parenthesized prose, e.g.
`mvn clean package -DskipTests (then without -DskipTests ...)`. `sh` dies on
the `(`; Maven never starts, and the failure looks like a build failure but
is a shell syntax error.

Root cause: the harness passes the verification command to a shell
unmodified — there is no parsing or splitting of "(then ...)"-style
instructions.

Upstream: [agentic-controller#359](https://github.com/konveyor/agentic-controller/issues/359).

Workaround: keep the run's verification command paren-free — a plain Maven
invocation (`mvn clean package -DskipTests`), with any additional steps as
separate commands.

## Agentic run: a Gerrit-hosted application repository cannot receive the result

The run clones the application fine but can never deliver its result, on any
stage.

Root cause (upstream
[RFE agentic-controller#360](https://github.com/konveyor/agentic-controller/issues/360)):

- The push refspec is hardcoded in `harness/internal/git/git.go` (`Push`):
  `refs/heads/%s:refs/heads/%s`. On Gerrit a normal user cannot create refs
  under `refs/heads/` — contribution pushes go to `refs/for/<target>` and
  must carry a `Change-Id: I<uuid>` trailer — so the push is rejected and no
  stage can hand its work to the next one.
- The agent cannot push in the harness's place: the git credentials built
  from the Hub identity exist only inside the harness process; nothing
  provisions them into the sandbox, so a rule cannot delegate the push
  either.
- Stage chaining depends on the branch existing on the remote:
  `CheckoutBranch` creates the next stage's local branch from
  `origin/<branch>`.

What a fix has to decide (per the RFE):

- Where the push target is configured (Agent, AgentRun, or the application),
  and whether `refs/for/%target` is a mode of its own or one instance of a
  configurable refspec.
- Change-Id generation: go-git does not run the `commit-msg` hook, so the
  harness would append the trailer itself — the trailer is
  `Change-Id: I<uuid>`, so it is doable in-process.
- Stage continuity — the part with real design in it: `refs/for/` opens a
  change for review, it does not create a ref the next stage can clone.
  Either the working branch goes somewhere the server allows (a namespace
  the admin opens for runs), or the stages chain without the remote and the
  review opens once, at the end.

Related upstream work: [#240](https://github.com/konveyor/agentic-controller/issues/240)
/ [#355](https://github.com/konveyor/agentic-controller/pull/355) (SSH auth
in the harness — the prerequisite this builds on) and
[#354](https://github.com/konveyor/agentic-controller/issues/354) (SSH host
key verification).

Workaround until then: mirror the Gerrit project to a Gitea/GitHub-style
git server (this PoC's [Gitea setup](README.md#gitea-installation)) and
point the Hub application record at the mirror; sync the resulting
migration branch back to Gerrit manually after the run.

## Agentic run: spurious "dirty git state" warning on every plan stage

The stage-end log warns about uncommitted paths even though the agent
committed everything it changed.

Root cause: the harness itself writes `.konveyor/analysis.json` into the
repository before the agent runs and never commits it, so the stage-end
check always counts that path as uncommitted — the warning fires on
basically every plan stage.

Upstream: [agentic-controller#257](https://github.com/konveyor/agentic-controller/issues/257).

Action: ignore the warning when it lists only harness-generated paths
(`.konveyor/*`). A warning listing agent-authored files is real — see
[the commit-when-done rule](#agentic-run-the-stage-wrote-its-files-but-the-target-branch-has-no-commits).

## Agentic run: multi-module Maven builds — what to watch

Nothing here is a single diagnosed failure; these are the failure modes that
appear as module counts grow (verified behaviors from a two-module `-SNAPSHOT`
reactor against a cold local repository):

- **Cold `~/.m2` in every stage pod**: each stage runs in a fresh Sandbox,
  so plugins and dependencies re-download every stage. For large reactors
  this is a lot of downloading before any build output.
- **Inter-module `-SNAPSHOT` dependencies resolve from the reactor only in a
  root build**: `mvn package` from the repository root resolves sibling
  modules with no remote fetches, but the same build from a single module's
  directory fails immediately on resolving its siblings. Make the plan build
  from the repository root (rule/plan-review material).
- **Parent POMs or snapshot dependencies in an internal Nexus**: these need
  a `settings.xml` (the Hub's `maven`-kind identity, see
  [Configure Maven settings](README.md#configure-maven-settings)) **plus**
  egress from the sandbox namespace to the Nexus host.
- **The harness re-runs the build itself after the agent**, with default
  timeouts of 10m per command and 30m total. For big reactors, raise them on
  the run's `spec.env`:
  `HARNESS_VERIFY_TIMEOUT_SECONDS` / `HARNESS_VERIFY_TOTAL_TIMEOUT_SECONDS`.

## Gitea: Keycloak SSO account linking renders an empty page (SSO-only mode)

**Symptom**: after signing in via the Keycloak button with an email that
matches an existing Gitea-local account, Gitea shows the
*"Sign In to Authorize Linked Account"* page with **no form fields** —
nothing to fill in, no button. The linking cannot be completed.

**Cause**: Gitea 1.27 template interaction. The account-linking page
(`templates/user/auth/link_account.tmpl`) reuses
`templates/user/auth/signin_inner.tmpl`, whose sign-in form is entirely
wrapped in `{{if .EnablePasswordSignInForm}}`. With the repo's SSO-only
sign-in (`gitea/values-keycloak.yaml`: `service.ENABLE_PASSWORD_SIGNIN_FORM:
false`) the linking page renders the tab menu but zero inputs — the setting
meant to hide the login form also removes the inputs the linking flow needs.

**Fix**: temporarily re-enable the password form, complete the linking, then
restore. The stack is `values.yaml + values-keycloak.yaml` (add
`values-proxy.yaml` in disconnected environments) with the chart pinned:

```bash
export OPENSHIFT_APPS_DOMAIN=$(oc get ingresses.config.openshift.io cluster -o jsonpath='{.spec.domain}')
export KEYCLOAK_GITEA_CLIENT_SECRET=$(oc -n openshift-mta get secret mta-keycloak-rhbk -o jsonpath='{.data.password}' >/dev/null; \
  # the gitea client secret as imported by the realm import (mta-ui/mta-realm-import.yaml)
  echo gitea-client-secret)

# 1. override with the form enabled
printf 'gitea:\n  config:\n    service:\n      ENABLE_PASSWORD_SIGNIN_FORM: true\n' > /tmp/values-link-tmp.yaml
helm upgrade -n gitea gitea gitea-charts/gitea --version 12.7.0 \
  -f <(envsubst < gitea/values.yaml) \
  -f <(envsubst < gitea/values-keycloak.yaml) \
  -f /tmp/values-link-tmp.yaml
oc -n gitea rollout restart deploy/gitea && oc -n gitea rollout status deploy/gitea --timeout=300s

# 2. in the browser: Keycloak button -> realm credentials -> the linking page
#    now shows the form -> enter the LOCAL account's username/password
#    (e.g. gitea-admin/giteaftw!). Linking is stored; one-time per identity.

# 3. restore SSO-only sign-in
helm upgrade -n gitea gitea gitea-charts/gitea --version 12.7.0 \
  -f <(envsubst < gitea/values.yaml) \
  -f <(envsubst < gitea/values-keycloak.yaml)
oc -n gitea rollout restart deploy/gitea && oc -n gitea rollout status deploy/gitea --timeout=300s
```

Verify the toggle took effect before pointing the user at the page:

```bash
pod=$(oc -n gitea get pod -l app.kubernetes.io/name=gitea -o jsonpath='{.items[0].metadata.name}')
oc -n gitea exec $pod -- grep -i PASSWORD_SIGNIN /data/gitea/conf/app.ini
```

**Related**: the `gitea-admin` Keycloak user (SSO identity for the Gitea
admin account) is created by the realm import (`mta-ui/mta-realm-import.yaml`).
Its email must match the Gitea-local account's email — that is what triggers
the linking page instead of auto-creating a second, unprivileged account.
