## Taints and Tolerations

A **taint** is set on a node and keeps pods away from it. A **toleration** is set on a pod and allows it to run on a node with a matching taint.

### Taints (on nodes)

```
key=value:effect
```

| Effect             | Meaning                                                              |
| ------------------ | -------------------------------------------------------------------- |
| `NoSchedule`       | New pods without a matching toleration are not scheduled on the node |
| `PreferNoSchedule` | The scheduler tries to avoid the node, but does not guarantee it     |
| `NoExecute`        | Running pods without a matching toleration are evicted               |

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

