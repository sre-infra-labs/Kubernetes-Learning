## Understanding Kubernetes Networking

Different types of network communication are used in Kubernetes:

- **Node communication:** handled by the physical network
- **External-to-Service communication:** handled by Kubernetes Service resources
- **Pod-to-Service communication:** handled by Kubernetes Services
- **Pod-to-Pod communication:** handled by the network plugin
- **Container-to-container communication:** handled within the Pod

