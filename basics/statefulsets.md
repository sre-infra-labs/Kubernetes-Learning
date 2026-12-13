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


