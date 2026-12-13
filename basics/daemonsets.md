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


