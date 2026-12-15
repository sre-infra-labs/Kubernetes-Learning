# Headlamp (Docker)

Runs the Headlamp Kubernetes web UI in a container on Ryzen 9. It can manage several clusters at once, for example the kubeadm cluster on the KVM VMs (`kubecontrol`) and minikube on Ryzen 9.

## How it fits together

- `kubeconfigs/src/`: one kubeconfig file per cluster. You copy these in. They are never committed to git.
- `merge-kubeconfigs.sh`: combines them into `kubeconfigs/merged.yaml`, which Headlamp reads.
- `compose.yml`: runs Headlamp on the existing `lab-network` Docker network.
- The container runs as your user (uid 1000 by default) so it can read `merged.yaml`, which is mode `600`.

## Prerequisites

- Docker and Docker Compose on Ryzen 9.
- The external network `lab-network`. Check with `docker network ls | grep lab-network`. If it is missing, create it with `docker network create lab-network`.
- `kubectl` on Ryzen 9. Needed to export the minikube kubeconfig.
- minikube, if you want to manage it.
- Network access from Ryzen 9 to each cluster's API server, for example `https://<api-ip>:6443`.

## Setup from scratch

Run these commands from the `headlamp-docker/` folder. The folder name must be `headlamp-docker`, because the volume name is based on it.

1. **Create your settings file.**

   ```bash
   cp .env.example .env
   nano .env          # restart policy, image tag, port, bind address
   ```

2. **Check your user IDs and match them in `compose.yml`.**

   ```bash
   id -u; id -g
   ```

   The default is `user: "1000:1000"`. If your numbers differ, edit `user:` in `compose.yml` to match.

3. **Create the data volume owned by that user.** Do this before the first start.

   ```bash
   docker run --rm -v headlamp-docker_headlamp-data:/data alpine chown -R 1000:1000 /data
   ```

   Use the same numbers as step 2. Docker creates the volume if it does not exist. The volume is empty at this point, so changing its owner is safe.

4. **Copy the admin kubeconfig from the kubeadm control plane.**

   ```bash
   scp <user>@192.168.100.57:.kube/config kubeconfigs/src/kube-config-kubecontrol.yaml
   ```

   The file's `server:` address should be `https://192.168.100.57:6443`, the host-only address of kubecontrol. Check it with `grep server: kubeconfigs/src/kube-config-kubecontrol.yaml`. Step 9 checks that the container can reach it.

5. **(Optional) Export the minikube kubeconfig.** Skip this if you don't use minikube.

   ```bash
   minikube start     # only if it is stopped
   kubectl config view --minify --flatten --context minikube > kubeconfigs/src/kube-config-minikube.yaml
   ```

   `--flatten` embeds the certificates, so the file does not depend on `~/.minikube/`.

6. **Merge the kubeconfigs and start the container.**

   ```bash
   ./merge-kubeconfigs.sh
   docker compose up -d
   ```

