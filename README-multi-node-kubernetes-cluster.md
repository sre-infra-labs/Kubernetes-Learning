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

## kubeadm init Setup Procedure

- Clone course Git repository: **`git clone https://github.com/sandervanvugt/cka`**
- Install CRI: **`sudo /cka/setup-container.sh`**
- Install kubetools: **`sudo /cka/setup-kubetools.sh`**
- Install the cluster: **`sudo kubeadm init`**
- Set up the client:
  - **`mkdir ~/.kube`**
  - **`sudo cp -i /etc/kubernetes/admin.conf ~/.kube/config`**
  - **`sudo chown $(id -u):$(id -g) .kube/config`**
- Install network add-on: **`kubectl apply -f https://docs.projectcalico.org/manifests/calico.yaml`**
- Join other nodes: (on other nodes) **`sudo kubeadm join <join-token>`**

```bash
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
