## Static Pods

A **static pod** is a Pod that the **kubelet** runs directly from a manifest file on its node. The API server does not schedule it, and it does not need a Deployment or DaemonSet.

- The kubelet watches a directory for YAML manifests and starts a Pod for each file.
- If a static pod is deleted or crashes, the kubelet recreates it from the file.
- The kubelet also creates a read-only **mirror pod** in the API server, so `kubectl get pods` shows it. The mirror pod name ends with the node name, for example `kube-apiserver-kubecontrol`.
- Deleting the mirror pod with `kubectl` does not stop the static pod. The kubelet recreates the mirror pod. To stop a static pod, remove its manifest file.
- The scheduler does not place static pods, so taints and tolerations do not apply to them.
- Static pods cannot use ConfigMaps or Secrets. Use hostPath volumes or values written into the manifest.

### Where the kubelet looks for manifests

The directory is set by `staticPodPath` in the kubelet config file:

```bash
grep staticPodPath /var/lib/kubelet/config.yaml
# staticPodPath: /etc/kubernetes/manifests
```

On kubeadm clusters this is `/etc/kubernetes/manifests`. On the KubeControl node it holds the control plane components:

```bash
sudo ls -l /etc/kubernetes/manifests/
# etcd.yaml
# kube-apiserver.yaml
# kube-controller-manager.yaml
# kube-scheduler.yaml
```

### Inspect static pods

```bash
# Mirror pods in the API server (names end with the node name)
kubectl -n kube-system get pods -o wide

# On the node itself, including pods the kubelet runs without the API
sudo crictl pods
sudo crictl ps
```

### Create a static pod

Create the manifest on the node, not with `kubectl`. This example runs an nginx pod on kubeworker1:

```bash
# generate a template for staticpod. On kubeworker1
kubectl run staticpod --image=nginx --dry-run=client -o yaml > nginx-static-pod.yaml


# On kubeworker1
sudo tee /etc/kubernetes/manifests/nginx-static-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: static-nginx
spec:
  containers:
  - name: nginx
    image: nginx
    ports:
    - containerPort: 80
EOF
```

From the control plane, check that the mirror pod appears:

```bash
kubectl get pods -o wide | grep static-nginx
# static-nginx-kubeworker1   1/1   Running   ...   kubeworker1
```

Remove it by deleting the file:

```bash
sudo rm /etc/kubernetes/manifests/static-nginx.yaml
```

### Edit control plane static pods carefully

The kubelet applies a change to a manifest as soon as the file is saved. A mistake in `kube-apiserver.yaml` or `etcd.yaml` can stop the API server, and then `kubectl` cannot fix it.

- Keep a backup copy outside the manifests directory, for example in `/root/`. Files in `/etc/kubernetes/manifests` are not backups, because the kubelet reads every file in that directory.
- Check that the pod is `Running` after each change: `kubectl -n kube-system get pods`.
- If the API server stops, use `sudo crictl ps -a` and `sudo crictl logs <container-id>` on the control plane node to see the error.