7. **(Only if you use minikube) Start minikube before `docker compose up`.**

   `compose.yml` attaches the container to the `minikube` Docker network, so nothing else is needed. That network exists only while minikube runs. If `docker compose up` fails with `network minikube not found`, run `minikube start` first. See [Minikube notes](#minikube-notes).

8. **Open Headlamp** at `http://<ryzen9-lan-ip>:4466`. Use your `HEADLAMP_PORT` if you changed it. Every cluster from `merged.yaml` should appear.

9. **Verify.**

   ```bash
   # Expect one "Proxy setup" line per cluster and no "level":"error" lines
   docker logs headlamp 2>&1 | grep -E 'Proxy setup|"level":"error"'

   # Check the kubeadm API from the lab network
   docker run --rm --network lab-network curlimages/curl -sk https://<api-ip>:6443/version

   # Check minikube from its network (only if you use it)
   docker run --rm --network minikube curlimages/curl -sk https://192.168.49.2:8443/version

   # Check network/ip for each container
   docker network inspect minikube lab-network --format '{{.Name}}:{{"\n"}}{{range .Containers}}  {{.Name}}  {{.IPv4Address}}{{"\n"}}{{end}}'

   # Check network/ip for a single container
   docker inspect headlamp --format '{{range $net, $conf := .NetworkSettings.Networks}}{{$net}}  {{$conf.IPAddress}}{{"\n"}}{{end}}'
   ```

   Each API check should return the Kubernetes version as JSON.

## Add or change a cluster

1. Copy its kubeconfig into `kubeconfigs/src/`. Give each file its own name.
2. Run `./merge-kubeconfigs.sh`.
3. Run `docker compose restart headlamp`.
4. If the cluster runs on a Docker network, connect the container to that network, as in step 7.

If you rebuild a cluster, its admin kubeconfig changes. Delete the old file from `kubeconfigs/src/`, copy the new one in, then run the merge script and restart Headlamp. Otherwise two files define the same context name and one overwrites the other.

Each cluster needs a unique context name. Two clusters with the same name, such as `kubernetes-admin@kubernetes`, overwrite each other in the merged file. The kubeadm admin context is `kubernetes-admin@kubernetes`. The minikube context is `minikube`.

## Minikube notes

- minikube's network is `minikube` (`192.168.49.0/24`). Its API is at `192.168.49.2:8443`.
- `compose.yml` attaches Headlamp to the `minikube` network on every `docker compose up`, so the connection survives restarts and recreates. To attach a container that was started another way, run `docker network connect minikube headlamp`.
- If minikube is stopped, its network is removed and its cluster is unavailable in Headlamp. Run `minikube start`, then `docker compose up -d`.
- If you run `minikube delete` and then `minikube start`, the IP address and certificates can change. Repeat steps 5 and 6.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Logs show `open /kube/merged.yaml: permission denied`, and no clusters appear | The container user does not match the owner of `merged.yaml`. | Compare `docker exec headlamp id` with `ls -ln kubeconfigs/merged.yaml`. Fix `user:` in `compose.yml` and the volume owner (step 3). Keep `merged.yaml` at mode `600`. Do not make it world-readable. |
| Logs show `mkdir /.config: permission denied` | The container has no writable home directory. | `compose.yml` must set `HOME=/data`. |
| UI shows `Failed to get authentication information: Request timed-out`, or logs show `proxy error: dial tcp ...: i/o timeout` | Headlamp cannot reach that cluster's API. | Run the API check from step 9 for that cluster. For minikube, check step 7. For kubeadm, check that Ryzen 9 can route to the `server:` address. |
| Merge script warns about `exec:` auth plugins | The container has no cloud CLIs, so the plugin cannot run. | Use a token or certificate-based kubeconfig for that cluster. |

## Cloud clusters

The container has no `aws`, `az` or `gcloud` CLI. Kubeconfigs that use an `exec:` auth plugin will not work. The merge script warns about these. Use a token-based kubeconfig for each cluster instead.

## Ports, restart policy and upgrades

- Change the port, `RESTART_POLICY` or image tag in `.env`, then run `docker compose up -d`.
- Upgrade: `docker compose pull && docker compose up -d`. Then repeat step 7 if you use minikube.
- Stop: `docker compose down`. This keeps the data volume. Do not add `-v`, which deletes it.

## Backup the data

```bash
docker run --rm -v headlamp-docker_headlamp-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/headlamp-data.tgz -C /data .
```

The volume name includes the Compose project name, which is the folder name `headlamp-docker`. Check it with `docker volume ls`.

## Firewall

Docker publishes ports through its own iptables rules, and ufw does not filter them. A `ufw allow` rule won't limit Headlamp.

Limit it in one of two ways:

- **Bind to the LAN address only.** Set `HEADLAMP_BIND` in `.env` to Ryzen 9's LAN IP, for example `192.168.29.5`, then run `docker compose up -d`. Only that address is published. This doesn't restrict by source, so every machine on the LAN can still reach it.
- **Allow only your LAN subnet** with a rule in Docker's `DOCKER-USER` chain. Docker checks this chain before its own rules. Use your own subnet in place of `192.168.29.0/24`:

  ```bash
  sudo iptables -I DOCKER-USER -p tcp --dport 4466 ! -s 192.168.29.0/24 -j DROP
  ```

  These rules are lost on reboot. Use `iptables-persistent` or a systemd unit to make them permanent.
