# Kubernetes-Learning
I share my Kubernetes related learnings

## Summary

This guide builds a 3-node kubeadm cluster: one control plane node (*KubeControl*) and two workers (*KubeWorker1*, *KubeWorker2*). It covers these components:

**Every node (control plane and workers)**
- `kubelet`: starts and manages Pods; its API listens on port 10250. On the control plane it also runs the static pods below.
- `containerd`: the container runtime (CRI)
- Calico `calico-node` DaemonSet: pod networking, BGP on port 179, IP-in-IP tunnel
- `kube-proxy` DaemonSet: programs Service routing rules on each node

**Control plane (KubeControl): static pods**
`kubeadm init` writes these pod manifests to `/etc/kubernetes/manifests/`. The kubelet on KubeControl runs them directly, without the API server scheduling them. Their mirror pods appear in `kubectl get pods -n kube-system` with the node name as a suffix.
- `etcd`: the cluster's key-value store; holds all cluster state. Client port 2379, peer port 2380.
- `kube-apiserver`: the Kubernetes API, advertised on `192.168.100.57:6443`. The only component that talks to etcd.
- `kube-scheduler`: assigns unscheduled Pods to a node. Port 10259.
- `kube-controller-manager`: runs the control loops (Node, ReplicaSet, Deployment and others) that reconcile desired and actual state. Port 10257.

**Control plane add-ons (not static pods)**
- CoreDNS: a Deployment in `kube-system` that provides cluster DNS.
- metrics-server (optional): a Deployment that provides `kubectl top` data.
- `kubectl` with `/etc/kubernetes/admin.conf`: admin access to the API.
- `kubeadm init`: bootstraps the control plane and generates the manifests above.

**Worker nodes (KubeWorker1, KubeWorker2)**
- `kubeadm join`: registers the worker with the API server. No control plane static pods run here.
- `kubelet`, `containerd`, `kube-proxy`, and `calico-node` as listed above.

```mermaid
flowchart TB
  user["kubectl / Headlamp<br/>(admin.conf)"]

  subgraph CP["KubeControl 192.168.100.57 (control plane)"]
    direction TB
    api["kube-apiserver<br/>:6443"]
    etcd[("etcd<br/>:2379 / :2380")]
    sched["kube-scheduler<br/>:10259"]
    cm["kube-controller-manager<br/>:10257"]
    kcp["kubelet :10250<br/>runs static pods from<br/>'/etc/kubernetes/manifests'"]
    dns["CoreDNS (Deployment)"]
    mscp["metrics-server (optional)"]
    calicocp["containerd + calico-node + kube-proxy"]
    kcp -.->|starts| api
    kcp -.->|starts| etcd
    kcp -.->|starts| sched
    kcp -.->|starts| cm
  end

  subgraph W1["KubeWorker1 192.168.100.58"]
    direction TB
    k1["kubelet :10250"]
    r1["containerd + calico-node + kube-proxy"]
  end

  subgraph W2["KubeWorker2 192.168.100.59"]
    direction TB
    k2["kubelet :10250"]
    r2["containerd + calico-node + kube-proxy"]
  end

  user -->|"HTTPS :6443"| api
  api <-->|"read / write cluster state"| etcd
  sched -->|"watch unscheduled Pods, bind to node"| api
  cm -->|"watch and reconcile objects"| api
  dns -.->|"via Service"| api
  mscp -.->|"via Service"| api
  k1 -->|"register, watch Pods, report status"| api
  k2 -->|"register, watch Pods, report status"| api
  api -->|"kubelet API :10250 (logs, exec)"| k1
  api -->|"kubelet API :10250 (logs, exec)"| k2
  k1 <-->|"BGP :179 / IP-in-IP"| k2
  calicocp <-->|"BGP :179 / IP-in-IP"| r1
  calicocp <-->|"BGP :179 / IP-in-IP"| r2
```

The ports above are the kubeadm defaults. The guide does not change them.

# Install Kubernetes Cluster

