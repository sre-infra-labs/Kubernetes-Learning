# Objective

This repo contains my learning nodes on Kubernetes.

- Video Course - `/home/saanvi/study-videos/Certified Kubernetes Administrator (CKA), 3rd Edition`
- [Github Repo of Sander Van Vugt](https://github.com/sandervanvugt/cka)

## [Using minikube to setup single node kubernetes cluster](./README-local-kubernetes-using-minikube.md)

## [Setup multi node kubernetes cluster using kvm vms](./README-multi-node-kubernetes-cluster.md)

# Get all running containers with context, container details, networks attached
```bash
{
  printf "CONTEXT\tID\tNAMES\tIMAGE\tSTATUS\tNETWORKS\n"
  for ctx in $(docker context ls -q); do
    docker --context "$ctx" ps -a --format "$ctx\t{{.ID}}\t{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Networks}}"
  done
} | column -t -s $'\t'
```

  