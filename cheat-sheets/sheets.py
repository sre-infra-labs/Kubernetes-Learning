"""Content for each cheat sheet. Each entry is (file name, sheet dict)."""

FOOTER = "Kubernetes-Learning cheat sheets · kubectl commands assume your context points at the right cluster"

SHEETS = [
    ("01-kubectl-essentials", {
        "title": "kubectl essentials",
        "subtitle": "The commands you use every day",
        "footer": FOOTER,
        "blocks": [
            {"h": "Read and list", "rows": [
                ("kubectl get pods -A -o wide", "Pods in all namespaces, with node and IP"),
                ("kubectl get deploy,svc,ds -n <ns>", "Several resource types in one namespace"),
                ("kubectl get all -n <ns>", "Common workload and service objects"),
                ("kubectl get nodes -o wide", "Nodes with status, IP and OS"),
                ("kubectl get pods -l app=web --show-labels", "Filter by label and show labels"),
            ]},
            {"h": "Describe, logs, exec", "rows": [
                ("kubectl describe pod <pod>", "Spec, state and Events (start here when broken)"),
                ("kubectl logs <pod> -c <container>", "Logs; -c needed for multi-container pods"),
                ("kubectl logs <pod> --previous", "Logs of the last crashed container"),
                ("kubectl logs -f <pod>", "Follow logs live"),
                ("kubectl exec -it <pod> -- sh", "Shell inside a container"),
            ]},
            {"h": "Create and change", "rows": [
                ("kubectl create deploy web --image=nginx --replicas=2", "Create a Deployment"),
                ("kubectl run nginx --image=nginx", "Run a single pod"),
                ("kubectl expose deploy web --port=80 --type=NodePort", "Create a Service for a Deployment"),
                ("kubectl scale deploy web --replicas=3", "Change replica count"),
                ("kubectl set image deploy/web web=nginx:1.27", "Change the image (triggers a rollout)"),
                ("kubectl edit deploy web", "Edit the live object in your editor"),
            ]},
            {"h": "Apply, delete, port-forward", "rows": [
                ("kubectl apply -f app.yaml", "Create or update from a file (declarative)"),
                ("kubectl apply -f ./manifests/", "Apply every file in a folder"),
                ("kubectl delete -f app.yaml", "Delete the objects in a file"),
                ("kubectl port-forward svc/web 8080:80", "Reach a Service at localhost:8080"),
                ("kubectl top pods", "CPU and memory (needs metrics-server)"),
            ]},
            {"h": "Generate YAML without creating anything", "rows": [
                ("kubectl create deploy web --image=nginx --dry-run=client -o yaml", "Print a Deployment manifest"),
                ("kubectl run p --image=busybox --dry-run=client -o yaml", "Print a Pod manifest"),
                ("kubectl explain pod.spec.containers", "Built-in field documentation"),
                ("kubectl api-resources", "Every resource type and its short name"),
            ]},
            {"h": "Output formats", "rows": [
                ("-o wide", "Extra columns (node, IP)"),
                ("-o yaml  /  -o json", "Full object"),
                ("-o jsonpath='{.items[*].metadata.name}'", "Pick one field"),
                ("-o custom-columns=NAME:.metadata.name,NODE:.spec.nodeName", "Your own columns"),
                ("--field-selector status.phase=Running", "Filter by a field value"),
            ]},
            {"h": "Rollouts", "rows": [
                ("kubectl rollout status deploy/web", "Wait for a rollout to finish"),
                ("kubectl rollout history deploy/web", "Past revisions"),
                ("kubectl rollout undo deploy/web", "Roll back to the previous revision"),
            ]},
            {"h": "Short names", "table": [
                ["Short", "Resource", "Short", "Resource"],
                ["po", "pods", "ns", "namespaces"],
                ["deploy", "deployments", "no", "nodes"],
                ["rs", "replicasets", "cm", "configmaps"],
                ["ds", "daemonsets", "pv / pvc", "volumes / claims"],
                ["sts", "statefulsets", "sa", "serviceaccounts"],
                ["svc", "services", "ing", "ingresses"],
            ]},
            {"h": "Shell setup", "pre": (
                "source <(kubectl completion bash)\n"
                "alias k=kubectl\n"
                "complete -o default -F __start_kubectl k"
            )},
        ],
    }),

    ("02-workloads", {
        "title": "Workloads",
        "subtitle": "Which object runs your containers, and when to use it",
        "footer": FOOTER,
        "blocks": [
            {"h": "Choose the right object", "wide": True, "table": [
                ["Object", "Use it when", "Pods run on"],
                ["Pod", "Testing only. Nothing recreates it if it dies", "One node you don't choose"],
                ["Deployment", "Stateless app: web server, API. Rolling updates and rollback", "Any node with room"],
                ["DaemonSet", "One copy per node: log agents, node monitoring, CNI agents", "Every node (or matching nodes)"],
                ["StatefulSet", "Stable names and storage per pod: databases, queues", "Any node, in order (db-0, db-1)"],
                ["Job", "Run to completion once: a migration, a batch run", "Any node, until completions are done"],
                ["CronJob", "Run a Job on a schedule", "Any node, at each scheduled time"],
            ]},
            {"h": "Deployment (manifest)", "pre": (
                "apiVersion: apps/v1\n"
                "kind: Deployment\n"
                "metadata:\n"
                "  name: web\n"
                "spec:\n"
                "  replicas: 3\n"
                "  selector:\n"
                "    matchLabels: {app: web}\n"
                "  strategy:\n"
                "    rollingUpdate: {maxSurge: 1, maxUnavailable: 0}\n"
                "  template:\n"
                "    metadata:\n"
                "      labels: {app: web}\n"
                "    spec:\n"
                "      containers:\n"
                "      - name: web\n"
                "        image: nginx:1.27\n"
                "        ports: [{containerPort: 80}]"
            )},
            {"h": "Pod health", "rows": [
                ("livenessProbe", "Fails → container is restarted"),
                ("readinessProbe", "Fails → pod is removed from Service endpoints (no restart)"),
                ("startupProbe", "Holds off the other probes until a slow app has started"),
                ("resources.requests", "What the scheduler reserves for the pod"),
                ("resources.limits", "Hard cap. Memory over the limit → OOMKilled"),
            ]},
            {"h": "Deployment operations", "rows": [
                ("kubectl create deploy web --image=nginx --replicas=3", "Create"),
                ("kubectl scale deploy web --replicas=5", "Scale"),
                ("kubectl set image deploy/web web=nginx:1.27", "Rolling update"),
                ("kubectl rollout undo deploy/web", "Roll back"),
                ("kubectl get rs -l app=web", "See the ReplicaSets it manages"),
            ]},
            {"h": "Jobs and CronJobs", "rows": [
                ("completions / parallelism", "How many successful runs / how many at once"),
                ("backoffLimit", "Retries before the Job is marked failed"),
                ("restartPolicy: Never | OnFailure", "Required for Jobs (Always is not allowed)"),
                ("schedule: \"0 2 * * *\"", "CronJob: daily at 02:00 (standard cron format)"),
                ("concurrencyPolicy: Forbid", "Skip a run if the last one is still going"),
            ]},
            {"h": "Quick Job and CronJob", "pre": (
                "kubectl create job hello --image=busybox:1.36 -- echo hi\n"
                "kubectl create cronjob backup --image=busybox:1.36 \\\n"
                "  --schedule=\"0 2 * * *\" -- date\n"
                "kubectl get jobs,cronjobs"
            )},
            {"h": "DaemonSet notes", "rows": [
                ("kubectl get ds -A", "Check desired vs ready counts"),
                ("tolerations", "Lets it run on tainted nodes, such as the control plane"),
                ("nodeSelector", "Limits it to a set of nodes"),
            ]},
        ],
    }),

    ("03-services-networking", {
        "title": "Services and networking",
        "subtitle": "How pods find each other and how traffic gets in",
        "footer": FOOTER,
        "blocks": [
            {"h": "Service types", "wide": True, "table": [
                ["Type", "Reachable from", "Use it for"],
                ["ClusterIP (default)", "Inside the cluster only", "Pod-to-pod traffic"],
                ["NodePort", "<node-ip>:30000-32767", "Quick external access for labs"],
                ["LoadBalancer", "External IP from a cloud LB", "Public services on AWS, Azure, GCP"],
                ["ExternalName", "DNS alias to an outside name", "Pointing at an external database"],
                ["Headless (clusterIP: None)", "DNS returns pod IPs directly", "StatefulSets, client-side balancing"],
            ]},
            {"h": "Service (manifest)", "pre": (
                "apiVersion: v1\n"
                "kind: Service\n"
                "metadata:\n"
                "  name: web\n"
                "spec:\n"
                "  type: NodePort\n"
                "  selector: {app: web}     # matches pod labels\n"
                "  ports:\n"
                "  - port: 80               # Service port\n"
                "    targetPort: 80         # container port\n"
                "    nodePort: 30080        # optional, NodePort only"
            )},
            {"h": "DNS names", "rows": [
                ("web", "Same namespace: resolves to the Service"),
                ("web.<ns>", "Another namespace"),
                ("web.<ns>.svc.cluster.local", "Full name"),
                ("<pod-ip-dashes>.<ns>.pod.cluster.local", "Pod DNS record (A record from the IP)"),
            ]},
            {"h": "Check a Service", "rows": [
                ("kubectl get svc -A", "All Services and their ports"),
                ("kubectl get endpoints web", "Pod IPs behind the Service (empty = selector mismatch)"),
                ("kubectl describe svc web", "Selector, ports and endpoints"),
                ("kubectl port-forward svc/web 8080:80", "Test without exposing the Service"),
            ]},
            {"h": "Test from inside the cluster", "pre": (
                "kubectl run tmp --rm -it --image=busybox:1.36 -- nslookup web\n"
                "kubectl run tmp --rm -it --image=busybox:1.36 -- wget -qO- http://web"
            )},
            {"h": "Ingress and NetworkPolicy", "rows": [
                ("Ingress", "HTTP routing by host and path to a Service. Needs an ingress controller"),
                ("NetworkPolicy", "Allow or block pod traffic. Needs a CNI that enforces it (Calico does, Flannel does not)"),
            ]},
            {"h": "kubeadm ports to know", "table": [
                ["Port", "Used by"],
                ["6443", "kube-apiserver"],
                ["2379-2380", "etcd"],
                ["10250", "kubelet API"],
                ["10257 / 10259", "controller-manager / scheduler"],
                ["30000-32767", "NodePort range"],
            ]},
        ],
    }),

    ("04-config-secrets-storage", {
        "title": "Config, secrets and storage",
        "subtitle": "Passing settings to pods and keeping data after restarts",
        "footer": FOOTER,
        "blocks": [
            {"h": "ConfigMap and Secret", "rows": [
                ("ConfigMap", "Plain-text settings"),
                ("Secret", "Sensitive values. Stored base64-encoded, not encrypted (enable encryption at rest)"),
                ("env / envFrom", "Pass as environment variables"),
                ("volumeMount", "Mount as files"),
            ]},
            {"h": "Create them", "pre": (
                "kubectl create configmap app-config --from-literal=LOG_LEVEL=info\n"
                "kubectl create secret generic db --from-literal=password='s3cret'\n"
                "kubectl get secret db -o jsonpath='{.data.password}' | base64 -d"
            )},
            {"h": "Use them in a pod", "pre": (
                "containers:\n"
                "- name: app\n"
                "  image: myapp:1.0\n"
                "  envFrom:\n"
                "  - configMapRef: {name: app-config}\n"
                "  env:\n"
                "  - name: DB_PASSWORD\n"
                "    valueFrom:\n"
                "      secretKeyRef: {name: db, key: password}\n"
                "  volumeMounts:\n"
                "  - {name: data, mountPath: /var/lib/app}\n"
                "volumes:\n"
                "- name: data\n"
                "  persistentVolumeClaim: {claimName: app-data}"
            )},
            {"h": "Storage objects", "rows": [
                ("PersistentVolume (PV)", "A piece of storage in the cluster (created by admin or dynamically)"),
                ("PersistentVolumeClaim (PVC)", "A pod's request for storage: size and access mode"),
                ("StorageClass", "Creates PVs on demand from a provisioner (cloud disks, local-path)"),
                ("emptyDir", "Scratch space that lasts as long as the pod"),
                ("hostPath", "A folder on the node. Avoid in general use"),
            ]},
            {"h": "Access modes", "table": [
                ["Mode", "Meaning"],
                ["RWO", "ReadWriteOnce: one node reads and writes"],
                ["ROX", "ReadOnlyMany: many nodes read"],
                ["RWX", "ReadWriteMany: many nodes read and write (needs NFS, CephFS, EFS...)"],
            ]},
            {"h": "Reclaim policy", "rows": [
                ("Retain", "Keep the data after the PVC is deleted"),
                ("Delete", "Delete the underlying storage with the PVC"),
            ]},
            {"h": "Check storage", "rows": [
                ("kubectl get pv,pvc -A", "Status: Bound, Pending or Lost"),
                ("kubectl get storageclass", "Available classes and the default one"),
                ("kubectl describe pvc <name>", "Why a claim is stuck in Pending"),
            ]},
        ],
    }),

    ("05-rbac", {
        "title": "RBAC",
        "subtitle": "Who can do what, and where",
        "footer": FOOTER,
        "blocks": [
            {"h": "The model", "wide": True, "pre": (
                "Subject (User, Group, ServiceAccount)\n"
                "   └── bound by a RoleBinding / ClusterRoleBinding\n"
                "         └── to a Role (namespace) / ClusterRole (cluster-wide)\n"
                "               └── rules: apiGroups + resources + verbs"
            )},
            {"h": "Scope", "table": [
                ["Object", "Scope", "Grants"],
                ["Role", "One namespace", "Permissions inside that namespace"],
                ["ClusterRole", "Cluster", "Cluster-wide, or reusable across namespaces"],
                ["RoleBinding", "One namespace", "A Role or ClusterRole, only in that namespace"],
                ["ClusterRoleBinding", "Cluster", "A ClusterRole across all namespaces"],
            ]},
            {"h": "Verbs", "rows": [
                ("get, list, watch", "Read objects (watch = stream changes)"),
                ("create, update, patch, delete", "Change objects"),
                ("*", "All verbs. Avoid for normal users"),
            ]},
            {"h": "Create a read-only user for one namespace", "pre": (
                "kubectl create role pod-reader --verb=get,list,watch \\\n"
                "  --resource=pods -n devspace\n"
                "kubectl create rolebinding anna-pods --role=pod-reader \\\n"
                "  --user=anna -n devspace"
            )},
            {"h": "Check permissions", "rows": [
                ("kubectl auth can-i list pods -n devspace --as=anna", "yes or no for one action"),
                ("kubectl auth can-i --list -n devspace --as=anna", "Everything this user may do"),
                ("kubectl auth can-i create deploy -n devspace --as=system:serviceaccount:devspace:ci", "Same check for a service account"),
            ]},
            {"h": "Service accounts", "pre": (
                "kubectl create serviceaccount ci -n devspace\n"
                "kubectl create rolebinding ci-view --clusterrole=view \\\n"
                "  --serviceaccount=devspace:ci -n devspace"
            )},
            {"h": "Built-in ClusterRoles", "rows": [
                ("view", "Read most objects in a namespace (not Secrets)"),
                ("edit", "Read and write most objects in a namespace"),
                ("admin", "Full control in a namespace, including Roles"),
                ("cluster-admin", "Everything, everywhere"),
            ]},
            {"h": "Gotchas", "rows": [
                ("--user=anna", "Must match the name in the client certificate's CN"),
                ("Namespace", "A Role does nothing outside the namespace it's in"),
            ]},
        ],
    }),

    ("06-kubeconfig-contexts", {
        "title": "kubeconfig and contexts",
        "subtitle": "How kubectl knows which cluster, user and namespace to use",
        "footer": FOOTER,
        "blocks": [
            {"h": "The three parts", "wide": True, "table": [
                ["Part", "Holds", "Example"],
                ["cluster", "API server URL and the CA certificate", "https://192.168.100.57:6443"],
                ["user", "Client certificate and key, or a token", "anna, kubernetes-admin"],
                ["context", "A named mix of cluster + user + namespace", "devcluster = devcluster + anna + devspace"],
            ]},
            {"h": "Look at config", "rows": [
                ("kubectl config view", "Full kubeconfig (secrets are hidden)"),
                ("kubectl config get-contexts", "All contexts; * marks the current one"),
                ("kubectl config current-context", "The active context"),
                ("kubectl config view --minify", "Only the active context"),
            ]},
            {"h": "Switch", "rows": [
                ("kubectl config use-context devcluster", "Switch context"),
                ("kubectl config set-context --current --namespace=devspace", "Change the default namespace"),
                ("kubectl -n kube-system get pods", "One-off namespace, no config change"),
                ("kubectl --context minikube get nodes", "One-off context, no config change"),
            ]},
            {"h": "Build a context", "pre": (
                "kubectl config set-cluster devcluster \\\n"
                "  --server=https://192.168.29.120:6443 \\\n"
                "  --certificate-authority=clusterca.crt\n"
                "kubectl config set-credentials anna \\\n"
                "  --client-certificate=anna.crt --client-key=anna.key\n"
                "kubectl config set-context devcluster \\\n"
                "  --cluster=devcluster --namespace=devspace --user=anna"
            )},
            {"h": "Use a separate file or merge files", "pre": (
                "kubectl --kubeconfig=./kvm.conf get nodes\n"
                "KUBECONFIG=~/.kube/config:./kvm.conf \\\n"
                "  kubectl config view --flatten > merged.yaml"
            )},
            {"h": "Cleanup", "rows": [
                ("kubectl config delete-context <name>", "Remove a context (cluster and user entries stay)"),
                ("kubectl config delete-cluster <name>", "Remove a cluster entry"),
                ("kubectl config delete-user <name>", "Remove a user entry"),
            ]},
            {"h": "Watch out", "rows": [
                ("Same context name twice", "The second one overwrites the first when merging"),
                ("exec: plugin in kubeconfig", "Needs the plugin binary on the machine that runs kubectl"),
            ]},
        ],
    }),

    ("07-kubeadm-cluster-setup", {
        "title": "kubeadm cluster setup",
        "subtitle": "From bare VMs to a working cluster (from the lab notes)",
        "footer": FOOTER,
        "blocks": [
            {"h": "On every node", "rows": [
                ("sudo /cka/setup-container.sh", "Install the container runtime (containerd)"),
                ("sudo /cka/setup-kubetools.sh", "Install kubelet, kubeadm and kubectl, hold versions, disable swap"),
            ]},
            {"h": "On the control node", "rows": [
                ("sudo kubeadm init", "Create the control plane"),
                ("mkdir -p ~/.kube", "Client config folder"),
                ("sudo cp -i /etc/kubernetes/admin.conf ~/.kube/config", "Admin kubeconfig"),
                ("sudo chown $(id -u):$(id -g) ~/.kube/config", "Give your user ownership"),
                ("kubectl apply -f <calico.yaml>", "Install the pod network (CNI). Nodes stay NotReady until this runs"),
            ]},
            {"h": "Join worker nodes", "pre": (
                "# on the control node, print a fresh join command\n"
                "sudo kubeadm token create --print-join-command\n"
                "\n"
                "# on each worker\n"
                "sudo kubeadm join <control-ip>:6443 --token ... --discovery-token-ca-cert-hash sha256:..."
            )},
            {"h": "Verify", "rows": [
                ("kubectl get nodes -o wide", "All nodes Ready"),
                ("kubectl get pods -n kube-system", "Control plane, CoreDNS and calico-node all Running"),
                ("kubectl cluster-info", "API server and DNS endpoints"),
                ("kubeadm version / kubectl version", "Versions match on every node"),
            ]},
            {"h": "Version check before upgrading", "rows": [
                ("kubeadm upgrade plan", "Which versions the control plane can move to"),
                ("apt-mark showhold", "Shows held kubelet, kubeadm and kubectl packages"),
            ]},
            {"h": "Reset a node (lab only)", "pre": (
                "sudo kubeadm reset\n"
                "sudo rm -rf /etc/cni/net.d ~/.kube"
            ), "note": "Deletes the node's cluster state. Run it on the node you want to rebuild."},
            {"h": "Services on each node", "rows": [
                ("systemctl status containerd", "Container runtime running?"),
                ("systemctl status kubelet", "Node agent running?"),
                ("journalctl -u kubelet -f", "Live kubelet log"),
            ]},
        ],
    }),

    ("08-troubleshooting", {
        "title": "Troubleshooting pods and nodes",
        "subtitle": "What the status means, and where to look first",
        "footer": FOOTER,
        "blocks": [
            {"h": "Pod status to likely cause", "wide": True, "table": [
                ["Status", "Likely cause", "Check first"],
                ["Pending", "No node has room, a taint blocks it, or its PVC is unbound", "kubectl describe pod (Events)"],
                ["ImagePullBackOff / ErrImagePull", "Wrong image name or tag, or private registry needs a secret", "describe pod; imagePullSecrets"],
                ["CrashLoopBackOff", "The container starts and exits again and again", "kubectl logs <pod> --previous"],
                ["CreateContainerConfigError", "Referenced ConfigMap or Secret key is missing", "describe pod"],
                ["OOMKilled", "Container used more memory than its limit", "describe pod; raise the memory limit"],
                ["Evicted", "Node ran short of memory or disk", "kubectl describe node <node> (Conditions)"],
                ["Running, 0/1 READY", "Readiness probe is failing", "describe pod; kubectl logs"],
                ["Node NotReady", "kubelet is down, or no CNI network", "systemctl status kubelet; calico-node pod"],
            ]},
            {"h": "First commands", "pre": (
                "kubectl get pods -A -o wide\n"
                "kubectl describe pod <pod> -n <ns>\n"
                "kubectl logs <pod> -n <ns> --previous\n"
                "kubectl get events -n <ns> --sort-by=.lastTimestamp"
            )},
            {"h": "Node problems", "rows": [
                ("kubectl describe node <node>", "Conditions: MemoryPressure, DiskPressure, Ready"),
                ("kubectl get pods -n kube-system -o wide", "Control plane and CNI pods on each node"),
                ("kubectl get pods -n kube-system -l k8s-app=calico-node", "Calico agent per node (Calico clusters)"),
                ("sudo journalctl -u kubelet -f", "kubelet log on the node"),
            ]},
            {"h": "On the node itself", "rows": [
                ("sudo crictl ps", "Running containers, as the runtime sees them"),
                ("sudo crictl ps -a", "Include stopped containers"),
                ("sudo crictl logs <id>", "Container log from the runtime"),
                ("sudo crictl pods", "Pod sandboxes on this node"),
            ]},
            {"h": "Reading the Events", "rows": [
                ("Warning FailedScheduling", "Scheduler found no suitable node. Read the message for why"),
                ("Warning BackOff", "Container keeps crashing. Check logs --previous"),
                ("Warning Unhealthy", "A probe failed. Check the probe path and port"),
            ]},
        ],
    }),
]
