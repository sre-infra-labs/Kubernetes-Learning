# Headlamp (Docker)

This Compose setup runs Headlamp (Kubernetes web UI) on Ryzen 9, attached to the existing `lab-network` Docker network. Headlamp can manage clusters on kvm, AWS, Azure and GCP.

## Deploy

Run these commands from this `headlamp-docker/` directory.

```bash
cp .env.example .env
nano .env                      # port, bind address, restart policy, image tag

# 1. Copy each kubeconfig into kubeconfigs/src/ (one file per cluster)
scp saanvi@<kubecontrol-ip>:.kube/config kubeconfigs/src/kvm.yaml

# 2. Merge them, then start the containers
./merge-kubeconfigs.sh
docker compose up -d
```

- Headlamp: `http://<ryzen9-lan-ip>:<HEADLAMP_PORT>` (default `4466`)

## Add or change a cluster

Copy its kubeconfig into `kubeconfigs/src/`, then run `./merge-kubeconfigs.sh` and `docker compose restart headlamp`.

Give each cluster a unique context name. Two clusters with the same name, such as `kubernetes-admin@kubernetes`, overwrite each other in the merged file.

## Cloud clusters

The container has no `aws`, `az` or `gcloud` CLI. Kubeconfigs that use an `exec:` auth plugin will not work. The merge script warns about these. Use a token-based kubeconfig for each cluster instead.

## Ports, restart policy and upgrades

- Change the port, `RESTART_POLICY` or image tag in `headlamp-docker/.env`, then run `docker compose up -d`.
- Upgrade: `docker compose pull && docker compose up -d`.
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

Check that the container can reach the cluster API. Replace the placeholder with your API server address:

```bash
docker run --rm --network lab-network curlimages/curl -sk https://<api-ip>:6443/version
```