This file contains instructions to setup a 3-node kubernetes cluster using below KVM vms.
Master has its own kvm vm.

## KVM VM Machines
- KubeControl (192.168.100.57)
  - Cluster master
- KubeWorker1 (192.168.100.58)
  - Kubernetes node 1
- KubeWorker2 (192.168.100.59)
  - Kubernetes node 2


`/etc/hosts` on **every** VM contains:

```text
192.168.100.1  ryzen9
192.168.100.57 kubecontrol
192.168.100.58 kubeworker1
192.168.100.59 kubeworker2
```
## Network Setup (Host-Only Subnet)

All cluster traffic uses the host-only network **`192.168.100.0/26`**. Each VM also has a NAT NIC (`enp2s0`, `192.168.122.0/24`) that holds the default route. If you don't configure the cluster for the host-only network, Kubernetes uses the NAT address for node IPs, the API server, and Calico BGP peering.

| Machine | Host-only IP | Role |
| --- | --- | --- |
| ryzen9 | 192.168.100.1 | Hypervisor, gateway |
| kubecontrol | 192.168.100.57 | Control plane (API server) |
| kubeworker1 | 192.168.100.58 | Worker |
| kubeworker2 | 192.168.100.59 | Worker |

Check the NIC names on each VM with `ip -br addr`. The host-only NIC is `enp1s0` in this setup.

### Pod network must not overlap the host-only subnet

Calico's default pool is `192.168.0.0/16`. That range contains `192.168.100.0/26`, so pod traffic and host-only traffic would collide. Use `10.244.0.0/16` for pods instead.

### Steps

1. **Reset the nodes** (only if the cluster was built on the NAT network). Run on every node:

   ```bash
   sudo kubeadm reset -f
   sudo rm -rf /etc/cni/net.d
   ```

2. **Set the kubelet node IP on every node, before `kubeadm init` or `kubeadm join`.** On Ubuntu the kubelet reads `/etc/default/kubelet`.

   On *KubeControl*:

   ```bash
   echo 'KUBELET_EXTRA_ARGS=--node-ip=192.168.100.57' | sudo tee /etc/default/kubelet
   ```

   On *KubeWorker1* and *KubeWorker2*, use `192.168.100.58` or `192.168.100.59`.

3. **Initialize the control plane** on *KubeControl*:

   ```bash
   sudo kubeadm init \
     --apiserver-advertise-address=192.168.100.57 \
     --pod-network-cidr=10.244.0.0/16
   ```

4. **Install Calico with the pod pool and the host-only interface.** Run on *KubeControl*.
   - Download `calico.yaml`. In the `calico-node` container, uncomment `CALICO_IPV4POOL_CIDR` and set it to `10.244.0.0/16`.
   - Apply it, then tell Calico to use the host-only subnet for BGP:

     ```bash
     kubectl apply -f calico.yaml
     kubectl -n kube-system set env ds/calico-node IP_AUTODETECTION_METHOD=cidr=192.168.100.0/26
     kubectl -n kube-system rollout status ds/calico-node
     ```

   - Set the autodetect method before joining the workers. Without it, Calico picks the NAT interface (`192.168.122.x`) and BGP peering fails on the host-only network.
   - If a `calico-node` pod was already running without the setting, delete it. The DaemonSet recreates it with the setting: `kubectl -n kube-system delete pod <calico-node-pod>`.

5. **Join the workers:**

   ```bash
   sudo kubeadm join 192.168.100.57:6443 --token <token> \
     --discovery-token-ca-cert-hash sha256:<hash>
   ```

   kubeadm names each node after its hostname, so run the same command on both workers. Get the join command on *KubeControl* with `sudo kubeadm token create --print-join-command`.

