# Managing Node Services

- The container runtime (often containerd) and kubelet are managed by the Linux systemd service manager.
- Use **`systemctl status kubelet`** to check the current status of the kubelet.
- To start it manually, use **`sudo systemctl start kubelet`**.
- Pods that are scheduled on a node show up as container processes in `ps aux` output. Don't use Linux tools to manage Pods.
- Use **`crictl ps`** to get an overview of the containers running on a node.

```bash
# On kubeworker2

ssh kubeworker2


systemctl status containerd
systemctl status kubelet

sudo systemctl stop kubelet

kubectl get pods -o wide
kubectl describe node kubeworker2
  # check "Taints", "Conditions"

ps aux | grep kubelet
ps aux | grep containerd

sudo systemctl start kubelet

# containers running on this node, as the container runtime sees them
sudo crictl ps
```
