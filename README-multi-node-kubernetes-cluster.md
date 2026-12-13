# Kubernetes-Learning
I share my Kubernetes related learnings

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

## Taints and Tolerations

A **taint** is set on a node and keeps pods away from it. A **toleration** is set on a pod and allows it to run on a node with a matching taint.

### Taints (on nodes)

```
key=value:effect
```

| Effect | Meaning |
|---|---|
| `NoSchedule` | New pods without a matching toleration are not scheduled on the node |
| `PreferNoSchedule` | The scheduler tries to avoid the node, but does not guarantee it |
| `NoExecute` | Running pods without a matching toleration are evicted |

Check taints on the nodes:

```bash
kubectl get nodes -o custom-columns=NAME:.metadata.name,TAINTS:.spec.taints
```

kubeadm puts this taint on the control-plane node only:

```
node-role.kubernetes.io/control-plane:NoSchedule
```

Worker nodes have no taints (`Taints: <none>`), so any pod can run on them.

### Tolerations (on pods)

```yaml
spec:
  tolerations:
  - key: node-role.kubernetes.io/control-plane
    operator: Exists          # match the key, ignore the value
    effect: NoSchedule
  - operator: Exists          # empty key with Exists tolerates every taint
```

- `operator: Equal` (default) also requires a matching `value`.
- `operator: Exists` matches the key and ignores the value.
- `tolerationSeconds` applies only to `NoExecute`. It sets how long a pod stays before eviction.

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

## Kubernetes DaemonSets

A **DaemonSet** is a resource that starts one application instance on each cluster node. Used for running agents.

```bash
# get DaemonSets from all namespace
kubectl get ds -A

# inspect a daemon set
kubectl get ds -n kube-system kube-proxy -o yaml | less

# create a daemon set yaml file for nginx
kubectl create deploy nginx-daemon --image=nginx --dry-run=client -o  yaml > nginx-daemon.yml

  # modify it to a DaemonSet
sed -i.$(date +%Y%m%d_%H%M%S).bak \
  -e 's/Deployment/DaemonSet/' \
  -e 's/replicas/# replicas/' \
  -e 's/strategy/# strategy/' \
  nginx-daemon.yaml

kubectl apply -f nginx-daemon.yaml
kubectl get ds

  :<<'OUTPUT_BLOCK'
    NAME           DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
    nginx-daemon   2         2         2       2            2           <none>          11s
OUTPUT_BLOCK

kubectl get pods -o wide

```

## Using StatefulSets

### **Stateful** vs **Stateless**

- A **stateless** application is an application that does not store any session data
- Redirecting traffic in a stateless application is easy, the traffic can just be directed to another Pod instance
- A **stateful** application saves session data to persistent storage
- Databases are an example of stateful applications
- Even if stateful applications can be started by a Deployment, it's better to start it in a StatefulSet.

### Attributes of **StatefulSets**

A **StatefulSet** offers features that are needed by stateful applications.

- It provides guarantees about ordering and uniqueness of Pods
- It maintains a sticky identifier for each of the Pods it creates
- Pods in a StatefulSet are not interchangeable: each Pod has a persistent identifier that it maintains while being rescheduled
- The unique Pod identifiers make it easier to match existing volumes to replaced Pods

### When to Use a **StatefulSet**

- StatefulSet is used for applications that require one or more of the following:
  - Stable and unique network identifier
  - Stable persistent storage
  - Ordered, graceful deployment and scaling
  - Ordered and automated rolling update
- If none of these is needed, Deployment should be used

### **StatefulSet** considerations

- Storage must be automatically provisioned by a persistent volume provisioner. Pre-provisioning is challenging, as volumes need to be dynamically added when new Pods are scheduled.
- When a StatefulSet is deleted, associated volumes will not be deleted
- A headless Service resource must be created in order to manage the network identity of Pods
- Pods are not guaranteed to be stopped while deleting a StatefulSet, and it is recommended to scale down to zero Pods before deleting the StatefulSet

```bash
# get sample script from internet
curl -L -o ./nginx-stateful.yaml https://github.com/sandervanvugt/cka/blob/master/statefuldemo.yaml?raw=true
```