6. **Allow host-only traffic through ufw** on each VM. The rules below use the subnet as the source and name each port and protocol:

   ```bash
   # All nodes: Calico BGP peering
   sudo ufw allow from 192.168.100.0/26 to any port 179 proto tcp
   # All nodes: kubelet API (used by kubectl logs/exec and the API server)
   sudo ufw allow from 192.168.100.0/26 to any port 10250 proto tcp
   # KubeControl only: Kubernetes API server
   sudo ufw allow from 192.168.100.0/26 to any port 6443 proto tcp
   # All nodes: Calico IP-in-IP tunnel (IP protocol 4, not a TCP/UDP port).
   # ufw has no named protocol for it, so allow the subnet for all protocols.
   sudo ufw allow from 192.168.100.0/26
   ```

   The last rule already covers IP-in-IP. The port rules above make the ports explicit in the firewall. You can skip them if you only need the subnet rule.

7. **Point kubeconfig at the host-only API address.** Copy `/etc/kubernetes/admin.conf` to ryzen9 and set `server: https://192.168.100.57:6443`.

### Verify

```bash
kubectl get nodes -o wide                     # INTERNAL-IP should be 192.168.100.x for every node
kubectl -n kube-system get pods -l k8s-app=calico-node -o wide   # all pods 1/1 Running
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" calico="}{.metadata.annotations.projectcalico\.org/IPv4Address}{"\n"}{end}'   # each node should show 192.168.100.x
kubectl get pods -A -o wide                   # pod IPs should be in 10.244.0.0/16
```

## Configuring Linux Kernel Settings

While using Linux as a Kubernetes host, specific kernel parameters should be set.
These settings ensure that **bridged network traffic** is processed by Linux iptables firewall rules and enable IP forwarding:
Create a file with the name `/etc/sysctl.d/99-kubernetes-cri.conf` that includes these lines and restart your server to activate.

```bash
sudo tee /etc/sysctl.d/99-kubernetes-cri.conf <<EOF
net.bridge.bridge-nf-call-iptables = 1
net.ipv4.ip_forward = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv6.ip_forward = 1
EOF
sudo modprobe br_netfilter
sudo sysctl --system
```

## Terminology

- **kubeadm**: used to install and manage a Kubernetes cluster
- **kubelet**: the core Kubernetes service that starts all Pods
- **kubectl**: the interface that allows you to run and manage applications in Kubernetes

## kubeadm init Setup Procedure

