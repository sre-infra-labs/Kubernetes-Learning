# Managing Node State

- **`kubectl cordon`** marks a node as unschedulable. Existing Pods keep running, and no new Pods are scheduled on the node.
- **`kubectl drain`** marks a node as unschedulable and removes all running Pods from it.
  - Pods started from a DaemonSet are not removed by `kubectl drain`. Add `--ignore-daemonsets` to ignore them.
  - Add `--delete-emptydir-data` to delete data stored in `emptyDir` Pod volumes.
- **`kubectl uncordon`** brings a node back into normal operational state, so new Pods can be scheduled on it again.

## Taints set by cordon and drain

- While using **cordon** or **drain**, a taint is set on the nodes.
- A taint is a restriction that prevents Pods from running or being scheduled on a node. See [Taints and Tolerations](taints-and-tolerations.md) for more information.
- Use **`kubectl uncordon`** to get the node back in a schedulable state.

```bash
# Taint the kubeworker2
kubectl cordon kubeworker2
kubectl drain kubeworker2 --ignore-daemonsets --delete-emptydir-data
kubectl get nodes
kubectl describe node kubeworker2 | less

# create a deployment with 10 replicas.
kubectl create deploy testing --image=nginx --replicas=10

# Notice: All replicas are created on kubeworker1 only
kubectl get pods -o wide

kubectl uncordon kubeworker2
```