- Clone course Git repository: **`git clone https://github.com/sandervanvugt/cka`**
- Install CRI: **`sudo /cka/setup-container.sh`**
- Install kubetools: **`sudo /cka/setup-kubetools.sh`**
- Set the kubelet node IP first (host-only NIC, not the NAT default route): **`echo 'KUBELET_EXTRA_ARGS=--node-ip=192.168.100.57' | sudo tee /etc/default/kubelet`**
- Install the cluster:

  ```bash
  sudo kubeadm init \
    --apiserver-advertise-address=192.168.100.57 \
    --pod-network-cidr=10.244.0.0/16
  ```

  - NOTE: Only on *KubeControl* host.
  - `--apiserver-advertise-address`: the API server listens on the host-only IP. Without it, kubeadm picks the NAT address (`192.168.122.x`).
  - `--pod-network-cidr=10.244.0.0/16`: must match Calico's pool. Do not use `192.168.0.0/16`, because it overlaps the host-only subnet `192.168.100.0/26`.
  - See [Network Setup (Host-Only Subnet)](#network-setup-host-only-subnet) for the full procedure.
- Set up the client:
  - **`mkdir ~/.kube`**
  - **`sudo cp -i /etc/kubernetes/admin.conf ~/.kube/config`**
  - **`sudo chown $(id -u):$(id -g) .kube/config`**
- Install network add-on: use the Calico steps in [Network Setup (Host-Only Subnet)](#network-setup-host-only-subnet), step 4. Do not apply the stock manifest from docs.projectcalico.org, because its pod pool (`192.168.0.0/16`) overlaps the host-only subnet.
- Set the kubelet node IP on each worker first: **`echo 'KUBELET_EXTRA_ARGS=--node-ip=192.168.100.58' | sudo tee /etc/default/kubelet`** (use `.59` on kubeworker2)
- Join other nodes: (on other nodes)

  ```bash
  sudo kubeadm join 192.168.100.57:6443 --token <token> \
    --discovery-token-ca-cert-hash sha256:<hash>
  ```

  - NOTE: Only on *KubeWorker* nodes. kubeadm uses the hostname as the node name, so the same command works on both workers.
  - Get the join command on *KubeControl* with `sudo kubeadm token create --print-join-command`, then change the address to `192.168.100.57:6443` if it shows the NAT address.

```bash
# Check services
sudo systemctl status containerd.service
sudo systemctl status kubelet.service

# To get admin access to Kubernetes cluster
mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config
# or
# To access kubernetes cluster as admin
export KUBECONFIG=/etc/kubernetes/admin.conf

# To add another node to Cluster setup
sudo kubeadm token create --print-join-command


```

## Understanding Connectivity Parameters

- The cluster is a Kubernetes cluster, defined by its endpoint and the certificate of the CA that has signed its keys
  - Use **`kubectl config --kubeconfig=~/.kube/config set-cluster devcluster --server=https://192.168.29.120 --certificate-authority=clusterca.crt`**
- The namespace is the default namespace defined in this context
  - Use **`kubectl create ns`** if it doesn't exist yet
- The user is a user account, defined by its X.509 certificates or other (see Lesson 10)
  - **`kubectl config --kubeconfig=~/.kube/config set-credentials anna --client-certificate=anna.crt --client-key=anna.key`**
- After defining all, use **`kubectl set-context devcluster --cluster=devcluster --namespace=devspace --user=anna`** to define the new context


## Optional: Metrics Server (kubectl top)

kubeadm does not install metrics-server, so `kubectl top nodes` fails with `Metrics API not available`. Install it only if you need CPU and memory usage from `kubectl top` or the Headlamp graphs.

```bash
# Run on KubeControl
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Lab only: the kubelet certificates do not cover the host-only addresses, so skip TLS verification for kubelet scrapes
kubectl -n kube-system patch deployment metrics-server --type=json \
  -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'

kubectl -n kube-system rollout status deployment/metrics-server
kubectl top nodes
kubectl top pods -A
```

- `--kubelet-insecure-tls` turns off certificate verification for metrics collection. Do not use it on a production cluster.
- If `kubectl top` still fails after a minute or two, check `kubectl -n kube-system logs deploy/metrics-server` for errors.

## Headlamp (Docker)

See [headlamp-docker/README.md](headlamp-docker/README.md) for deploying Headlamp with Docker.

## Kubernetes Deployments

**Deployment** is a standard way of running containers in kubernetes for stateless app like web servers, apis etc.

```bash
# get everything (including deployments) in default namespace
kubectl get all

# get everything (including deployments) in All namespace
kubectl get all -A

# get help on deployment. Copy example for nginx
kubectl create deploy -h | less

# Example: Create a deployment named first-nginx that runs the nginx image with 3 replicas
kubectl create deployment first-nginx --image=nginx --replicas=3

# delete deployment
kubectl delete deploy first-nginx

```



### Why it matters for DaemonSets

A DaemonSet pod without a control-plane toleration skips the control-plane node. That is why the Calico and kube-proxy manifests include this toleration. Without it, `calico-node` would not run on `kubecontrol`, and that node would stay `NotReady`.

Workers need no toleration for this taint because they don't have it.

Kubernetes also adds some tolerations to DaemonSet pods automatically (for example `node.kubernetes.io/not-ready` and `node.kubernetes.io/unreachable`). The control-plane toleration is not added automatically.

### Useful commands

```bash
kubectl describe node kubecontrol | grep -A2 Taints
kubectl get pods -n kube-system -o wide              # check calico-node runs on every node
kubectl taint nodes kubecontrol key=value:NoSchedule  # add a taint
kubectl taint nodes kubecontrol key:NoSchedule-        # remove it (note the trailing -)
```







